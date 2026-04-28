#pragma once

#include <string_view>

namespace gomoku {

enum class Cell : int {
    Empty = 0,
    White = 1,
    Black = -1,
};

enum class GameMode {
    PvP,
    PvEEasy,
    PvEHard,
};

struct GridPosition {
    int x {};
    int y {};
};

struct Move {
    int x {};
    int y {};
    Cell player {Cell::Empty};
};

inline Cell Opponent(Cell cell) {
    return cell == Cell::White ? Cell::Black : Cell::White;
}

inline std::string_view CellName(Cell cell) {
    switch (cell) {
        case Cell::White:
            return "White";
        case Cell::Black:
            return "Black";
        case Cell::Empty:
        default:
            return "None";
    }
}

inline std::string_view ModeName(GameMode mode) {
    switch (mode) {
        case GameMode::PvP:
            return "Player vs Player";
        case GameMode::PvEEasy:
            return "Player vs AI (Easy)";
        case GameMode::PvEHard:
            return "Player vs AI (Hard)";
        default:
            return "Unknown";
    }
}

}  // namespace gomoku
