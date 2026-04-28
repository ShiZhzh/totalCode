#include <bits/stdc++.h>
using namespace std;

struct Token {
    string type;   // ID, UINT, UFLOAT, keyword, symbol, END
    string lexeme;
};

struct Symbol {
    string name;
    string type;   // int / double
    int offset;
    bool assigned = false;
};

struct Quad {
    string op;
    string arg1;
    string arg2;
    string result;
};

struct ExprAttr {
    string place;
    string type;   // int / double
};

struct BoolAttr {
    vector<int> truelist;
    vector<int> falselist;
};

struct StmtAttr {
    vector<int> nextlist;
};

class Compiler {
private:
    vector<Token> tokens;
    int pos = 0;

    vector<Symbol> symtab;
    unordered_map<string, int> symIndex;

    vector<Quad> quads;

    int OFFSET = 0;
    int tempCnt = 0;

    bool syntaxError = false;

public:
    Compiler(const string& src) {
        lexer(src);
    }

    void compile() {
        parseProgram();

        if (syntaxError || cur().type != "END") {
            cout << "Syntax Error";
            return;
        }

        printResult();
    }

private:
    Token cur() {
        if (pos >= (int)tokens.size()) return {"END", ""};
        return tokens[pos];
    }

    Token peek(int k = 1) {
        int p = pos + k;
        if (p >= (int)tokens.size()) return {"END", ""};
        return tokens[p];
    }

    bool acceptLexeme(const string& s) {
        if (cur().lexeme == s) {
            pos++;
            return true;
        }
        return false;
    }

    bool acceptType(const string& t) {
        if (cur().type == t) {
            pos++;
            return true;
        }
        return false;
    }

    void error() {
        syntaxError = true;
    }

    // =======================
    // 词法分析
    // =======================
    bool isLetter(char c) {
        return isalpha((unsigned char)c);
    }

    bool isDigit(char c) {
        return isdigit((unsigned char)c);
    }

    void lexer(const string& src) {
        unordered_set<string> keywords = {
            "int", "double", "scanf", "printf",
            "if", "then", "while", "do"
        };

        unordered_set<string> twoSymbols = {
            "==", "!=", "<=", ">=", "&&", "||"
        };

        unordered_set<char> oneSymbols = {
            ',', ';', '+', '-', '*', '/', '=', '<', '>',
            '(', ')', '{', '}', '!'
        };

        int n = src.size();
        int i = 0;

        while (i < n) {
            char c = src[i];

            if (isspace((unsigned char)c)) {
                i++;
                continue;
            }

            // 注释与除号
            if (c == '/') {
                if (i + 1 < n && src[i + 1] == '/') {
                    i += 2;
                    while (i < n && src[i] != '\n') i++;
                    continue;
                }

                if (i + 1 < n && src[i + 1] == '*') {
                    i += 2;
                    while (i + 1 < n && !(src[i] == '*' && src[i + 1] == '/')) {
                        i++;
                    }
                    if (i + 1 < n) i += 2;
                    else i = n;
                    continue;
                }

                tokens.push_back({"/", "/"});
                i++;
                continue;
            }

            // 标识符或关键字
            if (isLetter(c)) {
                int st = i;
                while (i < n && (isLetter(src[i]) || isDigit(src[i]))) i++;

                string w = src.substr(st, i - st);

                if (keywords.count(w)) tokens.push_back({w, w});
                else tokens.push_back({"ID", w});

                continue;
            }

            // 数字
            if (isDigit(c)) {
                int st = i;
                bool hasDot = false;

                while (i < n && (isDigit(src[i]) || src[i] == '.')) {
                    if (src[i] == '.') hasDot = true;
                    i++;
                }

                string num = src.substr(st, i - st);

                if (hasDot) tokens.push_back({"UFLOAT", num});
                else tokens.push_back({"UINT", num});

                continue;
            }

            // 双字符符号
            if (i + 1 < n) {
                string s2 = src.substr(i, 2);
                if (twoSymbols.count(s2)) {
                    tokens.push_back({s2, s2});
                    i += 2;
                    continue;
                }
            }

            // 单字符符号
            if (oneSymbols.count(c)) {
                string s(1, c);
                tokens.push_back({s, s});
                i++;
                continue;
            }

            // 实验二默认没有词法错误，这里统一视为语法错误
            error();
            return;
        }

        tokens.push_back({"END", ""});
    }

    // =======================
    // 工具函数
    // =======================
    int nxq() {
        return quads.size();
    }

    void gen(const string& op, const string& a1, const string& a2, const string& res) {
        quads.push_back({op, a1, a2, res});
    }

    vector<int> mklist(int x) {
        return vector<int>{x};
    }

