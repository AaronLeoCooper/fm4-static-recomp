// Copyright (c) 2027, AaronLeoCooper
// BSD 3-Clause License: see LICENSE in the repository root.
// Temporary stock trace. Include in game_hooks.cpp immediately before Fm4CarPickerScene.
#include <format>
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
namespace {
// The stock images share these field offsets, but not their object identities.
// Use separate opt-ins to avoid enabling an unrequested diagnostic.
struct ProbeLayout {
  uint32_t nameCaller, colour, preview, grant, picker, source, result;
};
constexpr bool kProbeRev1 = fm4_guest::kCodeImage == "rev1";
constexpr ProbeLayout kProbe = kProbeRev1
    ? ProbeLayout{0x82360938, 0x82027E34, 0x82030A4C, 0x820464BC, 0x820346B4, 0x820560A4, 0x820D2EDC}
    : ProbeLayout{0x82360E00, 0x82027614, 0x820304DC, 0x82045E7C, 0x82034114, 0x82055A54, 0x820D273C};

struct ProbeModels {
  std::unordered_map<uint32_t,uint32_t> names;
  std::unordered_set<uint32_t> ids;
  ProbeModels() {
    if (!kProbeRev1 && fm4_guest::kCodeImage != "1.0") return;
    const auto* path = std::getenv(kProbeRev1 ? "FM4_P6_REV1_MODELS" : "FM4_P5_MODELS");
    if (!path || !*path) return;
    if (auto* file = std::fopen(path, "r")) {
      unsigned id, first, second;
      while (std::fscanf(file, "%u %u %u", &id, &first, &second) == 3) {
        ids.insert(id);
        names[first & 65535u] = names[second & 65535u] = id;
      }
      std::fclose(file);
    }
  }
};
const ProbeModels& ProbeConfig() {
  static const ProbeModels models;
  return models;
}
void ProbeLookup(const uint8_t* base, uint32_t sp, uint32_t table, uint32_t key, uint32_t caller) {
  const auto& keys = ProbeConfig().names;
  if (auto it = keys.find(key & 65535u); it != keys.end()) {
    static thread_local uint32_t last = 0;
    if (last != key) REXLOG_INFO("P5 lookup model={} key={:08X} table={:08X} lr={:08X} parent={:08X}", it->second, key, table, caller, caller==kProbe.nameCaller ? LoadGuestWord(base,sp+0x58) : 0u);
    last = key;
  }
}
void ProbeScenes(const uint8_t* base, uint32_t root, uint32_t flow) {
  const auto& ids = ProbeConfig().ids;
  if (ids.empty()) return;
  auto* const mem = rex::system::kernel_state()->memory();
  auto readable = [mem](uint32_t a, uint32_t n) {
    if (a < 0x10000 || (a & 3) || n > 4096 || a > 0x8fffffff - n) return false;
    for (auto x : {a, a+n-1}) {
      auto* heap = mem->LookupHeap(x);
      uint32_t prot = 0;
      if (!heap || !heap->QueryProtect(x, &prot) || !(prot & rex::memory::kMemoryProtectRead)) return false;
    }
    return true;
  };
  struct Last {
    uint32_t screen=0, table=0, active=0, popup=0, flow=0;
    unsigned age=0;
    std::string hits;
  };
  static thread_local Last seen[16];
  const uint32_t head = LoadGuestWord(base, root+32);
  unsigned i=0;
  for (uint32_t node = LoadGuestWord(base, head); node!=head && i<16; node=LoadGuestWord(base,node)) {
    const auto screen = LoadGuestWord(base, node+8);
    if (base[screen+0x4D]) continue;
    auto& last = seen[i++];
    const auto table = LoadGuestWord(base, screen);
    const auto active = base[screen+0x4C];
    const auto popup = LoadGuestWord(base,screen+0xB4);
    if (screen!=last.screen || table!=last.table || active!=last.active || popup!=last.popup || flow!=last.flow) {
      last = {screen,table,active,popup,flow,0,{}};
      auto update = readable(table,12) ? LoadGuestWord(base,table+8) : 0;
      REXLOG_INFO("P5 scene i={} flow={} vt={:08X} update={:08X} screen={:08X} active={} popup={:08X}",i,flow,table,update,screen,unsigned(active),popup);
    }
    // Pending on career entry (10), or still in Event List after a scoring race (16).
    if (!active || (flow != 10 && flow != 16) || !last.hits.empty()) continue;
    // Diagnostic for one private career. Keep the offer through cancel/re-entry.
    struct Pending {
      uint32_t level = 0;
      std::vector<uint32_t> cars;
      bool accepted = false;
    };
    static thread_local Pending pending;
    auto word = [](const auto& data, size_t off) { return LoadGuestWord(data.data() + off); };
    auto copy = [&](uint32_t addr, auto& buffer) {
      if (addr >= 0x80000000 || !readable(addr, uint32_t(buffer.size()))) return false;
      SIZE_T copied = 0;
      return ReadProcessMemory(GetCurrentProcess(), base + addr, buffer.data(),
                               buffer.size(), &copied) && copied == buffer.size();
    };
    if (table == kProbe.colour) {
      std::array<uint8_t, 0x1F5> colour;
      std::array<uint8_t, 0x2C> model;
      // The alternate preview object ends before the model field.
      if (!copy(screen, colour) || colour[0x1F4] || !copy(word(colour, 0x168), model) ||
          word(model, 0) != kProbe.preview) continue;
      const auto id = word(model, 0x28);
      if (!ids.contains(id)) continue;
      REXLOG_INFO("P5 preview model={}", id);
      last.hits = "preview";
      continue;
    }
    if (table == kProbe.grant && pending.level && !pending.accepted && i > 1 &&
        seen[i-2].table == kProbe.colour && seen[i-2].popup == screen) {
      std::array<uint8_t, 0x164> grant;
      std::array<uint8_t, 12> payload;
      if (!copy(screen, grant) || !copy(word(grant, 0xC0), payload)) continue;
      const auto id = word(grant, 0x160);
      if (id != word(payload, 8) ||
          std::find(pending.cars.begin(), pending.cars.end(), id) == pending.cars.end()) continue;
      REXLOG_INFO("P5 accepting level={} model={}", pending.level, id);
      pending.accepted = true;
      last.hits = "accepting";
      continue;
    }
    if (table != kProbe.picker || popup) continue;
    std::array<uint8_t, 0x17C> picker;
    std::array<uint8_t, 0xD0> source;
    if (!copy(screen, picker) || !copy(word(picker, 0x178), source) ||
        word(source, 0) != kProbe.source) continue;
    // Match only the observed reward query. Never persist query text.
    const auto len = word(source, 0x8C), capacity = word(source, 0x90);
    if (len < 16 || len > 4096 || len > capacity) continue;
    std::string query(len, ' ');
    if (!copy(word(source, 0x7C), query) ||
        query.find("Rewards_DriverLevelv3") == std::string::npos ||
        query.find("RewardCarId") == std::string::npos ||
        query.find("SortOrder") == std::string::npos) continue;
    auto numberAfter = [&](std::string_view term) -> uint32_t {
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
    const auto level = numberAfter("DriverLevel=");
    const auto cap = numberAfter("LIMIT");
    if (!level || !cap || cap > 32) continue;
    if (last.age++ == 0) REXLOG_INFO("P5 query level={} cap={}", level, cap);
    const auto first = word(source, 0x20), end = word(source, 0x24);
    if (end < first || end - first != 48) continue;
    std::array<uint8_t, 48> entry;
    std::array<uint8_t, 16> worker;
    std::array<uint8_t, 32> result;
    if (!copy(first, entry) || word(entry, 0) != 0 || entry[0x2C] ||
        !copy(word(entry, 8), worker) || !worker[8] ||
        !copy(word(worker, 12), result) || word(result, 0) != kProbe.result) continue;
    const auto begin = word(result, 0x18), limit = word(result, 0x1C);
    if (limit <= begin || limit - begin > 8 * cap || (limit - begin) % 8) continue;
    std::vector<uint32_t> cars;
    std::string order;
    for (auto addr = begin; addr < limit; addr += 8) {
      std::array<uint8_t, 8> ref;
      std::array<uint8_t, 16> row;
      if (!copy(addr, ref) || !copy(word(ref, 0), row)) break;
      if (word(row, 0) != 2 || word(row, 8) != 0) break;
      const auto id = word(row, 12);
      if (!ids.contains(id)) break;
      cars.push_back(id);
      order += std::format(" {}", id);
    }
    if (cars.size() != (limit - begin) / 8) continue;
    last.hits = order;
    if (pending.level == level && pending.cars == cars) {
      REXLOG_INFO("P5 reentry level={}", level);
      continue;
    }
    REXLOG_INFO("P5 offer level={} cap={} rows={} ids={}", level, cap, cars.size(), order);
    pending = {level, cars, false};
  }
  for (;i<16;++i) if(seen[i].screen) {
    REXLOG_INFO("P5 removed i={} vt={:08X}",i+1,seen[i].table);
    seen[i]={};
  }
}
}  // namespace
