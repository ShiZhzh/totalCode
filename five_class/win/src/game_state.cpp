#include "game_state.h"

#include <algorithm>

namespace gomoku {

GameState::GameState() {
    reset();
}

void GameState::reset() {
    for (auto& column : board_) {
        column.fill(0);
    }
    moves_.clear();
    currentPlayer_ = Cell::White;
    winner_ = Cell::Empty;
    gameOver_ = false;
}

bool GameState::placePiece(int x, int y) {
    if (!placeInternal(x, y, currentPlayer_)) {
        return false;
    }

    if (checkFiveFrom(x, y)) {
        winner_ = currentPlayer_;
        gameOver_ = true;
    } else if (boardFull()) {
        gameOver_ = true;
    } else {
        currentPlayer_ = Opponent(currentPlayer_);
    }

    return true;
}

bool GameState::applyRecordedMove(const Move& move) {
    if (move.player == Cell::Empty) {
        return false;
    }
    if (!placeInternal(move.x, move.y, move.player)) {
        return false;
    }

    if (checkFiveFrom(move.x, move.y)) {
        winner_ = move.player;
        gameOver_ = true;
    } else if (boardFull()) {
        gameOver_ = true;
        currentPlayer_ = Opponent(move.player);
    } else {
        currentPlayer_ = Opponent(move.player);
    }

    return true;
}

bool GameState::isPlayable(int x, int y) const {
    return x >= kPlayableMin && x <= kPlayableMax && y >= kPlayableMin && y <= kPlayableMax;
}

Cell GameState::at(int x, int y) const {
    if (!isPlayable(x, y)) {
        return Cell::Empty;
    }
    return static_cast<Cell>(board_[x][y]);
}

Cell GameState::currentPlayer() const {
    return currentPlayer_;
}

Cell GameState::winner() const {
    return winner_;
}

bool GameState::isGameOver() const {
    return gameOver_;
}

bool GameState::boardFull() const {
    for (int x = kPlayableMin; x <= kPlayableMax; ++x) {
        for (int y = kPlayableMin; y <= kPlayableMax; ++y) {
            if (board_[x][y] == 0) {
                return false;
            }
        }
    }
    return true;
}

const std::vector<Move>& GameState::moves() const {
    return moves_;
}

const std::array<std::array<int, kBoardArraySize>, kBoardArraySize>& GameState::board() const {
    return board_;
}

bool GameState::placeInternal(int x, int y, Cell player) {
    if (gameOver_ || !isPlayable(x, y) || board_[x][y] != 0) {
        return false;
    }

    board_[x][y] = static_cast<int>(player);
    moves_.push_back({x, y, player});
    return true;
}

bool GameState::checkFiveFrom(int x, int y) const {
    if (!isPlayable(x, y) || board_[x][y] == 0) {
        return false;
    }

    static constexpr int kDirections[4][2] = {
        {1, 0},
        {0, 1},
        {1, 1},
        {1, -1},
    };

    for (const auto& direction : kDirections) {
        const int total = 1 +
            countDirection(x, y, direction[0], direction[1]) +
            countDirection(x, y, -direction[0], -direction[1]);
        if (total >= 5) {
            return true;
        }
    }

    return false;
}

int GameState::countDirection(int x, int y, int dx, int dy) const {
    const int piece = board_[x][y];
    int count = 0;
    int cx = x + dx;
    int cy = y + dy;

    while (isPlayable(cx, cy) && board_[cx][cy] == piece) {
        ++count;
        cx += dx;
        cy += dy;
    }

    return count;
}

}  // namespace gomoku