    vector<int> mergeList(vector<int> a, vector<int> b) {
        a.insert(a.end(), b.begin(), b.end());
        return a;
    }

    void backpatch(const vector<int>& lst, int target) {
        for (int i : lst) {
            if (i >= 0 && i < (int)quads.size()) {
                quads[i].result = to_string(target);
            }
        }
    }

    string newtemp(const string& type) {
        string name = "T" + to_string(tempCnt) + "_";
        if (type == "double") name += "d";
        else name += "i";
        tempCnt++;
        return name;
    }

    string typeCode(const string& type) {
        return type == "int" ? "0" : "1";
    }

    string formatFloat(const string& s) {
        double v = stod(s);
        return to_string(v);
    }

    int lookupIndex(const string& name) {
        if (!symIndex.count(name)) {
            error();
            return -1;
        }
        return symIndex[name];
    }

    string lookup(const string& name) {
        int idx = lookupIndex(name);
        if (idx < 0) return "";
        return "TB" + to_string(idx);
    }

    string lookupType(const string& name) {
        int idx = lookupIndex(name);
        if (idx < 0) return "int";
        return symtab[idx].type;
    }

    bool isAssigned(const string& name) {
        int idx = lookupIndex(name);
        if (idx < 0) return false;
        return symtab[idx].assigned;
    }

    void markAssigned(const string& name) {
        int idx = lookupIndex(name);
        if (idx >= 0) symtab[idx].assigned = true;
    }

    void enterSymbol(const string& name, const string& type) {
        if (symIndex.count(name)) {
            error();
            return;
        }

        int idx = symtab.size();
        symIndex[name] = idx;

        symtab.push_back({name, type, OFFSET, false});

        if (type == "int") OFFSET += 4;
        else OFFSET += 8;
    }

    bool isStatementStart() {
        string lx = cur().lexeme;
        return cur().type == "ID" || lx == "scanf" || lx == "printf" ||
               lx == "while" || lx == "if" || lx == "{";
    }

    bool isRelOp(const string& s) {
        return s == "==" || s == "!=" || s == "<" || s == "<=" ||
               s == ">" || s == ">=";
    }

    // =======================
    // 程序结构
    // =======================
    void parseProgram() {
        parseDeclarations();

        StmtAttr s = parseStatement();
        if (syntaxError) return;

        backpatch(s.nextlist, nxq());
        gen("End", "-", "-", "-");
    }

    void parseDeclarations() {
        if (cur().lexeme != "int" && cur().lexeme != "double") {
            error();
            return;
        }

        while (cur().lexeme == "int" || cur().lexeme == "double") {
            string type = cur().lexeme;
            pos++;

            if (cur().type != "ID") {
                error();
                return;
            }

            enterSymbol(cur().lexeme, type);
            pos++;

            while (acceptLexeme(",")) {
                if (cur().type != "ID") {
                    error();
                    return;
                }

                enterSymbol(cur().lexeme, type);
                pos++;
            }

            if (!acceptLexeme(";")) {
                error();
                return;
            }
        }
    }

    // =======================
    // 语句
    // =======================
    StmtAttr parseStatement() {
        StmtAttr st;

        if (syntaxError) return st;

        if (cur().type == "ID") {
            parseAssign();
            return st;
        }

        if (cur().lexeme == "scanf") {
            parseScanf();
            return st;
        }

        if (cur().lexeme == "printf") {
            parsePrintf();
            return st;
        }

        if (cur().lexeme == "{") {
            return parseBlock();
        }

        if (cur().lexeme == "while") {
            return parseWhile();
        }

        if (cur().lexeme == "if") {
            return parseIf();
        }

        // STATEMENT -> 空
        return st;
    }

    void parseAssign() {
        string name = cur().lexeme;

        if (!symIndex.count(name)) {
            error();
            return;
        }

        pos++;

        if (!acceptLexeme("=")) {
            error();
            return;
        }

        ExprAttr e = parseExpr();
        if (syntaxError) return;

        string p = lookup(name);
        gen("=", e.place, "-", p);
        markAssigned(name);
    }

    StmtAttr parseBlock() {
        StmtAttr l;

        if (!acceptLexeme("{")) {
            error();
            return l;
        }

        l = parseStatement();
        if (syntaxError) return l;

        while (acceptLexeme(";")) {
            if (cur().lexeme == "}") {
                pos++;
                return l;
            }

            int marker = nxq();
            StmtAttr s = parseStatement();
            if (syntaxError) return l;

            backpatch(l.nextlist, marker);
            l.nextlist = s.nextlist;
        }

        error();
        return l;
    }

