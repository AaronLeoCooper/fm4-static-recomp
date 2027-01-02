// Copyright (c) 2027, AaronLeoCooper
// BSD 3-Clause License: see LICENSE in the repository root.
#include "randomiser.h"

#include <array>
#include <bit>
#include <cstring>
#include <cstdlib>
#include <fstream>
#include <optional>
#include <string_view>

#include <rex/cvar.h>
#include <rex/filesystem/devices/host_path_device.h>
#include <rex/filesystem/vfs.h>
#include <rex/logging.h>
#include <rex/memory.h>
#include <rex/system/kernel_state.h>
#include <rex/system/xmemory.h>

#include "code_image_check.h"
#include "guest_addresses.h"
#include "randomiser_history.h"

REXCVAR_DEFINE_BOOL(fm4_randomiser, false, "Forza Motorsport 4",
                    "Enable the launcher's private career reward schedule");
REXCVAR_DEFINE_STRING(fm4_randomiser_session, "", "Forza Motorsport 4",
                      "Private Randomiser session prepared by the launcher");

namespace fm4_static_recomp::randomiser {
namespace {
namespace fs = std::filesystem;
struct Layout {
  uint32_t colour, grant, picker, source, result;
};
constexpr Layout kLayout = fm4_guest::kCodeImage == "rev1"
    ? Layout{0x82027E34, 0x820464BC, 0x820346B4, 0x820560A4, 0x820D2EDC}
    : Layout{0x82027614, 0x82045E7C, 0x82034114, 0x82055A54, 0x820D273C};

// Keep the original game tree as the device root. Some SDK opens go
// directly to the root and need real files there, including hash.manifest.
class RewardDevice final : public rex::filesystem::HostPathDevice {
 public:
  RewardDevice(std::string_view mount, const fs::path& game, const fs::path& layer)
      : HostPathDevice(mount, game, true), layer_(mount, layer, true) {}

  bool Initialize() override {
    if (!HostPathDevice::Initialize() || !layer_.Initialize()) return false;
    original_ = HostPathDevice::ResolvePath("Media\\db\\gamedb.slt");
    replacement_ = layer_.ResolvePath("Media\\db\\gamedb.slt");
    return original_ && replacement_;
  }
  rex::filesystem::Entry* ResolvePath(std::string_view path) override {
    auto* entry = HostPathDevice::ResolvePath(path);
    return entry && entry == original_ ? replacement_ : entry;
  }

 private:
  HostPathDevice layer_;
  rex::filesystem::Entry* original_ = nullptr;
  rex::filesystem::Entry* replacement_ = nullptr;
};

struct Session {
  History history;
  fs::path path, folder;
  std::function<void()> quit;
  unsigned level = 0;
  bool failed = false;
  uint32_t observed_picker = 0;

  void Fail() {
    if (failed) return;
    failed = true;
    REXLOG_ERROR("Randomiser: unexpected reward or failed history write. Stopping this session.");
    std::ofstream(folder / "failed") << "Reward history could not be verified or saved.";
    quit();
  }

  void Publish() {
    auto temporary = path;
    temporary += ".tmp";
    std::ofstream file(temporary, std::ios::binary | std::ios::trunc);
    file << history.Encode();
    file.close();
    if (!file) return Fail();
    std::error_code ec;
    fs::rename(temporary, path, ec);
    if (ec) Fail();
  }
};
std::optional<Session> session;

uint32_t Word(const uint8_t* p) {
  uint32_t value;
  std::memcpy(&value, p, sizeof(value));
  return std::byteswap(value);
}

// Follow only the active, ready driver reward query. The query and its result
// belong to the guest, so copy bounded records before following their links.
struct Reader {
  const uint8_t* base;
  bool Copy(uint32_t address, auto& buffer) const {
    const auto n = uint32_t(buffer.size());
    if (address < 0x10000 || (address & 3) || !n || n > 4096 || address > 0x80000000 - n)
      return false;
    auto* memory = rex::system::kernel_state()->memory();
    for (auto x : {address, address + n - 1}) {
      auto* heap = memory->LookupHeap(x);
      uint32_t protection = 0;
      if (!heap || !heap->QueryProtect(x, &protection) ||
          !(protection & rex::memory::kMemoryProtectRead)) return false;
    }
    std::memcpy(buffer.data(), base + address, n);
    return true;
  }

  static uint32_t Field(const auto& data, size_t offset) { return Word(data.data() + offset); }

