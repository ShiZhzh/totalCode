#include <bits/stdc++.h>
using namespace std;

// 位置结构
struct Position {
    int row = 1, col = 1;
    Position() = default;
    Position(const int r, const int c) : row(r), col(c) {}
    bool operator<(const Position &p) const {
        return row == p.row ? col < p.col : row < p.row;
    }
    bool operator==(const Position &p) const {
        return row == p.row && col == p.col;
    }
    bool operator!=(const Position &p) const {
        return !(*this == p);
    }
};
class Editor {
    vector<string> doc;           // 文档内容
    vector<string> clip;          // 剪贴板内容
    vector<string> sel;           // 选区内容的临时存储
    Position cur;                 // 光标位置
    Position selectionAnchor;     // 选择锚点（用于选择）
    bool Shift = false;           // 粘滞功能状态
    bool selected = false;        // 是否处于选中状态
    Position selectionRange[2];   // 选中区域的起点和终点
    istream& in;                  // 输入流
    ostream& out;                 // 输出流

public:
    // 构造函数
    explicit Editor(istream& input = cin, ostream& output = cout)
        : in(input), out(output) {
        // 初始化一个空行
        doc.emplace_back("");
    }
    // 辅助函数
    static int getLineIndex(const Position &p) { return p.row - 1; }
    static int getCharIndex(const Position &p) { return p.col - 2; }
    [[nodiscard]] int getLineFullLength(const Position &p) const { return doc[getLineIndex(p)].length(); }
    // 获取可见行长度（不含换行符）
    [[nodiscard]] int getLineVisibleLength(const Position &p) const {
        if (!doc[getLineIndex(p)].empty() && doc[getLineIndex(p)].back() == '\n')
            return doc[getLineIndex(p)].length() - 1;
        return getLineFullLength(p);
    }
    // 获取光标左侧子串
    [[nodiscard]] string getLeftSubstring(const Position &p) const {
        return doc[getLineIndex(p)].substr(0, p.col - 1);
    }
    // 获取光标右侧子串
    [[nodiscard]] string getRightSubstring(const Position &p) const {
        return doc[getLineIndex(p)].substr(p.col - 1);
    }
    // 获取可见行内容（不含换行符）
    [[nodiscard]] string getLineVisibleContent(const Position &p) const {
        return doc[getLineIndex(p)].substr(0, getLineVisibleLength(p));
    }
    // 复制功能
    void copyToBuffer(vector<string> &targetBuffer) const {
        if (selected) {
            targetBuffer.clear();
            if (selectionRange[0].row == selectionRange[1].row) {
                const int leftIndex = getCharIndex(selectionRange[0]) + 1;
                if (const int rightIndex = getCharIndex(selectionRange[1]); leftIndex >= 0 && rightIndex >= 0)
                    targetBuffer.push_back(doc[getLineIndex(selectionRange[1])].substr(leftIndex, rightIndex - leftIndex + 1));
            } else {
                const int startCharIndex = getCharIndex(selectionRange[0]) + 1;
                const int startLineIndex = getLineIndex(selectionRange[0]);
                const int endCharIndex = getCharIndex(selectionRange[1]);
                const int endLineIndex = getLineIndex(selectionRange[1]);
                if (startCharIndex >= 0)
                    targetBuffer.push_back(doc[startLineIndex].substr(startCharIndex));
                else
                    targetBuffer.push_back(doc[startLineIndex]);
                for (int i = startLineIndex + 1; i < endLineIndex; i++) {
                    const string& tempLine = doc[i];
                    targetBuffer.push_back(tempLine);
                }
                if (endCharIndex >= 0)
                    targetBuffer.push_back(doc[endLineIndex].substr(0, endCharIndex + 1));
            }
            return;
        }
        if (getLineVisibleLength(cur) != 0) {
            targetBuffer.clear();
            targetBuffer.push_back(getLineVisibleContent(cur));
        }
    }
    // 获取选区内容
    vector<string> getSelectionContent() {
        vector<string> content;
        if (selected) {
            copyToBuffer(sel);
            content = sel;
        } else {
            content = doc;
        }
        return content;
    }
    // 移动光标
    void moveCursor(const int moveType) {
        selected = false;
        bool needAdjustCol = false;
        
        switch (moveType) {
            case 1: // Home
                cur.col = 1;
                break;
            case 2: // End
                cur.col = getLineVisibleLength(cur) + 1;
                break;
            case 3: // Up
                if (cur.row == 1)
                    return;
                needAdjustCol = false;
                if (getLineVisibleLength(Position(cur.row - 1, cur.col)) < cur.col - 1)
                    needAdjustCol = true;
                --cur.row;
                if (needAdjustCol)
                    moveCursor(2);
                break;
            case 4: // Down
                if (cur.row == doc.size())
                    return;
                needAdjustCol = false;
                if (getLineVisibleLength(Position(cur.row + 1, cur.col)) < cur.col - 1)
                    needAdjustCol = true;
                ++cur.row;
                if (needAdjustCol)
                    moveCursor(2);
                break;
            case 5: // Left
                if (cur.row == 1 && cur.col == 1)
                    return;
                if (cur.col == 1) {
                    moveCursor(3);
                    moveCursor(2);
                    return;
                }
                --cur.col;
                break;
            case 6: // Right
                if (cur.row == doc.size() && cur.col == getLineVisibleLength(cur) + 1)
                    return;
                if (cur.col == getLineVisibleLength(cur) + 1) {
                    moveCursor(4);
                    moveCursor(1);
                    return;
                }
                ++cur.col;
                break;
            case 7: // 特殊情况，与End类似但末尾再加1
                cur.col = getLineVisibleLength(cur) + 2;
                break;
            default: ;
        }
    }
    // 在下一行创建并插入字符串
    void insertNewLineWithContent(const string& content) {
        auto insertPos = doc.begin();
        for (int i = 1; i <= getLineIndex(cur); i++)
            ++insertPos;
        doc.insert(++insertPos, content);
        moveCursor(4);
        moveCursor(2);
    }
    // 删除操作
    void deleteText(const int deleteType) {
        vector<string>::iterator deletePos;
        string leftPart, rightPart;
        
        if (selected) {
            copyToBuffer(sel);
            leftPart = getLeftSubstring(selectionRange[0]);
            rightPart = getRightSubstring(selectionRange[1]);
            cur = selectionRange[0];
            doc[getLineIndex(selectionRange[0])] = leftPart + rightPart;
            const int firstDelLineIndex = getLineIndex(selectionRange[0]) + 1;
            for (const int i = firstDelLineIndex; i <= selectionRange[1].row - 1;) {
                deletePos = doc.begin();
                for (int j = 1; j <= i; j++)
                    ++deletePos;
                doc.erase(deletePos);
                --selectionRange[1].row;
            }
            selected = false;
            if (cur.row > doc.size()) {
                moveCursor(3);
                moveCursor(2);
            }
            return;
        }
        switch (deleteType) {
            case 1: // Del
                if (getLineIndex(cur) + 1 == doc.size() && getCharIndex(cur) == getLineVisibleLength(cur) - 1)
                    return;
                if (getCharIndex(cur) == getLineVisibleLength(cur) - 1) {
                    doc[getLineIndex(cur)] = getLineVisibleContent(cur) + doc[getLineIndex(cur) + 1];
                    deletePos = doc.begin();
                    for (int i = 1; i <= getLineIndex(cur); i++)
                        ++deletePos;
                    doc.erase(++deletePos);
                    return;
                }
                leftPart = getLeftSubstring(cur);
                rightPart = getRightSubstring(cur).substr(1);
                doc[getLineIndex(cur)] = leftPart + rightPart;
                break;
            case 2: // Backspace
                if (getCharIndex(cur) == -1 && getLineIndex(cur) == 0)
                    return;
                if (getCharIndex(cur) == -1) {
                    const Position tempCursor = cur;
                    moveCursor(3);
                    moveCursor(2);
                    doc[getLineIndex(tempCursor) - 1] = getLineVisibleContent(Position(tempCursor.row - 1, tempCursor.col)) + doc[getLineIndex(tempCursor)];
                    deletePos = doc.begin();
                    for (int i = 1; i <= getLineIndex(tempCursor); i++)
                        ++deletePos;
                    doc.erase(deletePos);
                    return;
                }
                leftPart = getLeftSubstring(cur).substr(0, getCharIndex(cur));
                rightPart = getRightSubstring(cur);
                doc[getLineIndex(cur)] = leftPart + rightPart;
                --cur.col;
                break;
            default: ;
        }
    }

