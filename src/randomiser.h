// Copyright (c) 2027, AaronLeoCooper
// BSD 3-Clause License: see LICENSE in the repository root.
#pragma once

#include <cstdint>
#include <filesystem>
#include <functional>

namespace rex::filesystem {
class VirtualFileSystem;
}

namespace fm4_static_recomp::randomiser {
bool Install(rex::filesystem::VirtualFileSystem* vfs, const std::filesystem::path& game,
             const std::filesystem::path& user, std::function<void()> quit);
void Observe(const uint8_t* base, uint32_t root, uint32_t flow);
}  // namespace fm4_static_recomp::randomiser
