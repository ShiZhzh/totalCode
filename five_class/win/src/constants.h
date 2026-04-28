#pragma once

namespace gomoku {

constexpr int kBoardArraySize = 17;
constexpr int kPlayableMin = 1;
constexpr int kPlayableMax = 15;
constexpr int kPlayableCount = 15;

constexpr int kWindowWidth = 1040;
constexpr int kWindowHeight = 980;

constexpr int kBoardLeft = 72;
constexpr int kBoardTop = 82;
constexpr int kCellSize = 54;
constexpr int kStoneRadius = 22;
constexpr int kBoardPixelSize = kCellSize * (kPlayableCount - 1);
constexpr int kBoardRight = kBoardLeft + kBoardPixelSize;
constexpr int kBoardBottom = kBoardTop + kBoardPixelSize;

constexpr int kSidebarLeft = 860;
constexpr int kSidebarWidth = 150;

}  // namespace gomoku
