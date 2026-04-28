#pragma once

#include <filesystem>
#include <random>
#include <string>
#include <vector>

#include "game_state.h"
#include "types.h"

namespace gomoku {

class App {
public:
    App();

    void Run();

private:
    enum class Screen {
        Menu,
        Game,
        Replay,
    };

    void Update();
    void Draw() const;

    void StartGame(GameMode mode);
    void StartReplay();
    void BackToMenu();
    void HandleMenuInput();
    void HandleGameInput();
    void HandleReplayInput();
    void PerformAiTurnIfNeeded();
    void AfterSuccessfulMove();

    [[nodiscard]] std::string BuildResultText() const;

    Screen screen_ {Screen::Menu};
    GameMode currentMode_ {GameMode::PvP};
    GameState game_;
    GameState replayState_;
    std::vector<Move> replayMoves_;
    std::size_t replayIndex_ {0};

    int whiteWins_ {0};
    int blackWins_ {0};
    bool exitRequested_ {false};

    std::filesystem::path replayFile_ {"five_class_replay.txt"};
    std::mt19937 rng_;
};

}  // namespace gomoku
