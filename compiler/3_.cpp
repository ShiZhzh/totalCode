#include <iostream>
#include <vector>
#include <string>
#include <map>
#include <set>
#include <regex>
#include <sstream>
#include <algorithm>
#include <cstdio>

using namespace std;

void trim_cr(string& str) {
    if (!str.empty() && str.back() == '\r') {
        str.pop_back();
    }
}

bool is_number(const string& s) {
    if (s == "-" || s.empty()) return false;
    try {
        stod(s);
        return true;
    } catch (...) {
        return false;
    }
}

bool is_digits(const string &str) {
    return all_of(str.begin(), str.end(), ::isdigit);
}

struct Variable {
    string name;
    int offset;
    bool is_temp;
    string use;
    string live;
    set<string> aval;

    Variable() {
        use = "-";
        live = "N";
    }
    Variable(string n, int o, bool t) : name(n), offset(o), is_temp(t) {
        use = "-";
        live = is_temp ? "N" : "Y";
        aval.insert("M");
    }

    string get_mem_op() const {
        return "[ebp-" + to_string(offset) + "]";
    }
};

struct Register {
    string name;
    set<string> rval;
    Register() {}
    Register(string n) : name(n) {}
};

struct Quad {
    int idx;
    string op;
    string arg1;
    string arg2;
    string res;

    map<string, string> use;
    map<string, string> live;

    Quad(int i, string o, string a1, string a2, string r)
        : idx(i), op(o), arg1(a1), arg2(a2), res(r) {}

    bool is_jump() const {
        return op.rfind("j", 0) == 0;
    }
};

class CodeGenerator {
private:
    vector<string> sym_names;
    map<string, Variable> sym_table;
    vector<Quad> quads;
    int temp_offset_start = 0;
    map<string, Register> registers;
    map<int, bool> label_flag;
    vector<vector<Quad>> blocks;

public:
    CodeGenerator() {
        registers["R0"] = Register("R0");
        registers["R1"] = Register("R1");
        registers["R2"] = Register("R2");
    }

    void parse_input() {
        string line;
        if (!getline(cin, line)) return;
        trim_cr(line);

        int var_count = stoi(line);
        int max_offset = 0;

        for (int i = 0; i < var_count; ++i) {
            getline(cin, line);
            trim_cr(line);
            stringstream ss(line);
            string name, type, val, offset_str;
            ss >> name >> type >> val >> offset_str;
            int offset = stoi(offset_str);
            sym_table[name] = Variable(name, offset, false);
            sym_names.push_back(name);
            if (offset > max_offset) {
                max_offset = offset;
            }
        }

        temp_offset_start = max_offset + 4;
        getline(cin, line);

        getline(cin, line);
        trim_cr(line);
        int quad_count = stoi(line);

        regex pattern(R"((\d+):\s*\(([^,]+),([^,]+),([^,]+),([^)]+)\))");
        smatch m;
        for (int i = 0; i < quad_count; ++i) {
            getline(cin, line);
            trim_cr(line);
            if (regex_search(line, m, pattern)) {
                string op = m[2], arg1 = m[3], arg2 = m[4], res = m[5];
                trim_cr(res);
                quads.emplace_back(stoi(m[1]), op, arg1, arg2, res);
            }
        }
    }

    Variable* get_var(const string& arg_name) {
        string name = arg_name;
        if (name == "-" || name.empty() || is_number(name)) {
            return nullptr;
        }

        if (name.length() >= 3 && name[0] == 'T' && name[1] == 'B') {
            string idx_str = name.substr(2);
            if (is_digits(idx_str)) {
                int idx = stoi(idx_str);
                if (idx >= 0 && idx < sym_names.size()) {
                    name = sym_names[idx];
                }
            }
        }

        if (sym_table.find(name) == sym_table.end()) {
            sym_table[name] = Variable(name, temp_offset_start, true);
            temp_offset_start += 4;
        }
        return &sym_table[name];
    }

