//
// Created by Lenovo on 2026/3/28.
//

#include <iostream>
#include <vector>
#include <string>
#include <cstring>
#include <algorithm>
#include <cmath>

using namespace std;

enum Color { RED, BLUE, NONE };
enum PieceType { CAPTAIN, GUARD, ELEPHANT, HORSE, CAR, DUCK, SOLDIER, EMPTY };

struct Piece {
    Color color;
    PieceType type;
    Piece(Color c = NONE, PieceType t = EMPTY) : color(c), type(t) {}
    bool isEmpty() const { return type == EMPTY; }
    string colorStr() const {
        return color == RED ? "red" : "blue";
    }
    string typeStr() const {
        static const string names[] = {"captain", "guard", "elephant", "horse", "car", "duck", "soldier", ""};
        return names[type];
    }
    string toString() const {
        return colorStr() + " " + typeStr();
    }
};

class Board {
public:
    static const int ROWS = 10;
    static const int COLS = 9;
    Piece grid[ROWS][COLS];
    Color currentPlayer; // whose turn
    bool gameEnded;
    
    Board() : currentPlayer(RED), gameEnded(false) {
        initBoard();
    }
    
    void initBoard() {
        // clear
        for (int i = 0; i < ROWS; ++i)
            for (int j = 0; j < COLS; ++j)
                grid[i][j] = Piece(NONE, EMPTY);
        
        // Red pieces (bottom side, row 0-4)
        // Row 0
        grid[0][0] = Piece(RED, CAR);
        grid[0][1] = Piece(RED, HORSE);
        grid[0][2] = Piece(RED, ELEPHANT);
        grid[0][3] = Piece(RED, GUARD);
        grid[0][4] = Piece(RED, CAPTAIN);
        grid[0][5] = Piece(RED, GUARD);
        grid[0][6] = Piece(RED, ELEPHANT);
        grid[0][7] = Piece(RED, HORSE);
        grid[0][8] = Piece(RED, CAR);
        // Row 2
        grid[2][1] = Piece(RED, DUCK);
        grid[2][7] = Piece(RED, DUCK);
        // Row 3
        grid[3][0] = Piece(RED, SOLDIER);
        grid[3][2] = Piece(RED, SOLDIER);
        grid[3][4] = Piece(RED, SOLDIER);
        grid[3][6] = Piece(RED, SOLDIER);
        grid[3][8] = Piece(RED, SOLDIER);
        
        // Blue pieces (top side, row 9-5)
        // Row 9
        grid[9][0] = Piece(BLUE, CAR);
        grid[9][1] = Piece(BLUE, HORSE);
        grid[9][2] = Piece(BLUE, ELEPHANT);
        grid[9][3] = Piece(BLUE, GUARD);
        grid[9][4] = Piece(BLUE, CAPTAIN);
        grid[9][5] = Piece(BLUE, GUARD);
        grid[9][6] = Piece(BLUE, ELEPHANT);
        grid[9][7] = Piece(BLUE, HORSE);
        grid[9][8] = Piece(BLUE, CAR);
        // Row 7
        grid[7][1] = Piece(BLUE, DUCK);
        grid[7][7] = Piece(BLUE, DUCK);
        // Row 6
        grid[6][0] = Piece(BLUE, SOLDIER);
        grid[6][2] = Piece(BLUE, SOLDIER);
        grid[6][4] = Piece(BLUE, SOLDIER);
        grid[6][6] = Piece(BLUE, SOLDIER);
        grid[6][8] = Piece(BLUE, SOLDIER);
    }
    
    bool inBoard(int x, int y) const {
        return x >= 0 && x < ROWS && y >= 0 && y < COLS;
    }
    
    // check if there is any piece at (x, y)
    bool hasPiece(int x, int y) const {
        return !grid[x][y].isEmpty();
    }
    
    // check if there is a piece of given color at (x, y)
    bool hasColor(int x, int y, Color c) const {
        return hasPiece(x, y) && grid[x][y].color == c;
    }
    
    // check if there is a piece of opposite color at (x, y)
    bool hasOpponent(int x, int y, Color c) const {
        return hasPiece(x, y) && grid[x][y].color != c;
    }
    