    StmtAttr parseWhile() {
        StmtAttr st;

        if (!acceptLexeme("while")) {
            error();
            return st;
        }

        int n1 = nxq();

        BoolAttr b = parseB();
        if (syntaxError) return st;

        if (!acceptLexeme("do")) {
            error();
            return st;
        }

        int n2 = nxq();

        StmtAttr s = parseStatement();
        if (syntaxError) return st;

        backpatch(s.nextlist, n1);
        backpatch(b.truelist, n2);

        st.nextlist = b.falselist;

        gen("j", "-", "-", to_string(n1));

        return st;
    }

    StmtAttr parseIf() {
        StmtAttr st;

        if (!acceptLexeme("if")) {
            error();
            return st;
        }

        BoolAttr b = parseB();
        if (syntaxError) return st;

        if (!acceptLexeme("then")) {
            error();
            return st;
        }

        int n = nxq();

        StmtAttr s = parseStatement();
        if (syntaxError) return st;

        backpatch(b.truelist, n);

        st.nextlist = mergeList(b.falselist, s.nextlist);

        return st;
    }

    void parseScanf() {
        if (!acceptLexeme("scanf")) {
            error();
            return;
        }

        if (!acceptLexeme("(")) {
            error();
            return;
        }

        if (cur().type != "ID") {
            error();
            return;
        }

        while (true) {
            string name = cur().lexeme;

            if (!symIndex.count(name)) {
                error();
                return;
            }

            string p = lookup(name);
            gen("R", "-", "-", p);
            markAssigned(name);

            pos++;

            if (!acceptLexeme(",")) break;

            if (cur().type != "ID") {
                error();
                return;
            }
        }

        if (!acceptLexeme(")")) {
            error();
            return;
        }
    }

    void parsePrintf() {
        if (!acceptLexeme("printf")) {
            error();
            return;
        }

        if (!acceptLexeme("(")) {
            error();
            return;
        }

        if (cur().type != "ID") {
            error();
            return;
        }

        while (true) {
            string name = cur().lexeme;

            if (!symIndex.count(name)) {
                error();
                return;
            }

            // 输出变量也视为使用变量，需要已经有值
            if (!isAssigned(name)) {
                error();
                return;
            }

            string p = lookup(name);
            gen("W", "-", "-", p);

            pos++;

            if (!acceptLexeme(",")) break;

            if (cur().type != "ID") {
                error();
                return;
            }
        }

        if (!acceptLexeme(")")) {
            error();
            return;
        }
    }

    // =======================
    // 数值表达式
    // 优先级：
    // * / 与正负号 > + - > 关系运算 > ! > && > ||
    // =======================
    ExprAttr parseExpr() {
        ExprAttr left = parseOrItem();

        while (acceptLexeme("||")) {
            ExprAttr right = parseOrItem();
            string t = newtemp("int");
            gen("||", left.place, right.place, t);
            left = {t, "int"};
        }

        return left;
    }

    ExprAttr parseOrItem() {
        ExprAttr left = parseAndItem();

        while (acceptLexeme("&&")) {
            ExprAttr right = parseAndItem();
            string t = newtemp("int");
            gen("&&", left.place, right.place, t);
            left = {t, "int"};
        }

        return left;
    }

    ExprAttr parseAndItem() {
        if (acceptLexeme("!")) {
            ExprAttr e = parseNoItem();
            string t = newtemp("int");
            gen("!", e.place, "-", t);
            return {t, "int"};
        }

        return parseNoItem();
    }

    ExprAttr parseNoItem() {
        ExprAttr left = parseRelItem();

        while (isRelOp(cur().lexeme)) {
            string op = cur().lexeme;
            pos++;

            ExprAttr right = parseRelItem();

            string t = newtemp("int");
            gen(op, left.place, right.place, t);

            left = {t, "int"};
        }

        return left;
    }

    ExprAttr parseRelItem() {
        ExprAttr left = parseItem();

        while (cur().lexeme == "+" || cur().lexeme == "-") {
            string op = cur().lexeme;
            pos++;

            ExprAttr right = parseItem();

            string t = newtemp(left.type);
            gen(op, left.place, right.place, t);

            left = {t, left.type};
        }

        return left;
    }

    ExprAttr parseItem() {
        ExprAttr left = parseFactor();

        while (cur().lexeme == "*" || cur().lexeme == "/") {
            string op = cur().lexeme;
            pos++;

            ExprAttr right = parseFactor();

            // 按题面规则：ITEM.type = FACTOR.type
            string t = newtemp(right.type);
            gen(op, left.place, right.place, t);

            left = {t, right.type};
        }

        return left;
    }

