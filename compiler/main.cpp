#include <iostream>
#include <string>
#include <vector>
#include <map>
#include <cctype>

using namespace std;

int main() {
    freopen("../input.txt", "r", stdin);
    string src;
    char c;
    while (cin.get(c)) {
        src += c;
    }

    // 2. 建立关键字映射表
    map<string, string> keywords = {
        {"int", "INTSYM"},
        {"double", "DOUBLESYM"},
        {"scanf", "SCANFSYM"},
        {"printf", "PRINTFSYM"},
        {"if", "IFSYM"},
        {"then", "THENSYM"},
        {"while", "WHILESYM"},
        {"do", "DOSYM"}
    };

    vector<pair<string, string>> tokens;
    string error = "";
    int pos = 0;

    // 3. 开始解析代码流
    while (pos < src.length()) {
        char ch = src[pos];

        // 处理空白符
        if (isspace(ch)) {
            pos++;
            continue;
        }

        // 处理注释和除号
        if (ch == '/') {
            if (pos + 1 < src.length() && src[pos+1] == '/') {
                // 单行注释：忽略到换行符为止
                pos += 2;
                while (pos < src.length() && src[pos] != '\n') {
                    pos++;
                }
                continue;
            } else if (pos + 1 < src.length() && src[pos+1] == '*') {
                // 多行注释：忽略到遇到 */ 为止
                pos += 2;
                bool closed = false;
                while (pos + 1 < src.length()) {
                    if (src[pos] == '*' && src[pos+1] == '/') {
                        closed = true;
                        pos += 2;
                        break;
                    }
                    pos++;
                }
                if (!closed) {
                    pos = src.length(); // 没找到则一直忽略到末尾
                }
                continue;
            } else {
                // 这是除号
                tokens.push_back({"/", "DIVISION"});
                pos++;
                continue;
            }
        }

        // 处理标识符和关键字
        if (isalpha(ch)) {
            string id = "";
            while (pos < src.length() && isalnum(src[pos])) {
                id += src[pos++];
            }
            if (keywords.count(id)) {
                tokens.push_back({id, keywords[id]});
            } else {
                tokens.push_back({id, "IDENT"});
            }
            continue;
        }

        // 处理数字（整数与小数）及其错误检测
        if (isdigit(ch) || ch == '.') {
            string num = "";
            while (pos < src.length() && (isdigit(src[pos]) || src[pos] == '.')) {
                num += src[pos++];
            }

            bool has_digit = false;
            int dots = 0;
            for (char nc : num) {
                if (isdigit(nc)) has_digit = true;
                if (nc == '.') dots++;
            }

            // 如果仅仅只包含小数点（比如连续的几个 .），这属于非识别字符
            if (!has_digit) {
                error = "Unrecognizable characters.";
                break;
            }

            // 依据题目给出的1、2、3错误优先级严格进行判断
            if (dots > 1) {
                error = "Malformed number: More than one decimal point in a floating point number.";
                break;
            } else if (dots == 1 && (num.front() == '.' || num.back() == '.')) {
                error = "Malformed number: Decimal point at the beginning or end of a floating point number.";
                break;
            } else {
                string int_part = num.substr(0, num.find('.'));
                // 如果整数部分长度 > 1，并且以 0 开头，说明存在前导零（比如 06 或者 01.23）
                if (int_part.length() > 1 && int_part.front() == '0') {
                    error = "Malformed number: Leading zeros in an integer.";
                    break;
                }
            }

            // 通过错误校验后加入词语流
            if (dots == 0) {
                tokens.push_back({num, "INT"});
            } else {
                tokens.push_back({num, "DOUBLE"});
            }
            continue;
        }

        // 处理其他运算符和界符
        if (ch == '=') {
            if (pos + 1 < src.length() && src[pos+1] == '=') {
                tokens.push_back({"==", "RO"});
                pos += 2;
            } else {
                tokens.push_back({"=", "AO"});
                pos++;
            }
            continue;
        }
        if (ch == '>') {
            if (pos + 1 < src.length() && src[pos+1] == '=') {
                tokens.push_back({">=", "RO"});
                pos += 2;
            } else {
                tokens.push_back({">", "RO"});
                pos++;
            }
            continue;
        }
        if (ch == '<') {
            if (pos + 1 < src.length() && src[pos+1] == '=') {
                tokens.push_back({"<=", "RO"});
                pos += 2;
            } else {
                tokens.push_back({"<", "RO"});
                pos++;
            }
            continue;
        }
        if (ch == '!') {
            if (pos + 1 < src.length() && src[pos+1] == '=') {
                tokens.push_back({"!=", "RO"});
                pos += 2;
            } else {
                tokens.push_back({"!", "LO"});
                pos++;
            }
            continue;
        }
        if (ch == '&') {
            if (pos + 1 < src.length() && src[pos+1] == '&') {
                tokens.push_back({"&&", "LO"});
                pos += 2;
            } else {
                error = "Unrecognizable characters.";
                break;
            }
            continue;
        }
        if (ch == '|') {
            if (pos + 1 < src.length() && src[pos+1] == '|') {
                tokens.push_back({"||", "LO"});
                pos += 2;
            } else {
                error = "Unrecognizable characters.";
                break;
            }
            continue;
        }
        if (ch == '+') { tokens.push_back({"+", "PLUS"}); pos++; continue; }
        if (ch == '-') { tokens.push_back({"-", "MINUS"}); pos++; continue; }
        if (ch == '*') { tokens.push_back({"*", "TIMES"}); pos++; continue; }
        if (ch == ',') { tokens.push_back({",", "COMMA"}); pos++; continue; }
        if (ch == '(' || ch == ')' || ch == '{' || ch == '}') {
            tokens.push_back({string(1, ch), "BRACE"}); pos++; continue;
        }
        if (ch == ';') { tokens.push_back({";", "SEMICOLON"}); pos++; continue; }

        // 如果程序执行到了这里，说明是一个未知的单独字符
        error = "Unrecognizable characters.";
        break;
    }

    // 4. 输出最终结果或拦截到的最早词法错误
    if (error != "") {
        cout << error << "\n";
    } else {
        for (const auto& token : tokens) {
            cout << token.first << " " << token.second << "\n";
        }
    }

    return 0;
}