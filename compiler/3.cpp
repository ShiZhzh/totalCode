#include <bits/stdc++.h>
using namespace std;

const int INF = 1e9;

struct Symbol {
    string name;
    int type;          // 0 int, 1 double
    string value;
    int offset;
};

struct Quad {
    int id;
    string op, a1, a2, res;
};

struct Info {
    int use = INF;
    bool live = false;
};

struct Block {
    int l, r;
};

class CodeGenerator {
private:
    vector<Symbol> symbols;
    vector<Quad> quads;
    int tempCount = 0;

    vector<string> regs = {"R0", "R1", "R2"};

    map<string, int> tbOffset;
    map<string, int> tempOffset;
    int nextTempOffset = 0;

    map<string, set<string>> Aval;
    map<string, set<string>> Rval;

    set<string> allVars;
    set<int> labelTargets;

    vector<Block> blocks;
    vector<unordered_map<string, Info>> afterInfo;

    vector<string> output;

public:
    void run() {
        freopen("../input.txt", "r", stdin);
        string allInput((istreambuf_iterator<char>(cin)), istreambuf_iterator<char>());

        string trimmed = trim(allInput);
        if (trimmed == "Syntax Error") {
            cout << "halt\n";
            return;
        }

        parseInput(allInput);
        prepareVariables();
        buildBasicBlocks();
        analyzeUseLive();
        generate();
        printOutput();
    }

private:
    static string trim(const string& s) {
        int l = 0, r = (int)s.size() - 1;
        while (l <= r && isspace((unsigned char)s[l])) l++;
        while (r >= l && isspace((unsigned char)s[r])) r--;
        if (l > r) return "";
        return s.substr(l, r - l + 1);
    }

    static vector<string> split(const string& s, char sep) {
        vector<string> res;
        string cur;
        for (char c : s) {
            if (c == sep) {
                res.push_back(trim(cur));
                cur.clear();
            } else {
                cur.push_back(c);
            }
        }
        res.push_back(trim(cur));
        return res;
    }

    bool isNumber(const string& s) {
        if (s.empty()) return false;
        if (s == "-") return false;

        int i = 0;
        if (s[0] == '-') i = 1;

        bool hasDigit = false;
        bool hasDot = false;

        for (; i < (int)s.size(); i++) {
            if (isdigit((unsigned char)s[i])) {
                hasDigit = true;
            } else if (s[i] == '.') {
                if (hasDot) return false;
                hasDot = true;
            } else {
                return false;
            }
        }

        return hasDigit;
    }

    bool isTB(const string& s) {
        if (s.size() < 3) return false;
        if (s[0] != 'T' || s[1] != 'B') return false;
        for (int i = 2; i < (int)s.size(); i++) {
            if (!isdigit((unsigned char)s[i])) return false;
        }
        return true;
    }

    bool isTemp(const string& s) {
        if (s.size() < 4) return false;
        if (s[0] != 'T') return false;
        if (!isdigit((unsigned char)s[1])) return false;
        return s.find("_i") != string::npos || s.find("_d") != string::npos;
    }

    bool isVar(const string& s) {
        return isTB(s) || isTemp(s);
    }

    int tempWidth(const string& t) {
        if (t.find("_d") != string::npos) return 8;
        return 4;
    }

    bool isJumpOp(const string& op) {
        if (op == "j" || op == "jnz") return true;
        if (op.size() >= 2 && op[0] == 'j') return true;
        return false;
    }

    bool isCondJump(const string& op) {
        return op == "jnz" || (op.size() >= 2 && op[0] == 'j' && op != "j");
    }

    bool isTransferOrEnd(const string& op) {
        return isJumpOp(op) || op == "R" || op == "W" || op == "End";
    }

    bool isValueOp(const string& op) {
        static set<string> ops = {
            "=", "+", "-", "*", "/", "==", "!=", "<", "<=", ">", ">=",
            "&&", "||", "!"
        };
        return ops.count(op);
    }

    bool isBinaryValueOp(const string& op) {
        static set<string> ops = {
            "+", "-", "*", "/", "==", "!=", "<", "<=", ">", ">=",
            "&&", "||"
        };
        return ops.count(op);
    }

    string jumpMnemonic(const string& op) {
        if (op == "j==") return "je";
        if (op == "j!=") return "jne";
        if (op == "j<") return "jl";
        if (op == "j<=") return "jle";
        if (op == "j>") return "jg";
        if (op == "j>=") return "jge";
        return "jmp";
    }

    string setMnemonic(const string& op) {
        if (op == "==") return "sete";
        if (op == "!=") return "setne";
        if (op == "<") return "setl";
        if (op == "<=") return "setle";
        if (op == ">") return "setg";
        if (op == ">=") return "setge";
        return "";
    }