    // 【核心修复一】完全还原伪代码，防死代码块入侵
    void divide_blocks() {
        vector<bool> is_leader(quads.size(), false);
        is_leader[0] = true;

        for (int i = 0; i < quads.size(); ++i) {
            const auto& q = quads[i];
            if (q.is_jump() && q.op != "j") { // (jθ,-,-,qj)
                if (q.res != "-") {
                    int target = stoi(q.res);
                    is_leader[target] = true;
                    label_flag[target] = true;
                }
                if (i + 1 < quads.size()) is_leader[i + 1] = true;
            } else if (q.op == "j") { // (j,-,-,qj)
                if (q.res != "-") {
                    int target = stoi(q.res);
                    is_leader[target] = true;
                    label_flag[target] = true;
                }
                // 注意：对于无条件 j，i+1 不强制设为 leader
            } else if (q.op == "R" || q.op == "W") { // R/W 语句也是 leader
                is_leader[i] = true;
            }
        }

        int i = 0;
        int n = quads.size();
        while (i < n) {
            if (is_leader[i]) {
                if (i == n - 1) {
                    blocks.push_back({quads[i]});
                    break;
                }
                bool block_formed = false;
                for (int j = i + 1; j < n; ++j) {
                    if (is_leader[j]) {
                        blocks.emplace_back(quads.begin() + i, quads.begin() + j);
                        i = j;
                        block_formed = true;
                        break;
                    } else if (quads[j].is_jump() || quads[j].op == "End") {
                        blocks.emplace_back(quads.begin() + i, quads.begin() + j + 1);
                        i = j + 1;
                        block_formed = true;
                        break;
                    }
                }
                if (!block_formed) {
                    blocks.emplace_back(quads.begin() + i, quads.end());
                    break;
                }
            } else {
                i++; // 跳过不可达的死代码，如本例中的 54: j 32
            }
        }
    }

    void compute_use_live(vector<Quad>& block) {
        for (auto& pair : sym_table) {
            pair.second.use = "-";
            pair.second.live = pair.second.is_temp ? "N" : "Y";
        }

        for (auto it = block.rbegin(); it != block.rend(); ++it) {
            Quad& q = *it;
            Variable* z = get_var(q.res);
            if (z) {
                q.use[z->name] = z->use;
                q.live[z->name] = z->live;
                z->use = "-";
                z->live = "N";
            }
            string args[] = {q.arg1, q.arg2};
            for (const string& arg : args) {
                Variable* v = get_var(arg);
                if (v) {
                    q.use[v->name] = v->use;
                    q.live[v->name] = v->live;
                    v->use = to_string(q.idx);
                    v->live = "Y";
                }
            }
        }
    }

