#pragma once

#include <optional>
#include <random>

#include "game_state.h"

namespace gomoku::ai {

std::optional<GridPosition> ChooseEasyMove(const GameState& state, std::mt19937& rng);
std::optional<GridPosition> ChooseHardMove(const GameState& state);

}  // namespace gomoku::ai
