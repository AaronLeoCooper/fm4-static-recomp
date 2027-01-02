// Copyright (c) 2027, AaronLeoCooper
// BSD 3-Clause License: see LICENSE in the repository root.
#pragma once

#include <algorithm>
#include <cstdint>
#include <sstream>
#include <string>
#include <string_view>
#include <vector>

namespace fm4_static_recomp::randomiser {

// Shared with RewardHistory.cs. The checksum covers the exact UTF-8 bytes, including LF.
inline uint32_t Checksum(std::string_view bytes) {
  uint32_t hash = 2166136261u;
  for (unsigned char c : bytes) hash = (hash ^ c) * 16777619u;
  return hash;
}

struct Offer {
  static constexpr int kFuture = -2, kReserved = -1, kShown = 0;
  int status = kFuture;  // Positive = acceptance, never proof of a completed save.
  unsigned refill = 0;
  std::vector<uint32_t> cars;
};

struct History {
  std::string xuid, seed;
  bool catch_up = false;
  std::vector<Offer> offers;

  std::string Encode() const {
    std::ostringstream body;
    body << "FM4-R1 " << xuid << ' ' << seed << " 1 " << catch_up << '\n';
    for (const auto& offer : offers) {
      body << offer.status << ' ' << offer.refill;
      for (auto car : offer.cars) body << ' ' << car;
      body << '\n';
    }
    return std::to_string(Checksum(body.view())) + "\n" + body.str();
  }

  bool Load(const std::string& data, std::string_view expected_xuid) {
    std::istringstream input(data);
    std::string version, line;
    unsigned checksum, active;
    if (!(input >> checksum >> version >> xuid >> seed >> active >> catch_up) ||
        version != "FM4-R1" || xuid != expected_xuid || active != 1) return false;
    std::getline(input, line);
    offers.clear();
    while (std::getline(input, line)) {
      std::istringstream row(line);
      Offer offer;
      if (!(row >> offer.status >> offer.refill)) return false;
      uint32_t car;
      while (row >> car) offer.cars.push_back(car);
      if (offer.cars.empty() || offer.cars.size() > 32 || offer.refill > offer.cars.size() ||
          offer.status < Offer::kFuture ||
          (offer.status > 0 && std::ranges::find(offer.cars, uint32_t(offer.status)) == offer.cars.end()))
        return false;
      offers.push_back(std::move(offer));
    }
    return offers.size() == 51 && Encode() == data;
  }

  // A skipped intro or a switch from Standard can start partway through a career.
  // A later jump alone is insufficient evidence that intermediate rewards were paid.
  bool Show(unsigned level, const std::vector<uint32_t>& cars) {
    if (!level || level >= offers.size() || offers[level].cars != cars) return false;
    if (!catch_up && offers[level].status == Offer::kFuture && level > 1 &&
        (offers[level - 1].status == Offer::kFuture || offers[level - 1].status == Offer::kShown))
      return false;
    for (unsigned i = 1; i < level; ++i)
      if (offers[i].status == Offer::kFuture) offers[i].status = Offer::kReserved;
    catch_up = false;
    // Reopening the same picker after a lost write permits a different choice.
    offers[level].status = Offer::kShown;
    return true;
  }

  bool Accept(unsigned level, uint32_t car) {
    if (!level || level >= offers.size()) return false;
    auto& offer = offers[level];
    if (offer.status != Offer::kShown || std::ranges::find(offer.cars, car) == offer.cars.end())
      return false;
    offer.status = static_cast<int>(car);
    return true;
  }
};
}  // namespace fm4_static_recomp::randomiser
