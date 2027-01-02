// Copyright (c) 2027, AaronLeoCooper
// BSD 3-Clause License: see LICENSE in the repository root.
#include <catch2/catch_test_macros.hpp>

#include "randomiser_history.h"

using namespace fm4_static_recomp::randomiser;

TEST_CASE("Randomiser reload keeps reservations and can retry an uncommitted grant") {
  History run{"0123456789ABCDEF", "U2VlZA==", true};
  run.offers.push_back({Offer::kReserved, 0, {1, 2}});
  for (unsigned i = 1; i <= 50; ++i)
    run.offers.push_back({Offer::kFuture, 0, {3 * i, 3 * i + 1}});
  REQUIRE_FALSE(run.Show(21, {64, 63}));
  REQUIRE(run.Show(21, {63, 64}));
  REQUIRE(run.offers[20].status == Offer::kReserved);
  REQUIRE(run.Show(21, {63, 64}));
  REQUIRE_FALSE(run.Show(22, {66, 67}));
  REQUIRE_FALSE(run.Accept(21, 55));
  REQUIRE(run.Accept(21, 64));
  REQUIRE_FALSE(run.Accept(21, 63));
  const auto snapshot = run.Encode();
  History reload;
  REQUIRE_FALSE(reload.Load(snapshot, "0000000000000001"));
  REQUIRE_FALSE(reload.Load(snapshot.substr(0, snapshot.size() - 1), run.xuid));
  REQUIRE(reload.Load(snapshot, run.xuid));
  REQUIRE(reload.offers[21].status == 64);
  REQUIRE(reload.Show(21, {63, 64}));
  REQUIRE(reload.Accept(21, 63));
  REQUIRE_FALSE(reload.Show(23, {69, 70}));
  REQUIRE(reload.Show(22, {66, 67}));
  // Standard may have paid 22 and 23 between Randomiser sessions.
  reload.catch_up = true;
  REQUIRE(reload.Show(24, {72, 73}));
  REQUIRE(reload.Show(24, {72, 73}));
  REQUIRE(reload.Accept(24, 72));
  REQUIRE(reload.Show(25, {75, 76}));
}
