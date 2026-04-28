#include "app.h"

#include <cmath>
#include <optional>
#include <string>
#include <string_view>

#include <raylib.h>

#include "ai.h"
#include "constants.h"
#include "replay.h"

namespace gomoku {
namespace {

struct Button {
    Rectangle rect {};
    std::string_view label;
};

Color WoodColor() {
    return Color{224, 193, 130, 255};
}

Color AccentColor() {
    return Color{174, 76, 49, 255};
}

Color PanelColor() {
    return Color{248, 240, 222, 255};
}

void DrawCenteredText(std::string_view text, Rectangle rect, int fontSize, Color color) {
    const int width = MeasureText(text.data(), fontSize);
    const int x = static_cast<int>(rect.x + (rect.width - static_cast<float>(width)) / 2.0f);
    const int y = static_cast<int>(rect.y + (rect.height - static_cast<float>(fontSize)) / 2.0f);
    DrawText(text.data(), x, y, fontSize, color);
}

bool ButtonClicked(const Button& button, Vector2 mouse) {
    return IsMouseButtonPressed(MOUSE_LEFT_BUTTON) && CheckCollisionPointRec(mouse, button.rect);
}

Vector2 GridToScreen(int x, int y) {
    return {
        static_cast<float>(kBoardLeft + (x - 1) * kCellSize),
        static_cast<float>(kBoardTop + (y - 1) * kCellSize),
    };
}

std::optional<GridPosition> MouseToGrid(Vector2 mouse) {
    const float fx = (mouse.x - static_cast<float>(kBoardLeft)) / static_cast<float>(kCellSize);
    const float fy = (mouse.y - static_cast<float>(kBoardTop)) / static_cast<float>(kCellSize);

    const int gridX = static_cast<int>(std::lround(fx)) + 1;
    const int gridY = static_cast<int>(std::lround(fy)) + 1;
    if (gridX < kPlayableMin || gridX > kPlayableMax || gridY < kPlayableMin || gridY > kPlayableMax) {
        return std::nullopt;
    }

    const auto center = GridToScreen(gridX, gridY);
    if (std::abs(mouse.x - center.x) > kCellSize / 2.0f || std::abs(mouse.y - center.y) > kCellSize / 2.0f) {
        return std::nullopt;
    }

    return GridPosition{gridX, gridY};
}

void DrawStone(const GameState& state, int x, int y) {
    const Cell cell = state.at(x, y);
    if (cell == Cell::Empty) {
        return;
    }

    const auto pos = GridToScreen(x, y);
    const Color fill = cell == Cell::White ? RAYWHITE : BLACK;
    const Color border = cell == Cell::White ? LIGHTGRAY : DARKGRAY;
    DrawCircleV(pos, static_cast<float>(kStoneRadius), fill);
    DrawCircleLines(static_cast<int>(pos.x), static_cast<int>(pos.y), static_cast<float>(kStoneRadius), border);
}

void DrawBoard(const GameState& state, std::string_view footer) {
    DrawRectangle(0, 0, kWindowWidth, kWindowHeight, Color{241, 232, 214, 255});
    DrawRectangleRounded(Rectangle{36.0f, 36.0f, 820.0f, 860.0f}, 0.04f, 12, WoodColor());

    for (int i = 0; i < kPlayableCount; ++i) {
        const int offset = i * kCellSize;
        DrawLine(kBoardLeft, kBoardTop + offset, kBoardRight, kBoardTop + offset, Fade(BLACK, 0.72f));
        DrawLine(kBoardLeft + offset, kBoardTop, kBoardLeft + offset, kBoardBottom, Fade(BLACK, 0.72f));
    }

    const GridPosition stars[] = {
        {4, 4}, {4, 12}, {8, 8}, {12, 4}, {12, 12},
    };
    for (const auto& star : stars) {
        const auto pos = GridToScreen(star.x, star.y);
        DrawCircleV(pos, 5.0f, Fade(BLACK, 0.8f));
    }

    for (int x = kPlayableMin; x <= kPlayableMax; ++x) {
        for (int y = kPlayableMin; y <= kPlayableMax; ++y) {
            DrawStone(state, x, y);
        }
    }

    if (!state.moves().empty()) {
        const auto& last = state.moves().back();
        const auto pos = GridToScreen(last.x, last.y);
        DrawCircleLines(static_cast<int>(pos.x), static_cast<int>(pos.y), static_cast<float>(kStoneRadius + 5), AccentColor());
    }

    DrawText("Gomoku", 72, 22, 36, Color{81, 52, 38, 255});
    DrawText(footer.data(), 72, 912, 24, Color{81, 52, 38, 255});
}

void DrawSidebar(std::string_view title, std::string_view mode, int whiteWins, int blackWins, std::string_view turnText) {
    DrawRectangleRounded(Rectangle{868.0f, 36.0f, 140.0f, 860.0f}, 0.08f, 12, PanelColor());
    DrawText(title.data(), 896, 66, 28, Color{81, 52, 38, 255});
    DrawText("Mode", 892, 126, 22, DARKGRAY);
    DrawText(mode.data(), 884, 156, 18, BLACK);
    DrawText("Score", 892, 220, 22, DARKGRAY);

    const std::string white = "White: " + std::to_string(whiteWins);
    const std::string black = "Black: " + std::to_string(blackWins);
    DrawText(white.c_str(), 884, 252, 20, BLACK);
    DrawText(black.c_str(), 884, 282, 20, BLACK);

    DrawText("Turn", 892, 348, 22, DARKGRAY);
    DrawText(turnText.data(), 884, 380, 20, BLACK);
}

void DrawButton(const Button& button, Color fill, Color textColor) {
    const Vector2 mouse = GetMousePosition();
    const bool hover = CheckCollisionPointRec(mouse, button.rect);
    const Color color = hover ? Color{fill.r, fill.g, fill.b, 225} : fill;
    DrawRectangleRounded(button.rect, 0.18f, 10, color);
    DrawCenteredText(button.label, button.rect, 24, textColor);
}

}  // namespace

App::App() : rng_(std::random_device{}()) {
}

void App::Run() {
    InitWindow(kWindowWidth, kWindowHeight, "five_class raylib");
    SetTargetFPS(60);

    while (!WindowShouldClose() && !exitRequested_) {
        Update();
        BeginDrawing();
        Draw();
        EndDrawing();
    }

    CloseWindow();
}

void App::Update() {
    switch (screen_) {
        case Screen::Menu:
            HandleMenuInput();
            break;
        case Screen::Game:
            HandleGameInput();
            break;
        case Screen::Replay:
            HandleReplayInput();
            break;
    }
}

void App::Draw() const {
    switch (screen_) {
        case Screen::Menu: {
            ClearBackground(Color{246, 238, 222, 255});
            DrawRectangleGradientV(0, 0, kWindowWidth, kWindowHeight, Color{250, 244, 231, 255}, Color{227, 205, 164, 255});
            DrawCircle(150, 120, 90.0f, Fade(BROWN, 0.12f));
            DrawCircle(930, 780, 120.0f, Fade(BLACK, 0.08f));
            DrawText("Five Class", 72, 92, 52, Color{84, 53, 37, 255});
            DrawText("raylib / MinGW / Cygwin version", 76, 154, 24, Fade(BLACK, 0.75f));

            const Button buttons[] = {
                {{86.0f, 260.0f, 320.0f, 72.0f}, "Player vs Player"},
                {{86.0f, 356.0f, 320.0f, 72.0f}, "Player vs AI (Easy)"},
                {{86.0f, 452.0f, 320.0f, 72.0f}, "Player vs AI (Hard)"},
                {{86.0f, 548.0f, 320.0f, 72.0f}, "Replay"},
                {{86.0f, 644.0f, 320.0f, 72.0f}, "Exit"},
            };

            for (const auto& button : buttons) {
                DrawButton(button, button.label == "Exit" ? Color{130, 61, 54, 255} : AccentColor(), RAYWHITE);
            }

            DrawText("Current match score", 612, 260, 30, Color{84, 53, 37, 255});
            const std::string white = "White  " + std::to_string(whiteWins_);
            const std::string black = "Black  " + std::to_string(blackWins_);
            DrawText(white.c_str(), 640, 328, 30, BLACK);
            DrawText(black.c_str(), 640, 380, 30, BLACK);
            DrawText("Replay file:", 612, 500, 26, Color{84, 53, 37, 255});
            DrawText(replayFile_.string().c_str(), 612, 540, 24, Fade(BLACK, 0.78f));
            DrawText("Live match saves every move.", 612, 580, 22, Fade(BLACK, 0.7f));
            break;
        }
        case Screen::Game: {
            ClearBackground(RAYWHITE);
            DrawBoard(game_, "Click close to an intersection to place a stone.");

            const std::string turn = game_.isGameOver()
                ? BuildResultText()
                : std::string(CellName(game_.currentPlayer())) + " to move";
            DrawSidebar("Match", ModeName(currentMode_), whiteWins_, blackWins_, turn);

            const Button backButton {{884.0f, 470.0f, 108.0f, 54.0f}, "Menu"};
            DrawButton(backButton, Color{145, 111, 72, 255}, RAYWHITE);

            if (game_.isGameOver()) {
                DrawRectangleRounded(Rectangle{220.0f, 338.0f, 470.0f, 210.0f}, 0.08f, 12, Fade(PanelColor(), 0.96f));
                DrawText(BuildResultText().c_str(), 272, 386, 34, Color{84, 53, 37, 255});
                const Button continueButton {{340.0f, 458.0f, 230.0f, 58.0f}, "Continue"};
                DrawButton(continueButton, AccentColor(), RAYWHITE);
            }
            break;
        }
        case Screen::Replay: {
            ClearBackground(RAYWHITE);
            DrawBoard(replayState_, "Replay advances one move at a time.");
            DrawSidebar("Replay", "Saved Match", whiteWins_, blackWins_, std::to_string(replayIndex_) + " / " + std::to_string(replayMoves_.size()));

            const Button nextButton {{884.0f, 470.0f, 108.0f, 54.0f}, "Next"};
            const Button resetButton {{884.0f, 548.0f, 108.0f, 54.0f}, "Reset"};
            const Button backButton {{884.0f, 626.0f, 108.0f, 54.0f}, "Menu"};
            DrawButton(nextButton, AccentColor(), RAYWHITE);
            DrawButton(resetButton, Color{145, 111, 72, 255}, RAYWHITE);
            DrawButton(backButton, Color{130, 61, 54, 255}, RAYWHITE);

            if (replayMoves_.empty()) {
                DrawText("No replay file found yet.", 250, 922, 24, Color{130, 61, 54, 255});
            } else if (replayIndex_ >= replayMoves_.size()) {
                DrawText("Replay complete.", 320, 922, 24, Color{84, 53, 37, 255});
            }
            break;
        }
    }
}

void App::StartGame(GameMode mode) {
    currentMode_ = mode;
    game_.reset();
    replay::ClearReplay(replayFile_);
    screen_ = Screen::Game;
}

void App::StartReplay() {
    replayMoves_ = replay::LoadMoves(replayFile_);
    replayState_.reset();
    replayIndex_ = 0;
    screen_ = Screen::Replay;
}

void App::BackToMenu() {
    screen_ = Screen::Menu;
}

void App::HandleMenuInput() {
    const Vector2 mouse = GetMousePosition();
    const Button pvp {{86.0f, 260.0f, 320.0f, 72.0f}, "Player vs Player"};
    const Button easy {{86.0f, 356.0f, 320.0f, 72.0f}, "Player vs AI (Easy)"};
    const Button hard {{86.0f, 452.0f, 320.0f, 72.0f}, "Player vs AI (Hard)"};
    const Button replayButton {{86.0f, 548.0f, 320.0f, 72.0f}, "Replay"};
    const Button exitButton {{86.0f, 644.0f, 320.0f, 72.0f}, "Exit"};

    if (ButtonClicked(pvp, mouse)) {
        StartGame(GameMode::PvP);
    } else if (ButtonClicked(easy, mouse)) {
        StartGame(GameMode::PvEEasy);
    } else if (ButtonClicked(hard, mouse)) {
        StartGame(GameMode::PvEHard);
    } else if (ButtonClicked(replayButton, mouse)) {
        StartReplay();
    } else if (ButtonClicked(exitButton, mouse)) {
        exitRequested_ = true;
    }
}

void App::HandleGameInput() {
    const Vector2 mouse = GetMousePosition();
    const Button backButton {{884.0f, 470.0f, 108.0f, 54.0f}, "Menu"};
    if (ButtonClicked(backButton, mouse)) {
        BackToMenu();
        return;
    }

    if (game_.isGameOver()) {
        const Button continueButton {{340.0f, 458.0f, 230.0f, 58.0f}, "Continue"};
        if (ButtonClicked(continueButton, mouse)) {
            BackToMenu();
        }
        return;
    }

    const bool aiMode = currentMode_ != GameMode::PvP;
    const bool humanTurn = !aiMode || game_.currentPlayer() == Cell::White;
    if (humanTurn && IsMouseButtonPressed(MOUSE_LEFT_BUTTON)) {
        const auto grid = MouseToGrid(mouse);
        if (grid.has_value() && game_.placePiece(grid->x, grid->y)) {
            AfterSuccessfulMove();
            PerformAiTurnIfNeeded();
        }
    }
}

void App::HandleReplayInput() {
    const Vector2 mouse = GetMousePosition();
    const Button nextButton {{884.0f, 470.0f, 108.0f, 54.0f}, "Next"};
    const Button resetButton {{884.0f, 548.0f, 108.0f, 54.0f}, "Reset"};
    const Button backButton {{884.0f, 626.0f, 108.0f, 54.0f}, "Menu"};

    if (ButtonClicked(backButton, mouse)) {
        BackToMenu();
        return;
    }
    if (ButtonClicked(resetButton, mouse)) {
        replayState_.reset();
        replayIndex_ = 0;
        return;
    }
    if (ButtonClicked(nextButton, mouse) && replayIndex_ < replayMoves_.size()) {
        replayState_.applyRecordedMove(replayMoves_[replayIndex_]);
        ++replayIndex_;
    }
}

void App::PerformAiTurnIfNeeded() {
    if (game_.isGameOver() || currentMode_ == GameMode::PvP || game_.currentPlayer() != Cell::Black) {
        return;
    }

    std::optional<GridPosition> move;
    if (currentMode_ == GameMode::PvEEasy) {
        move = ai::ChooseEasyMove(game_, rng_);
    } else {
        move = ai::ChooseHardMove(game_);
    }

    if (move.has_value() && game_.placePiece(move->x, move->y)) {
        AfterSuccessfulMove();
    }
}

void App::AfterSuccessfulMove() {
    replay::SaveMoves(replayFile_, game_.moves());

    if (!game_.isGameOver()) {
        return;
    }

    if (game_.winner() == Cell::White) {
        ++whiteWins_;
    } else if (game_.winner() == Cell::Black) {
        ++blackWins_;
    }
}

std::string App::BuildResultText() const {
    if (game_.winner() == Cell::White) {
        return "White wins";
    }
    if (game_.winner() == Cell::Black) {
        return "Black wins";
    }
    return "Draw";
}

}  // namespace gomoku