  void Picker(uint32_t screen, Session& state) const {
    std::array<uint8_t, 0x17C> picker;
    std::array<uint8_t, 0xD0> source;
    if (!Copy(screen, picker) || !Copy(Field(picker, 0x178), source) ||
        Field(source, 0) != kLayout.source) return;
    const auto len = Field(source, 0x8C);
    if (len < 16 || len > 4096 || len > Field(source, 0x90)) return;
    std::string query(len, ' ');
    if (!Copy(Field(source, 0x7C), query) || !query.contains("Rewards_DriverLevelv3") ||
        !query.contains("RewardCarId") || !query.contains("SortOrder")) return;
    auto number = [&](std::string_view term) -> uint32_t {
      auto pos = query.rfind(term);
      if (pos == std::string::npos) return 0;
      pos += term.size();
      while (pos < len && query[pos] == ' ') ++pos;
      uint32_t value = 0;
      while (pos < len && query[pos] >= '0' && query[pos] <= '9') {
        value = 10 * value + (query[pos++] - '0');
        if (value > 1000) return 0;
      }
      return value;
    };
    const auto level = number("DriverLevel="), cap = number("LIMIT");
    if (!level || !cap || cap > 32) return;
    const auto first = Field(source, 0x20), end = Field(source, 0x24);
    if (end < first || end - first != 48) return;
    std::array<uint8_t, 48> entry;
    std::array<uint8_t, 16> worker;
    std::array<uint8_t, 32> result;
    if (!Copy(first, entry) || Field(entry, 0) != 0 || entry[0x2C] ||
        !Copy(Field(entry, 8), worker) || !worker[8] ||
        !Copy(Field(worker, 12), result) || Field(result, 0) != kLayout.result) return;
    const auto begin = Field(result, 0x18), limit = Field(result, 0x1C);
    if (limit <= begin || limit - begin > 8 * cap || (limit - begin) % 8) return;
    std::vector<uint32_t> cars;
    for (auto address = begin; address < limit; address += 8) {
      std::array<uint8_t, 8> ref;
      std::array<uint8_t, 16> row;
      if (!Copy(address, ref) || !Copy(Field(ref, 0), row) ||
          Field(row, 0) != 2 || Field(row, 8) != 0) return;
      cars.push_back(Field(row, 12));
    }
    if (cars.size() != cap || !state.history.Show(level, cars)) return state.Fail();
    state.observed_picker = screen;
    if (state.level != level) {
      state.level = level;
      state.Publish();
      REXLOG_INFO("Randomiser: level {} ready, {} choices", level, cap);
    }
  }

  void Grant(uint32_t screen, Session& state) const {
    if (!state.level) return;
    std::array<uint8_t, 0x164> grant;
    std::array<uint8_t, 12> payload;
    if (!Copy(screen, grant) || !Copy(Field(grant, 0xC0), payload)) return;
    const auto id = Field(grant, 0x160);
    if (id != Field(payload, 8) || !state.history.Accept(state.level, id)) return;
    REXLOG_INFO("Randomiser: level {} accepted model {} (save unconfirmed)", state.level, id);
    state.level = 0;
    state.Publish();
  }
};
}  // namespace

bool Install(rex::filesystem::VirtualFileSystem* vfs, const fs::path& game,
             const fs::path& user, std::function<void()> quit) {
  const fs::path folder = std::string(REXCVAR_GET(fm4_randomiser_session));
  if (!REXCVAR_GET(fm4_randomiser)) {
#ifdef _WIN32
    size_t size = 0;
    return folder.empty() && getenv_s(&size, nullptr, 0, "FM4_RANDOMISER_REQUIRED") == 0 && !size;
#else
    return folder.empty() && !std::getenv("FM4_RANDOMISER_REQUIRED");
#endif
  }
  if (!folder.is_absolute() || (fm4_guest::kCodeImage != "1.0" && fm4_guest::kCodeImage != "rev1"))
    return false;
  std::string xuid, db_hash, history_hash;
  std::ifstream manifest(folder / "session.txt");
  if (!(manifest >> xuid >> db_hash >> history_hash) || xuid.size() != 16 ||
      xuid.find_first_not_of("0123456789abcdefABCDEF") != std::string::npos) return false;
  const auto path = user / xuid / "randomiser.v1";
  const auto layer = folder / "game";
  const auto db = layer / "Media" / "db" / "gamedb.slt";
  std::error_code ec;
  if (fs::file_size(path, ec) > 65536 || FileSha256(path) != history_hash ||
      FileSha256(db) != db_hash) return false;
  std::ifstream file(path, std::ios::binary);
  History history;
  if (!history.Load(std::string(std::istreambuf_iterator<char>(file), {}), xuid)) return false;

  constexpr auto guest = "game:\\Media\\db\\gamedb.slt";
  auto* original = vfs->ResolvePath(guest);
  if (!original) return false;
  auto device = std::make_unique<RewardDevice>(original->device()->mount_path(), game, layer);
  if (!device->Initialize()) return false;
  auto* reward_db = device->ResolvePath("Media\\db\\gamedb.slt");
  if (!reward_db || !vfs->ReplaceDevice(std::move(device)) ||
      vfs->ResolvePath(guest) != reward_db || !vfs->ResolvePath("game:\\default.xex")) return false;
  session.emplace(std::move(history), path, folder, std::move(quit));
  REXLOG_INFO("FM4-RANDOMISER-v1 mounted private reward database");
  return bool(std::ofstream(folder / "ready") << "1");
}

void Observe(const uint8_t* base, uint32_t root, uint32_t flow) {
  // Career entry (10) and Event List (16) are confirmed. Other career
  // flows must pass the identical picker, query, result and schedule checks.
  if (!session || session->failed || flow < 10 || flow > 17) return;
  Reader reader{base};
  uint32_t colour_popup = 0;
  uint32_t picker = 0;
  const auto head = Word(base + root + 32);
  unsigned count = 0;
  for (auto node = Word(base + head); node != head && count++ < 16; node = Word(base + node)) {
    const auto screen = Word(base + node + 8);
    if (base[screen + 0x4D]) continue;
    const auto table = Word(base + screen);
    const auto popup = Word(base + screen + 0xB4);
    if (base[screen + 0x4C]) {
      if (table == kLayout.picker && !popup) {
        picker = screen;
        if (screen != session->observed_picker) reader.Picker(screen, *session);
      }
      if (table == kLayout.grant && screen == colour_popup) reader.Grant(screen, *session);
    }
    colour_popup = table == kLayout.colour ? popup : 0;
  }
  if (!picker) session->observed_picker = 0;
}
}  // namespace fm4_static_recomp::randomiser
