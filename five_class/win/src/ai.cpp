#include "ai.h"

#include <algorithm>
#include <cmath>
#include <limits>
#include <vector>

namespace gomoku::ai {
namespace {

struct Candidate {
    GridPosition pos {};
    int score {};
};

bool HasNearbyStone(const GameState& state, int x, int y, int radius) {
    for (int dx = -radius; dx <= radius; ++dx) {
        for (int dy = -radius; dy <= radius; ++dy) {
            if (dx == 0 && dy == 0) {
                continue;
            }
            const int nx = x + dx;
            const int ny = y + dy;
            if (state.isPlayable(nx, ny) && state.at(nx, ny) != Cell::Empty) {
                return true;
            }
        }
    }
    return false;
}

std::vector<GridPosition> CollectCandidates(const GameState& state) {
    std::vector<GridPosition> result;
    if (state.moves().empty()) {
        result.push_back({8, 8});
        return result;
    }

    for (int x = kPlayableMin; x <= kPlayableMax; ++x) {
        for (int y = kPlayableMin; y <= kPlayableMax; ++y) {
            if (state.at(x, y) != Cell::Empty) {
                continue;
            }
            if (HasNearbyStone(state, x, y, 2)) {
                result.push_back({x, y});
            }
        }
    }

    if (result.empty()) {
        for (int x = kPlayableMin; x <= kPlayableMax; ++x) {
            for (int y = kPlayableMin; y <= kPlayableMax; ++y) {
                if (state.at(x, y) == Cell::Empty) {
                    result.push_back({x, y});
                }
            }
        }
    }

    return result;
}

int CountOneDirection(const GameState& state, int x, int y, int dx, int dy, Cell player) {
    int count = 0;
    int cx = x + dx;
    int cy = y + dy;
    while (state.isPlayable(cx, cy) && state.at(cx, cy) == player) {
        ++count;
        cx += dx;
        cy += dy;
    }
    return count;
}

bool IsOpenEnd(const GameState& state, int x, int y, int dx, int dy, Cell player) {
    int cx = x + dx;
    int cy = y + dy;
    while (state.isPlayable(cx, cy) && state.at(cx, cy) == player) {
        cx += dx;
        cy += dy;
    }
    return state.isPlayable(cx, cy) && state.at(cx, cy) == Cell::Empty;
}

int ScorePattern(int stones, int openEnds) {
    if (stones >= 5) {
        return 1'000'000;
    }
    if (stones == 4 && openEnds == 2) {
        return 120'000;
    }
    if (stones == 4 && openEnds == 1) {
        return 35'000;
    }
    if (stones == 3 && openEnds == 2) {
        return 12'000;
    }
    if (stones == 3 && openEnds == 1) {
        return 2'500;
    }
    if (stones == 2 && openEnds == 2) {
        return 900;
    }
    if (stones == 2 && openEnds == 1) {
        return 180;
    }
    if (stones == 1 && openEnds == 2) {
        return 80;
    }
    return 10;
}

int EvaluateForPlayer(const GameState& state, int x, int y, Cell player) {
    static constexpr int kDirections[4][2] = {
        {1, 0},
        {0, 1},
        {1, 1},
        {1, -1},
    };

    int total = 0;
    int strongest = 0;
    for (const auto& direction : kDirections) {
        const int forward = CountOneDirection(state, x, y, direction[0], direction[1], player);
        const int backward = CountOneDirection(state, x, y, -direction[0], -direction[1], player);
        const int stones = 1 + forward + backward;
        const int openEnds =
            static_cast<int>(IsOpenEnd(state, x, y, direction[0], direction[1], player)) +
            static_cast<int>(IsOpenEnd(state, x, y, -direction[0], -direction[1], player));
        const int score = ScorePattern(stones, openEnds);
        total += score;
        strongest = std::max(strongest, score);
    }

    return total + strongest;
}

int CenterBias(int x, int y) {
    return 40 - (std::abs(8 - x) + std::abs(8 - y)) * 2;
}

int EvaluateCell(const GameState& state, int x, int y, Cell current) {
    const Cell opponent = Opponent(current);
    const int attack = EvaluateForPlayer(state, x, y, current);
    const int defense = EvaluateForPlayer(state, x, y, opponent);
    return attack * 12 / 10 + defense + CenterBias(x, y);
}

std::vector<Candidate> RankCandidates(const GameState& state, Cell current) {
    std::vector<Candidate> ranked;
    for (const auto& pos : CollectCandidates(state)) {
        ranked.push_back({pos, EvaluateCell(state, pos.x, pos.y, current)});
    }

    std::sort(ranked.begin(), ranked.end(), [](const Candidate& lhs, const Candidate& rhs) {
        if (lhs.score != rhs.score) {
            return lhs.score > rhs.score;
        }
        if (lhs.pos.x != rhs.pos.x) {
            return lhs.pos.x < rhs.pos.x;
        }
        return lhs.pos.y < rhs.pos.y;
    });

    return ranked;
}

}  // namespace

std::optional<GridPosition> ChooseEasyMove(const GameState& state, std::mt19937& rng) {
    if (state.isGameOver()) {
        return std::nullopt;
    }

    auto ranked = RankCandidates(state, state.currentPlayer());
    if (ranked.empty()) {
        return std::nullopt;
    }

    const std::size_t poolSize = std::min<std::size_t>(4, ranked.size());
    std::uniform_int_distribution<std::size_t> dist(0, poolSize - 1);
    return ranked[dist(rng)].pos;
}

std::optional<GridPosition> ChooseHardMove(const GameState& state) {
    if (state.isGameOver()) {
        return std::nullopt;
    }

    const auto ranked = RankCandidates(state, state.currentPlayer());
    if (ranked.empty()) {
        return std::nullopt;
    }

    return ranked.front().pos;
}

}  // namespace gomoku::ai