    ExprAttr parseFactor() {
        if (cur().type == "ID") {
            string name = cur().lexeme;

            if (!symIndex.count(name)) {
                error();
                return {"", "int"};
            }

            if (!isAssigned(name)) {
                error();
                return {"", "int"};
            }

            string p = lookup(name);
            string t = lookupType(name);

            pos++;
            return {p, t};
        }

        if (cur().type == "UINT") {
            string val = cur().lexeme;
            string t = newtemp("int");

            gen("=", val, "-", t);

            pos++;
            return {t, "int"};
        }

        if (cur().type == "UFLOAT") {
            string val = formatFloat(cur().lexeme);
            string t = newtemp("double");

            gen("=", val, "-", t);

            pos++;
            return {t, "double"};
        }

        if (acceptLexeme("(")) {
            ExprAttr e = parseExpr();

            if (!acceptLexeme(")")) {
                error();
                return e;
            }

            return e;
        }

        if (cur().lexeme == "+" || cur().lexeme == "-") {
            string op = cur().lexeme;
            pos++;

            ExprAttr e = parseFactor();

            string t = newtemp(e.type);
            gen(op, "0", e.place, t);

            return {t, e.type};
        }

        error();
        return {"", "int"};
    }

    // =======================
    // 条件控制表达式 B
    // =======================
    BoolAttr parseB() {
        BoolAttr left = parseBOrTerm();

        while (acceptLexeme("||")) {
            int n = nxq();

            BoolAttr right = parseBOrTerm();

            backpatch(left.falselist, n);

            BoolAttr res;
            res.truelist = mergeList(left.truelist, right.truelist);
            res.falselist = right.falselist;

            left = res;
        }

        return left;
    }

    BoolAttr parseBOrTerm() {
        BoolAttr left = parseBAndTerm();

        while (acceptLexeme("&&")) {
            int n = nxq();

            BoolAttr right = parseBAndTerm();

            backpatch(left.truelist, n);

            BoolAttr res;
            res.falselist = mergeList(left.falselist, right.falselist);
            res.truelist = right.truelist;

            left = res;
        }

        return left;
    }

    BoolAttr parseBAndTerm() {
        BoolAttr b;

        if (acceptLexeme("(")) {
            b = parseB();

            if (!acceptLexeme(")")) {
                error();
                return b;
            }

            return b;
        }

        if (acceptLexeme("!")) {
            BoolAttr x = parseBAndTerm();

            b.truelist = x.falselist;
            b.falselist = x.truelist;

            return b;
        }

        ExprAttr left = parseBFactor();
        if (syntaxError) return b;

        if (isRelOp(cur().lexeme)) {
            string op = cur().lexeme;
            pos++;

            ExprAttr right = parseBFactor();
            if (syntaxError) return b;

            int q1 = nxq();
            gen("j" + op, left.place, right.place, "0");

            int q2 = nxq();
            gen("j", "-", "-", "0");

            b.truelist = mklist(q1);
            b.falselist = mklist(q2);

            return b;
        }

        int q1 = nxq();
        gen("jnz", left.place, "-", "0");

        int q2 = nxq();
        gen("j", "-", "-", "0");

        b.truelist = mklist(q1);
        b.falselist = mklist(q2);

        return b;
    }

    ExprAttr parseBFactor() {
        if (cur().type == "UINT") {
            string val = cur().lexeme;
            string t = newtemp("int");

            gen("=", val, "-", t);

            pos++;
            return {t, "int"};
        }

        if (cur().type == "UFLOAT") {
            string val = formatFloat(cur().lexeme);
            string t = newtemp("double");

            gen("=", val, "-", t);

            pos++;
            return {t, "double"};
        }

        if (cur().type == "ID") {
            string name = cur().lexeme;

            if (!symIndex.count(name)) {
                error();
                return {"", "int"};
            }

            if (!isAssigned(name)) {
                error();
                return {"", "int"};
            }

            string p = lookup(name);
            string t = lookupType(name);

            pos++;
            return {p, t};
        }

        error();
        return {"", "int"};
    }

    // =======================
    // 输出
    // =======================
    void printResult() {
        cout << symtab.size() << '\n';

        for (auto& s : symtab) {
            cout << s.name << ' '
                 << typeCode(s.type) << ' '
                 << "null" << ' '
                 << s.offset << '\n';
        }

        cout << tempCnt << '\n';

        cout << quads.size() << '\n';

        for (int i = 0; i < (int)quads.size(); i++) {
            cout << i << ": "
                 << "("
                 << quads[i].op << ","
                 << quads[i].arg1 << ","
                 << quads[i].arg2 << ","
                 << quads[i].result
                 << ")"
                 << '\n';
        }
    }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    freopen("../input.txt", "r", stdin);
    string src((istreambuf_iterator<char>(cin)), istreambuf_iterator<char>());

    Compiler compiler(src);
    compiler.compile();

    return 0;
}