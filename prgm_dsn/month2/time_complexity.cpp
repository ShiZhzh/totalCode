#include <bits/stdc++.h>
using namespace std;

struct Prg {
    string type;
    int k = 0;
    char n {};
};

vector<Prg> prg(100);
vector<vector<int>> factor(101, vector<int>(11, 0));
int cnt = 1;

void print() {
    cout << "Runtime = ";
    bool is_first = true;
    for (int i = 10; i >= 1; i--) {
        if (factor[1][i]) {
            if (is_first) {
                if (factor[1][i] == 1) cout << "n";
                else if (factor[1][i] == -1) cout << "-n";
                else cout << factor[1][i] << "*n";
                if (i > 1) cout << "^" << i;
                is_first = false;
            } else {
                if (factor[1][i] > 0) cout << "+";
                if (factor[1][i] == 1) cout << "n";
                else if (factor[1][i] == -1) cout << "-n";
                else cout << factor[1][i] << "*n";
                if (i > 1) cout << "^" << i;
            }
        }
    }
    if (factor[1][0]) {
        if (!is_first && factor[1][0] > 0) cout << "+";
        cout << factor[1][0] << endl;
    } else {
        if (is_first) cout << 0 << endl;
        else cout << endl;
    }
}

void init() {
    stack<int> stk;
    while (cnt) {
        string word1, word2;
        cin >> word1;
        if (word1 == "LOOP" || word1 == "OP") cin >> word2;
        if (word1 == "END") {
            cnt--;
            while (cnt && prg[cnt].type != "LOOP") {
                for (int i = 0; i <= 10; i++) {
                    factor[cnt][i] += factor[cnt + 1][i];
                    factor[cnt + 1][i] = 0;
                }
                factor[cnt][0] += prg[cnt].k;
                cnt--;
            }
            if (!cnt) break;
            if (prg[cnt].n == 'n') {
                for (int i = 10; i > 0; i--) {
                    factor[cnt][i] = factor[cnt + 1][i - 1];
                    factor[cnt + 1][i - 1] = 0;
                }
                factor[cnt][0] = 0;
            } else {
                for (int i = 0; i <= 10; i++) {
                    factor[cnt][i] += factor[cnt + 1][i] * prg[cnt].k;
                    factor[cnt + 1][i] = 0;
                }
            }
        } else {
            prg[cnt].type = word1;
            if (word2 == "n") {
                prg[cnt].n = 'n';
            } else {
                prg[cnt].k = stoi(word2);
                prg[cnt].n = ' ';
            }
            stk.push(cnt);
            cnt++;
        }
    }
}

int main() {
    string s;
    cin >> s;
    init();
    print();
    return 0;
}