    // check if the path between (x1, y1) and (x2, y2) is clear horizontally/vertically (for car)
    bool isPathClear(int x1, int y1, int x2, int y2) const {
        if (x1 == x2) {
            int dy = y2 > y1 ? 1 : -1;
            for (int y = y1 + dy; y != y2; y += dy)
                if (hasPiece(x1, y)) return false;
        } else if (y1 == y2) {
            int dx = x2 > x1 ? 1 : -1;
            for (int x = x1 + dx; x != x2; x += dx)
                if (hasPiece(x, y1)) return false;
        } else {
            return false;
        }
        return true;
    }
    
    // check if a move is valid according to piece movement rules
    bool isValidMove(int x1, int y1, int x2, int y2) const {
        if (!inBoard(x1, y1) || !inBoard(x2, y2)) return false;
        const Piece& p = grid[x1][y1];
        if (p.isEmpty()) return false;
        if (hasColor(x2, y2, p.color)) return false; // cannot move onto own piece
        
        int dx = x2 - x1;
        int dy = y2 - y1;
        
        switch (p.type) {
            case CAPTAIN:
                // one step orthogonal
                return (abs(dx) == 1 && dy == 0) || (dx == 0 && abs(dy) == 1);
            case GUARD:
                // one step diagonal
                return abs(dx) == 1 && abs(dy) == 1;
            case ELEPHANT: {
                // elephant moves two squares diagonally, must not have piece at the middle
                if (abs(dx) != 2 || abs(dy) != 2) return false;
                int mx = x1 + dx / 2;
                int my = y1 + dy / 2;
                if (!inBoard(mx, my)) return false;
                return !hasPiece(mx, my);
            }
            case HORSE: {
                // horse moves like Chinese chess horse: one step orthogonal then one step diagonal
                // but cannot have piece blocking the orthogonal step
                if (abs(dx) == 2 && abs(dy) == 1) {
                    int mx = x1 + dx / 2;
                    int my = y1;
                    return !hasPiece(mx, my);
                } else if (abs(dx) == 1 && abs(dy) == 2) {
                    int mx = x1;
                    int my = y1 + dy / 2;
                    return !hasPiece(mx, my);
                }
                return false;
            }
            case CAR:
                // rook moves horizontally/vertically any distance, path must be clear
                return (x1 == x2 || y1 == y2) && isPathClear(x1, y1, x2, y2);
            case DUCK: {
                // duck moves like extended horse: three steps orthogonal then two steps diagonal
                // For any sx,sy in {1,-1}:
                // 1. If (x+sx*2, y+sy*1) and (x+sx*1, y) are empty, then (x+sx*3, y+sy*2) reachable.
                // 2. If (x+sx*1, y+sy*2) and (x, y+sy*1) are empty, then (x+sx*2, y+sy*3) reachable.
                for (int sx = -1; sx <= 1; sx += 2) {
                    for (int sy = -1; sy <= 1; sy += 2) {
                        // first pattern: (x+sx*3, y+sy*2)
                        if (dx == sx * 3 && dy == sy * 2) {
                            int block1_x = x1 + sx * 2;
                            int block1_y = y1 + sy * 1;
                            int block2_x = x1 + sx * 1;
                            int block2_y = y1;
                            if (!inBoard(block1_x, block1_y) || !inBoard(block2_x, block2_y)) continue;
                            if (!hasPiece(block1_x, block1_y) && !hasPiece(block2_x, block2_y))
                                return true;
                        }
                        // second pattern: (x+sx*2, y+sy*3)
                        if (dx == sx * 2 && dy == sy * 3) {
                            int block1_x = x1 + sx * 1;
                            int block1_y = y1 + sy * 2;
                            int block2_x = x1;
                            int block2_y = y1 + sy * 1;
                            if (!inBoard(block1_x, block1_y) || !inBoard(block2_x, block2_y)) continue;
                            if (!hasPiece(block1_x, block1_y) && !hasPiece(block2_x, block2_y))
                                return true;
                        }
                    }
                }
                return false;
            }
            case SOLDIER:
                // soldier moves one step in any of eight directions (king + diagonal)
                return (abs(dx) <= 1 && abs(dy) <= 1 && !(dx == 0 && dy == 0));
            default:
                return false;
        }
    }
    
    // perform a move, assuming it's valid
    // returns captured piece (if any)
    Piece move(int x1, int y1, int x2, int y2) {
        Piece captured = grid[x2][y2];
        grid[x2][y2] = grid[x1][y1];
        grid[x1][y1] = Piece(NONE, EMPTY);
        return captured;
    }
    
