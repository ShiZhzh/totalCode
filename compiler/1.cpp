#include <bits/stdc++.h>
using namespace std;

static bool isLetter(char c) {
    return isalpha(static_cast<unsigned char>(c));
}

static bool isDigit(char c) {
    return isdigit(static_cast<unsigned char>(c));
}

static bool hasLeadingZero(const string& integerPart) {
    return integerPart.size() > 1 && integerPart[0] == '0';
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    freopen("../input.txt", "r", stdin);
    // 读取完整输入，不假设行长、字符数、符号数
    string src((istreambuf_iterator<char>(cin)), istreambuf_iterator<char>());

    unordered_map<string, string> keywords = {
        {"int", "INTSYM"},
        {"double", "DOUBLESYM"},
        {"scanf", "SCANFSYM"},
        {"printf", "PRINTFSYM"},
        {"if", "IFSYM"},
        {"then", "THENSYM"},
        {"while", "WHILESYM"},
        {"do", "DOSYM"}
    };

    unordered_map<string, string> twoOps = {
        {"==", "RO"},
        {">=", "RO"},
        {"<=", "RO"},
        {"||", "LO"},
        {"&&", "LO"},
        {"!=", "RO"}
    };

    unordered_map<char, string> oneOps = {
        {'=', "AO"},
        {'>', "RO"},
        {'<', "RO"},
        {'!', "LO"},
        {'+', "PLUS"},
        {'-', "MINUS"},
        {'*', "TIMES"},
        {'/', "DIVISION"},
        {',', "COMMA"},
        {'(', "BRACE"},
        {')', "BRACE"},
        {'{', "BRACE"},
        {'}', "BRACE"},
        {';', "SEMICOLON"}
    };

    vector<pair<string, string>> tokens;
    size_t i = 0;
    size_t n = src.size();

    auto printError = [](const string& msg) {
        cout << msg << '\n';
    };

    while (i < n) {
        char c = src[i];

        // 1. 跳过空白符
        if (isspace(static_cast<unsigned char>(c))) {
            ++i;
            continue;
        }

        // 2. 标识符或关键字：<字母>{<字母>|<数字>}
        if (isLetter(c)) {
            size_t start = i;
            while (i < n && (isLetter(src[i]) || isDigit(src[i]))) {
                ++i;
            }

            string word = src.substr(start, i - start);

            if (keywords.count(word)) {
                tokens.push_back({word, keywords[word]});
            } else {
                tokens.push_back({word, "IDENT"});
            }

            continue;
        }

        // 3. 数字：整数 / 小数 / 数字格式错误
        // 注意：以 '.' 开头也进入这里，用于识别 .0199 这类错误
        if (isDigit(c) || c == '.') {
            size_t start = i;
            int dotCount = 0;

            while (i < n && (isDigit(src[i]) || src[i] == '.')) {
                if (src[i] == '.') {
                    ++dotCount;
                }
                ++i;
            }

            string num = src.substr(start, i - start);

            // 数字错误优先级：
            // 1. 多个小数点
            // 2. 小数点在开头或结尾
            // 3. 整数部分前导零
            if (dotCount > 1) {
                printError("Malformed number: More than one decimal point in a floating point number.");
                return 0;
            }

            if (dotCount == 1) {
                if (num.front() == '.' || num.back() == '.') {
                    printError("Malformed number: Decimal point at the beginning or end of a floating point number.");
                    return 0;
                }

                string integerPart = num.substr(0, num.find('.'));

                if (hasLeadingZero(integerPart)) {
                    printError("Malformed number: Leading zeros in an integer.");
                    return 0;
                }

                tokens.push_back({num, "DOUBLE"});
            } else {
                if (hasLeadingZero(num)) {
                    printError("Malformed number: Leading zeros in an integer.");
                    return 0;
                }

                tokens.push_back({num, "INT"});
            }

            continue;
        }

        // 4. 注释和除号
        if (c == '/') {
            // 单行注释 //
            if (i + 1 < n && src[i + 1] == '/') {
                i += 2;
                while (i < n && src[i] != '\n') {
                    ++i;
                }
                continue;
            }

            // 多行注释 /* */
            // 若没有匹配的 */，则从 /* 到文件末尾都视为注释
            if (i + 1 < n && src[i + 1] == '*') {
                i += 2;

                while (i + 1 < n && !(src[i] == '*' && src[i + 1] == '/')) {
                    ++i;
                }

                if (i + 1 < n) {
                    i += 2;
                } else {
                    i = n;
                }

                continue;
            }

            // 普通除号
            tokens.push_back({"/", "DIVISION"});
            ++i;
            continue;
        }

        // 5. 双字符运算符
        if (i + 1 < n) {
            string op2 = src.substr(i, 2);

            if (twoOps.count(op2)) {
                tokens.push_back({op2, twoOps[op2]});
                i += 2;
                continue;
            }
        }

        // 6. 单字符运算符或分隔符
        if (oneOps.count(c)) {
            tokens.push_back({string(1, c), oneOps[c]});
            ++i;
            continue;
        }

        // 7. 不能识别的字符，包括单独出现的 & 和 |
        printError("Unrecognizable characters.");
        return 0;
    }

    // 没有词法错误，输出单词流
    for (auto& token : tokens) {
        cout << token.first << ' ' << token.second << '\n';
    }

    return 0;
}