    string get_reg(Quad& q, Variable* z_var) {
        Variable* x_var = get_var(q.arg1);
        Variable* y_var = get_var(q.arg2);

        if (x_var) {
            for (const string& r_name : x_var->aval) {
                if (r_name[0] == 'R') {
                    Register& reg = registers[r_name];
                    if (reg.rval.size() == 1 && reg.rval.count(x_var->name)) {
                        // 由于现在的 sym_table 实时更新，这里的 live 必然是当前最新的
                        if (x_var->name == z_var->name || x_var->live == "N") {
                            return reg.name;
                        }
                    }
                }
            }
        }

        string reg_names[] = {"R0", "R1", "R2"};
        for (const string& r_name : reg_names) {
            if (registers[r_name].rval.empty()) {
                return r_name;
            }
        }

        vector<Register*> ra;
        for (auto& pair : registers) {
            bool has_mem = false;
            for (const string& v_name : pair.second.rval) {
                if (sym_table[v_name].aval.count("M")) {
                    has_mem = true;
                    break;
                }
            }
            if (has_mem) ra.push_back(&pair.second);
        }
        if (ra.empty()) {
            for (auto& pair : registers) ra.push_back(&pair.second);
        }

        Register* ri = nullptr;
        for (Register* reg : ra) {
            bool all_mem = true;
            for (const string& v_name : reg->rval) {
                if (sym_table[v_name].aval.count("M") == 0) {
                    all_mem = false;
                    break;
                }
            }
            if (all_mem) {
                ri = reg;
                break;
            }
        }

        if (!ri) {
            int max_use = -2;
            for (Register* reg : ra) {
                int current_max = -1;
                for (const string& v_name : reg->rval) {
                    string u = sym_table[v_name].use;
                    if (u == "-" || u == "") {
                        current_max = 999999;
                        continue;
                    }
                    current_max = max(current_max, stoi(u));
                }
                if (current_max > max_use) {
                    max_use = current_max;
                    ri = reg;
                }
            }
        }

        string r_name = ri->name;
        vector<string> rvals(ri->rval.begin(), ri->rval.end());

        for (const string& a_name : rvals) {
            Variable& a_var = sym_table[a_name];
            if (a_var.aval.count("M") == 0 && a_name != z_var->name) {
                cout << "mov " << a_var.get_mem_op() << ", " << r_name << endl;
                a_var.aval.insert("M");
            }

            if (a_name == (x_var ? x_var->name : "") || (y_var && a_name == y_var->name && ri->rval.count(x_var ? x_var->name : ""))) {
                a_var.aval.insert(r_name);
            } else {
                a_var.aval.clear();
                if (a_var.aval.count("M")) a_var.aval.insert("M");
            }
            ri->rval.erase(a_name);
        }

        return r_name;
    }

    void release_reg(const string& var_name) {
        Variable* var = get_var(var_name);
        if (!var) return;

        if (var->is_temp) {
            vector<string> to_remove;
            for (const string& r_name : var->aval) {
                if (r_name[0] == 'R') to_remove.push_back(r_name);
            }
            for (const string& r_name : to_remove) {
                registers[r_name].rval.erase(var->name);
                var->aval.erase(r_name);
            }
        }
    }

    string get_operand_loc(const string& arg) {
        Variable* var = get_var(arg);
        if (!var) return arg;
        for (const string& loc : var->aval) {
            if (loc[0] == 'R') return loc;
        }
        return var->get_mem_op();
    }