    // undo a move (for checking checkmate)
    void undoMove(int x1, int y1, int x2, int y2, const Piece& captured) {
        grid[x1][y1] = grid[x2][y2];
        grid[x2][y2] = captured;
    }
    
    // find the position of the captain of given color
    pair<int, int> findCaptain(Color c) const {
        for (int i = 0; i < ROWS; ++i)
            for (int j = 0; j < COLS; ++j)
                if (grid[i][j].color == c && grid[i][j].type == CAPTAIN)
                    return {i, j};
        return {-1, -1}; // should not happen
    }
    
    // check if the captain of given color is under attack (i.e., opponent can capture it)
    bool isUnderAttack(Color c) const {
        Color opp = (c == RED) ? BLUE : RED;
        pair<int, int> pos = findCaptain(c);
        int cx = pos.first, cy = pos.second;
        if (cx == -1) return false; // captain already captured (game ended)
        
        // check all opponent pieces to see if any can move to captain's square
        for (int i = 0; i < ROWS; ++i) {
            for (int j = 0; j < COLS; ++j) {
                if (grid[i][j].color == opp) {
                    if (isValidMove(i, j, cx, cy))
                        return true;
                }
            }
        }
        return false;
    }
    
    // check if there is any legal move for the given color (used to determine checkmate)
    bool hasLegalMove(Color c) {
        // iterate over all pieces of color c
        for (int i = 0; i < ROWS; ++i) {
            for (int j = 0; j < COLS; ++j) {
                if (grid[i][j].color == c) {
                    // try all possible destinations
                    for (int x2 = 0; x2 < ROWS; ++x2) {
                        for (int y2 = 0; y2 < COLS; ++y2) {
                            if (isValidMove(i, j, x2, y2)) {
                                // simulate move
                                Piece captured = move(i, j, x2, y2);
                                bool underAttack = isUnderAttack(c);
                                undoMove(i, j, x2, y2, captured);
                                if (!underAttack) {
                                    return true;
                                }
                            }
                        }
                    }
                }
            }
        }
        return false;
    }
    
    // check if the move results in a check (将军)
    bool moveResultsInCheck(int x1, int y1, int x2, int y2) {
        Piece captured = move(x1, y1, x2, y2);
        bool check = isUnderAttack(currentPlayer == RED ? BLUE : RED);
        undoMove(x1, y1, x2, y2, captured);
        return check;
    }
    
    // process a command, return whether it's valid, and output info
    bool processCommand(int x1, int y1, int x2, int y2, string& movedPiece, string& capturedPiece, bool& check, bool& gameEnd) {
        if (gameEnded) return false;
        if (!inBoard(x1, y1) || !inBoard(x2, y2)) return false;
        if (!hasColor(x1, y1, currentPlayer)) return false;
        if (!isValidMove(x1, y1, x2, y2)) return false;
        
        // now valid move
        movedPiece = grid[x1][y1].toString();
        Piece captured = move(x1, y1, x2, y2);
        capturedPiece = captured.isEmpty() ? "NA" : captured.toString();
        
        // opponent's color (the player who just moved is currentPlayer, opponent is the other)
        Color opp = (currentPlayer == RED) ? BLUE : RED;
        
        // check if opponent's captain is captured
        pair<int, int> pos = findCaptain(opp);
        int cx = pos.first, cy = pos.second;
        if (cx == -1) {
            gameEnded = true;
            gameEnd = true;
            check = false; // after game ends, no check situation
            // still need to switch player for consistency
            currentPlayer = opp;
            return true;
        }
        
        // check if the move results in check for the opponent
        check = isUnderAttack(opp);
        
        // switch player
        currentPlayer = opp;
        
        gameEnd = false;
        return true;
    }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    
    Board board;
    int Q;
    cin >> Q;
    while (Q--) {
        int xs, ys, xt, yt;
        cin >> xs >> ys >> xt >> yt;
        string moved, captured;
        bool check = false, gameEnd = false;
        bool valid = board.processCommand(xs, ys, xt, yt, moved, captured, check, gameEnd);
        if (valid) {
            cout << moved << ";" << captured << ";" << (check ? "yes" : "no") << ";" << (gameEnd ? "yes" : "no") << "\n";
        } else {
            cout << "Invalid command\n";
        }
    }
    return 0;
}
