#pragma once

#include <array>
#include <vector>

#include "constants.h"
#include "types.h"

namespace gomoku {

class GameState {
public:
    GameState();

    void reset();
    bool placePiece(int x, int y);
    bool applyRecordedMove(const Move& move);

    [[nodiscard]] bool isPlayable(int x, int y) const;
    [[nodiscard]] Cell at(int x, int y) const;
    [[nodiscard]] Cell currentPlayer() const;
    [[nodiscard]] Cell winner() const;
    [[nodiscard]] bool isGameOver() const;
    [[nodiscard]] bool boardFull() const;
    [[nodiscard]] const std::vector<Move>& moves() const;
    [[nodiscard]] const std::array<std::array<int, kBoardArraySize>, kBoardArraySize>& board() const;

private:
    bool placeInternal(int x, int y, Cell player);
    [[nodiscard]] bool checkFiveFrom(int x, int y) const;
    [[nodiscard]] int countDirection(int x, int y, int dx, int dy) const;

    std::array<std::array<int, kBoardArraySize>, kBoardArraySize> board_ {};
    std::vector<Move> moves_;
    Cell currentPlayer_ {Cell::White};
    Cell winner_ {Cell::Empty};
    bool gameOver_ {false};
};

}  // namespace gomoku