    void gen_code() {
        divide_blocks();

        map<string, string> op_map = {
            {"+", "add"}, {"-", "sub"}, {"*", "mul"}, {"/", "div"},
            {"==", "sete"}, {"!=", "setne"}, {"<", "setl"}, {"<=", "setle"},
            {">", "setg"}, {">=", "setge"}, {"&&", "and"}, {"||", "or"}
        };

        for (auto& block : blocks) {
            compute_use_live(block);

            int first_idx = block[0].idx;
            if (label_flag.count(first_idx) && label_flag[first_idx]) {
                cout << "?" << first_idx << ":" << endl;
            }

            for (size_t i = 0; i < block.size(); ++i) {
                Quad& q = block[i];

                // 【核心修复二】在为当前指令分配寄存器前，先同步符号表中相关变量使用后的最新生死状态
                // 确保 get_reg 能够正确判断变量是否死亡，从而原位复用寄存器，消除冗余 mov
                for (const auto& pair : q.use) {
                    sym_table[pair.first].use = pair.second;
                }
                for (const auto& pair : q.live) {
                    sym_table[pair.first].live = pair.second;
                }

                if (op_map.count(q.op) || q.op == "=" || q.op == "!") {
                    Variable* z_var = get_var(q.res);
                    string rz = get_reg(q, z_var);

                    string x_loc = get_operand_loc(q.arg1);
                    string y_loc = (q.arg2 != "-") ? get_operand_loc(q.arg2) : "";

                    if (x_loc != rz) {
                        cout << "mov " << rz << ", " << x_loc << endl;
                    }

                    if (q.op == "!") {
                        cout << "not " << rz << endl;
                    } else if (q.op == "+" || q.op == "-" || q.op == "*" || q.op == "/" || q.op == "&&" || q.op == "||") {
                        cout << op_map[q.op] << " " << rz << ", " << y_loc << endl;
                    } else if (q.op == "==" || q.op == "!=" || q.op == "<" || q.op == "<=" || q.op == ">" || q.op == ">=") {
                        cout << "cmp " << rz << ", " << y_loc << endl;
                        cout << op_map[q.op] << " " << rz << endl;
                    }

                    if (y_loc == rz && y_loc[0] == 'R') {
                        Variable* y_var = get_var(q.arg2);
                        if (y_var) y_var->aval.erase(rz);
                    }

                    vector<string> rz_vars(registers[rz].rval.begin(), registers[rz].rval.end());
                    for (const string& v : rz_vars) {
                        sym_table[v].aval.erase(rz);
                    }
                    registers[rz].rval.clear();
                    registers[rz].rval.insert(z_var->name);

                    z_var->aval.clear();
                    z_var->aval.insert(rz);

                    release_reg(q.arg1);
                    release_reg(q.arg2);

                } else if (q.op == "R") {
                    Variable* v = get_var(q.res);
                    cout << "jmp ?read(" << v->get_mem_op() << ")" << endl;
                } else if (q.op == "W") {
                    Variable* v = get_var(q.res);
                    cout << "jmp ?write(" << v->get_mem_op() << ")" << endl;
                }
            }

            for (auto& pair : sym_table) {
                Variable& var = pair.second;
                if (!var.is_temp && var.aval.count("M") == 0) {
                    string ra = "";
                    for (const string& loc : var.aval) {
                        if (loc[0] == 'R') { ra = loc; break; }
                    }
                    if (!ra.empty()) {
                        cout << "mov " << var.get_mem_op() << ", " << ra << endl;
                        var.aval.insert("M");
                    }
                }
            }

            Quad& last_q = block.back();
            if (last_q.op == "j") {
                cout << "jmp ?" << last_q.res << endl;
            } else if (last_q.is_jump() && last_q.op != "j") {
                string x_loc = get_operand_loc(last_q.arg1);

                if (last_q.op == "jnz") {
                    if (x_loc[0] == '[') {
                        Variable* var1 = get_var(last_q.arg1);
                        string tmp_r = get_reg(last_q, var1);
                        cout << "mov " << tmp_r << ", " << x_loc << endl;
                        x_loc = tmp_r;
                    }
                    cout << "cmp " << x_loc << ", 0" << endl;
                    cout << "jne ?" << last_q.res << endl;
                } else {
                    string y_loc = get_operand_loc(last_q.arg2);
                    if (x_loc[0] == '[') {
                        Variable* var1 = get_var(last_q.arg1);
                        string tmp_r = get_reg(last_q, var1);
                        cout << "mov " << tmp_r << ", " << x_loc << endl;
                        x_loc = tmp_r;
                    }
                    cout << "cmp " << x_loc << ", " << y_loc << endl;

                    map<string, string> jmp_map = {
                        {"j==", "je"}, {"j!=", "jne"}, {"j<", "jl"},
                        {"j<=", "jle"}, {"j>", "jg"}, {"j>=", "jge"}
                    };
                    cout << jmp_map[last_q.op] << " ?" << last_q.res << endl;
                }
            } else if (last_q.op == "End") {
                cout << "halt" << endl;
            }

            for (auto& pair : registers) {
                pair.second.rval.clear();
            }
            for (auto& pair : sym_table) {
                bool has_m = pair.second.aval.count("M");
                pair.second.aval.clear();
                if (has_m) pair.second.aval.insert("M");
            }
        }
    }
};

int main() {
    freopen("../input.txt", "r", stdin);
    CodeGenerator cg;
    cg.parse_input();
    cg.gen_code();
    return 0;
}