    string calcMnemonic(const string& op) {
        if (op == "+") return "add";
        if (op == "-") return "sub";
        if (op == "*") return "mul";
        if (op == "/") return "div";
        if (op == "&&") return "and";
        if (op == "||") return "or";
        return op;
    }

    void parseInput(const string& input) {
        stringstream ss(input);

        int symN;
        ss >> symN;

        symbols.resize(symN);

        for (int i = 0; i < symN; i++) {
            ss >> symbols[i].name >> symbols[i].type >> symbols[i].value >> symbols[i].offset;
        }

        ss >> tempCount;

        int quadN;
        ss >> quadN;

        string line;
        getline(ss, line);

        for (int i = 0; i < quadN; i++) {
            getline(ss, line);
            line = trim(line);

            if (line.empty()) {
                i--;
                continue;
            }

            int colonPos = line.find(':');
            int id = stoi(trim(line.substr(0, colonPos)));

            int lp = line.find('(');
            int rp = line.rfind(')');

            string body = line.substr(lp + 1, rp - lp - 1);
            vector<string> parts = split(body, ',');

            Quad q;
            q.id = id;
            q.op = parts[0];
            q.a1 = parts[1];
            q.a2 = parts[2];
            q.res = parts[3];

            quads.push_back(q);
        }
    }

    void prepareVariables() {
        int maxEnd = 0;

        for (int i = 0; i < (int)symbols.size(); i++) {
            string tb = "TB" + to_string(i);
            tbOffset[tb] = symbols[i].offset;

            int width = symbols[i].type == 0 ? 4 : 8;
            maxEnd = max(maxEnd, symbols[i].offset + width);

            allVars.insert(tb);
            Aval[tb].insert("M");
        }

        nextTempOffset = maxEnd;

        for (auto& q : quads) {
            if (isVar(q.a1)) allVars.insert(q.a1);
            if (isVar(q.a2)) allVars.insert(q.a2);
            if (isVar(q.res)) allVars.insert(q.res);
        }

        for (auto& r : regs) {
            Rval[r] = {};
        }

        for (auto& v : allVars) {
            if (!Aval.count(v)) Aval[v] = {};
        }
    }

    int getTempOffset(const string& t) {
        if (!tempOffset.count(t)) {
            tempOffset[t] = nextTempOffset;
            nextTempOffset += tempWidth(t);
        }
        return tempOffset[t];
    }

    string memOf(const string& v) {
        if (isTB(v)) {
            return "[ebp-" + to_string(tbOffset[v]) + "]";
        }

        if (isTemp(v)) {
            return "[ebp-" + to_string(getTempOffset(v)) + "]";
        }

        return v;
    }

    string operandOf(const string& x) {
        if (x == "-") return "-";
        if (isNumber(x)) return x;
        if (isVar(x)) {
            string r = regHolding(x);
            if (!r.empty()) return r;
            return memOf(x);
        }
        return x;
    }

    string regHolding(const string& v) {
        if (!isVar(v)) return "";

        for (auto& r : regs) {
            if (Aval[v].count(r)) return r;
        }

        return "";
    }

    bool hasMemory(const string& v) {
        if (!isVar(v)) return false;
        return Aval[v].count("M");
    }

    void buildBasicBlocks() {
        int n = quads.size();
        set<int> leaders;

        if (n > 0) leaders.insert(0);

        for (int i = 0; i < n; i++) {
            string op = quads[i].op;

            if (op == "j") {
                int target = stoi(quads[i].res);
                leaders.insert(target);
                labelTargets.insert(target);

                // 注意：无条件跳转后面的 i+1 不加入入口
                // 否则样例2中的 54: (j,-,-,32) 会被错误输出
            }
            else if (isCondJump(op)) {
                int target = stoi(quads[i].res);
                leaders.insert(target);
                labelTargets.insert(target);

                if (i + 1 < n) leaders.insert(i + 1);
            }
            else if (op == "R" || op == "W") {
                leaders.insert(i);

                // 这里保留 i+1 作为入口，便于 R/W 独立成块
                if (i + 1 < n) leaders.insert(i + 1);
            }
            else if (op == "End") {
                leaders.insert(i);
            }
        }

        vector<int> ls(leaders.begin(), leaders.end());

        for (int i = 0; i < (int)ls.size(); i++) {
            int l = ls[i];
            int r = (i + 1 < (int)ls.size()) ? ls[i + 1] - 1 : n - 1;

            for (int j = l; j <= r; j++) {
                if (isTransferOrEnd(quads[j].op)) {
                    r = j;
                    break;
                }
            }

            blocks.push_back({l, r});
        }
    }

