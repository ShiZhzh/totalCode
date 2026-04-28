#include "replay.h"

#include <fstream>

namespace gomoku::replay {

bool SaveMoves(const std::filesystem::path& file, const std::vector<Move>& moves) {
    std::ofstream out(file, std::ios::trunc);
    if (!out.is_open()) {
        return false;
    }

    for (const auto& move : moves) {
        out << move.x << ' ' << move.y << ' ' << static_cast<int>(move.player) << '\n';
    }

    return static_cast<bool>(out);
}

std::vector<Move> LoadMoves(const std::filesystem::path& file) {
    std::vector<Move> moves;
    std::ifstream in(file);
    if (!in.is_open()) {
        return moves;
    }

    int x = 0;
    int y = 0;
    int player = 0;
    while (in >> x >> y >> player) {
        moves.push_back({x, y, static_cast<Cell>(player)});
    }
    return moves;
}

bool ClearReplay(const std::filesystem::path& file) {
    std::ofstream out(file, std::ios::trunc);
    return static_cast<bool>(out);
}

}  // namespace gomoku::replay