    // 插入操作
    void insertText(const int insertType, const string& content) {
        vector<string>::iterator insertPos;
        string leftPart, rightPart;
        
        if (selected) {
            if (insertType == 4 && clip.empty())
                return;
            if (selectionRange[1] == selectionRange[0]) {
                cur = selectionRange[1];
                selected = false;
                insertText(insertType, content);
                return;
            }
            deleteText(1);
            insertText(insertType, content);
            selected = false;
            return;
        }
        switch (insertType) {
            case 1: // Char
                doc[getLineIndex(cur)] = getLeftSubstring(cur) + content + getRightSubstring(cur);
                cur.col += content.length();
                break;
            case 2: // Enter
                rightPart = getRightSubstring(cur);
                doc[getLineIndex(cur)] = getLeftSubstring(cur) + "\n";
                insertPos = doc.begin();
                for (int i = 1; i <= getLineIndex(cur); i++)
                    ++insertPos;
                doc.insert(++insertPos, rightPart);
                moveCursor(4);
                moveCursor(1);
                break;
            case 3: // Space
                doc[getLineIndex(cur)] = getLeftSubstring(cur) + " " + getRightSubstring(cur);
                ++cur.col;
                break;
            case 4: // Paste
                if (clip.empty())
                    return;
                rightPart = getRightSubstring(cur);
                if (clip.size() == 1 && (clip[0].empty() || clip[0].back() != '\n')) {
                    doc[getLineIndex(cur)] = getLeftSubstring(cur) + clip[0] + rightPart;
                    for (int i = 0; i < clip[0].size(); i++)
                        moveCursor(6);
                } else {
                    int currentLine = -1;
                    doc[getLineIndex(cur)] = getLeftSubstring(cur) + clip[++currentLine];
                    for (int i = 1; i < clip.size() - 1; i++)
                        insertNewLineWithContent(clip[++currentLine]);
                    if (clip.back().empty() || clip.back().back() != '\n') {
                        if (currentLine + 1 <= clip.size() - 1)
                            insertNewLineWithContent(clip.back() + rightPart);
                        moveCursor(1);
                        for (int i = 0; i < clip.back().size(); i++)
                            moveCursor(6);
                    } else {
                        if (currentLine + 1 <= clip.size() - 1)
                            insertNewLineWithContent(clip.back());
                        insertNewLineWithContent(rightPart);
                        moveCursor(1);
                    }
                }
                break;
            default: ;
        }
    }
    // 查找功能
    int searchText(const string& keyword) {
        const vector<string> searchRange = getSelectionContent();
        int matchCount = 0;
        for (const string& line : searchRange) {
            string tempLine = line;
            int foundPos = 0;
            while (foundPos < tempLine.length() && (foundPos = tempLine.find(keyword, foundPos)) != string::npos) {
                ++matchCount;
                tempLine = tempLine.substr(foundPos + 1);
                foundPos = 0;
            }
        }
        return matchCount;
    }
    // 切换粘滞功能
    void toggleShiftMode() {
        Shift = !Shift;
        if (Shift) {
            if (selected) {
                selected = false;
                return;
            }
            selectionAnchor = cur;
        } else {
            if (selectionAnchor == cur)
                return;
            if (selectionAnchor < cur) {
                selectionRange[0] = selectionAnchor;
                selectionRange[1] = cur;
            } else {
                selectionRange[1] = selectionAnchor;
                selectionRange[0] = cur;
            }
            selected = true;
        }
    }
    // 统计字数
    int countCharacters() {
        const vector<string> contentToCount = getSelectionContent();
        int charCount = 0;
        for (const string& line : contentToCount)
            for (const char c : line)
                if (c != ' ' && c != '\n')
                    charCount++;
        return charCount;
    }
    // 打印记事本内容
    void printDocument() const {
        for (const string& line : doc)
            if (!line.empty())
                out << line;
        out << endl;
    }
    // 处理命令的主方法
    void run(const int n) {
        string operation, argument;
        for (int i = 0; i < n; i++) {
            in >> operation;

            if (operation == "MOVE") {
                in >> argument;
                if (argument == "Home") moveCursor(1);
                else if (argument == "End") moveCursor(2);
                else if (argument == "Up") moveCursor(3);
                else if (argument == "Down") moveCursor(4);
                else if (argument == "Left") moveCursor(5);
                else if (argument == "Right") moveCursor(6);
            }
            else if (operation == "INSERT") {
                in >> argument;
                if (argument == "Char") {
                    string character;
                    in >> character;
                    insertText(1, character);
                }
                else if (argument == "Enter") insertText(2, "null");
                else if (argument == "Space") insertText(3, "null");
                else if (argument == "Paste") insertText(4, "null");
            }
            else if (operation == "REMOVE") {
                in >> argument;
                if (argument == "Del") deleteText(1);
                else if (argument == "Backspace") deleteText(2);
            }
            else if (operation == "SHIFT") {
                toggleShiftMode();
            }
            else if (operation == "FIND") {
                in >> argument;
                out << searchText(argument) << endl;
            }
            else if (operation == "COUNT") {
                out << countCharacters() << endl;
            }
            else if (operation == "COPY") {
                copyToBuffer(clip);
            }
            else if (operation == "PRINT") {
                printDocument();
            }
        }
    }
};
int main() {
    ifstream fin("../t1/1.in");
    ofstream fout("../t1/my.txt");
    int n;
    fin >> n;
    Editor editor(fin, fout);
    editor.run(n);
    fin.close();
    fout.close();
    return 0;
}