    void analyzeUseLive() {
        int n = quads.size();
        afterInfo.assign(n, {});

        for (auto& b : blocks) {
            unordered_map<string, Info> state;

            for (auto& v : allVars) {
                Info info;
                info.use = INF;
                info.live = !isTemp(v);
                state[v] = info;
            }

            for (int i = b.r; i >= b.l; i--) {
                Quad& q = quads[i];

                afterInfo[i] = state;

                if (isValueOp(q.op) && isVar(q.res)) {
                    state[q.res] = {INF, false};
                }

                vector<string> uses;

                if (q.op == "=") {
                    uses.push_back(q.a1);
                } else if (isBinaryValueOp(q.op)) {
                    uses.push_back(q.a1);
                    uses.push_back(q.a2);
                } else if (q.op == "!") {
                    uses.push_back(q.a1);
                } else if (q.op == "jnz") {
                    uses.push_back(q.a1);
                } else if (q.op.size() >= 2 && q.op[0] == 'j' && q.op != "j") {
                    uses.push_back(q.a1);
                    uses.push_back(q.a2);
                } else if (q.op == "W") {
                    uses.push_back(q.res);
                }

                for (auto& u : uses) {
                    if (isVar(u)) {
                        state[u] = {i, true};
                    }
                }
            }
        }
    }

    Info infoAfter(int quadIndex, const string& v) {
        if (!isVar(v)) return {INF, false};

        auto it = afterInfo[quadIndex].find(v);
        if (it == afterInfo[quadIndex].end()) {
            return {INF, false};
        }

        return it->second;
    }

    void emit(const string& s) {
        output.push_back(s);
    }

    void removeRegFromVar(const string& v, const string& r) {
        if (isVar(v)) Aval[v].erase(r);
    }

    void spillRegister(const string& r, const string& z = "") {
        vector<string> vars(Rval[r].begin(), Rval[r].end());

        for (auto& v : vars) {
            if (!isVar(v)) continue;

            if (!hasMemory(v) && v != z) {
                emit("mov " + memOf(v) + ", " + r);
                Aval[v].insert("M");
            }

            Aval[v].erase(r);
        }

        Rval[r].clear();
    }

    string getReg(const Quad& q) {
        string x = q.a1;
        string z = q.res;

        if (isVar(x)) {
            Info xi = infoAfter(q.id, x);

            for (auto& r : regs) {
                if (Aval[x].count(r) && Rval[r].size() == 1 && Rval[r].count(x)) {
                    if (x == z || !xi.live) {
                        return r;
                    }
                }
            }
        }

        for (auto& r : regs) {
            if (Rval[r].empty()) {
                return r;
            }
        }

        string best = regs[0];
        bool foundAllMemory = false;

        for (auto& r : regs) {
            bool allMemory = true;

            for (auto& v : Rval[r]) {
                if (isVar(v) && !hasMemory(v)) {
                    allMemory = false;
                    break;
                }
            }

            if (allMemory) {
                best = r;
                foundAllMemory = true;
                break;
            }
        }

        if (!foundAllMemory) {
            int bestScore = -1;

            for (auto& r : regs) {
                int score = INF;

                for (auto& v : Rval[r]) {
                    if (!isVar(v)) continue;
                    Info vi = infoAfter(q.id, v);
                    score = min(score, vi.use);
                }

                if (score > bestScore) {
                    bestScore = score;
                    best = r;
                }
            }
        }

        spillRegister(best, z);
        return best;
    }

    void setRegisterToVar(const string& r, const string& z) {
        for (auto& v : allVars) {
            Aval[v].erase(r);
        }

        Rval[r].clear();

        if (isVar(z)) {
            Rval[r].insert(z);
            Aval[z].clear();
            Aval[z].insert(r);
        }
    }

    void releaseIfDead(const string& v, int qid, const string& dest) {
        if (!isVar(v)) return;
        if (v == dest) return;

        Info info = infoAfter(qid, v);

        if (!info.live) {
            vector<string> rs;

            for (auto& r : regs) {
                if (Aval[v].count(r)) rs.push_back(r);
            }

            for (auto& r : rs) {
                Aval[v].erase(r);
                Rval[r].erase(v);
            }
        }
    }

    void ensureInMemory(const string& v) {
        if (!isVar(v)) return;
        if (hasMemory(v)) return;

        string r = regHolding(v);
        if (!r.empty()) {
            emit("mov " + memOf(v) + ", " + r);
            Aval[v].insert("M");
        }
    }

    void flushLiveVariablesAtBlockEnd() {
        vector<string> vars;

        for (auto& v : allVars) {
            if (!isTemp(v)) vars.push_back(v);
        }

        sort(vars.begin(), vars.end());

        for (auto& v : vars) {
            if (!hasMemory(v)) {
                string r = regHolding(v);
                if (!r.empty()) {
                    emit("mov " + memOf(v) + ", " + r);
                    Aval[v].insert("M");
                }
            }
        }
    }

