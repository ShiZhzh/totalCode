#pragma once

#include <filesystem>
#include <vector>

#include "types.h"

namespace gomoku::replay {

bool SaveMoves(const std::filesystem::path& file, const std::vector<Move>& moves);
std::vector<Move> LoadMoves(const std::filesystem::path& file);
bool ClearReplay(const std::filesystem::path& file);

}  // namespace gomoku::replay