    void resetDescriptorsAfterBlock() {
        for (auto& r : regs) {
            Rval[r].clear();
        }

        for (auto& v : allVars) {
            Aval[v].clear();

            if (!isTemp(v)) {
                Aval[v].insert("M");
            } else if (tempOffset.count(v)) {
                Aval[v].insert("M");
            }
        }
    }

    void generateValueQuad(const Quad& q) {
        string R = getReg(q);

        if (q.op == "=") {
            string x = operandOf(q.a1);

            if (x != R) {
                emit("mov " + R + ", " + x);
            }

            setRegisterToVar(R, q.res);
            releaseIfDead(q.a1, q.id, q.res);
            return;
        }

        if (q.op == "!") {
            string x = operandOf(q.a1);

            if (x != R) {
                emit("mov " + R + ", " + x);
            }

            emit("not " + R);

            setRegisterToVar(R, q.res);
            releaseIfDead(q.a1, q.id, q.res);
            return;
        }

        if (q.op == "==" || q.op == "!=" || q.op == "<" ||
            q.op == "<=" || q.op == ">" || q.op == ">=") {

            string x = operandOf(q.a1);

            if (x != R) {
                emit("mov " + R + ", " + x);
            }

            string y = operandOf(q.a2);

            emit("cmp " + R + ", " + y);
            emit(setMnemonic(q.op) + " " + R);

            setRegisterToVar(R, q.res);

            releaseIfDead(q.a1, q.id, q.res);
            releaseIfDead(q.a2, q.id, q.res);
            return;
        }

        string x = operandOf(q.a1);

        if (x != R) {
            emit("mov " + R + ", " + x);
        }

        string y = operandOf(q.a2);

        emit(calcMnemonic(q.op) + " " + R + ", " + y);

        setRegisterToVar(R, q.res);

        releaseIfDead(q.a1, q.id, q.res);
        releaseIfDead(q.a2, q.id, q.res);
    }

    void generateJumpQuad(const Quad& q) {
        if (q.op == "j") {
            emit("jmp ?" + q.res);
            return;
        }

        if (q.op == "jnz") {
            string x = operandOf(q.a1);

            if (x.empty() || x[0] == '[' || isNumber(x)) {
                string R = getReg(q);
                emit("mov " + R + ", " + x);
                x = R;
            }

            emit("cmp " + x + ", 0");
            emit("jne ?" + q.res);
            return;
        }

        if (q.op.size() >= 2 && q.op[0] == 'j') {
            string x = operandOf(q.a1);

            if (x.empty() || x[0] == '[' || isNumber(x)) {
                string R = getReg(q);
                emit("mov " + R + ", " + x);
                x = R;
            }

            string y = operandOf(q.a2);

            emit("cmp " + x + ", " + y);
            emit(jumpMnemonic(q.op) + " ?" + q.res);
            return;
        }
    }

    void generate() {
        for (auto& block : blocks) {
            if (labelTargets.count(block.l)) {
                emit("?" + to_string(block.l) + ":");
            }

            for (int i = block.l; i <= block.r; i++) {
                Quad& q = quads[i];

                if (isValueOp(q.op)) {
                    generateValueQuad(q);
                    continue;
                }

                if (q.op == "R") {
                    ensureInMemory(q.res);
                    emit("jmp ?read(" + memOf(q.res) + ")");

                    for (auto& r : regs) {
                        Rval[r].erase(q.res);
                    }

                    Aval[q.res].clear();
                    Aval[q.res].insert("M");
                    continue;
                }

                if (q.op == "W") {
                    ensureInMemory(q.res);
                    emit("jmp ?write(" + memOf(q.res) + ")");
                    continue;
                }

                if (isJumpOp(q.op)) {
                    // 跳转前，先把当前基本块出口活跃变量写回
                    flushLiveVariablesAtBlockEnd();
                    generateJumpQuad(q);
                    continue;
                }

                if (q.op == "End") {
                    flushLiveVariablesAtBlockEnd();
                    emit("halt");
                    continue;
                }
            }

            // 关键补丁：
            // 如果基本块最后一条不是跳转、不是End、不是R/W，
            // 那么说明它是普通计算块，也必须在块末写回活跃变量。
            string lastOp = quads[block.r].op;

            if (isValueOp(lastOp)) {
                flushLiveVariablesAtBlockEnd();
            }

            resetDescriptorsAfterBlock();
        }
    }

    void printOutput() {
        for (auto& s : output) {
            cout << s << '\n';
        }
    }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    CodeGenerator generator;
    generator.run();

    return 0;
}