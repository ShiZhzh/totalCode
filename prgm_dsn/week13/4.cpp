#include <bits/stdc++.h>
using namespace std;
// 检查行内是否有效，不能有相邻国王
bool rValid(const int s) {
    return !(s & (s << 1));
}
// 检查两行之间是否有效，不能互相攻击
bool lValid(const int s, const int t) {
    return !(s & t) && !(s & (t << 1)) && !(s & (t >> 1));
}
int popCount(const int x) {
    return __builtin_popcount(x);
}
int main() {
    int n, k;
    cin >> n >> k;
    // 特殊情况处理
    if (k == 0) {
        cout << 1 << endl; // 不放置任何国王只有 1 种方案
        return 0;
    }
    if (k > n * n) {
        cout << 0 << endl; // 超过棋盘大小
        return 0;
    }
    vector<int> state;
    for (int i = 0; i < (1 << n); ++i) {
        if (rValid(i)) {
            state.push_back(i);
        }
    }
    const size_t m = state.size(); // 所有合法状态的数量
    vector<vector<vector<long long>>> dp(n, vector<vector<long long>>(k + 1, vector<long long>(m, 0)));
    // 初始化第 0 行的 dp
    if (n == 1) {
        for (int i = 0; i < m; ++i) {
            if (popCount(state[i]) == k) {
                cout << 1 << endl;
                return 0;
            }
        }
        cout << 0 << endl;
        return 0;
    }
    for (int i = 0; i < m; ++i) {
        if (const int cnt = popCount(state[i]); cnt <= k) {
            dp[0][cnt][i] = 1;
        }
    }
    for (int row = 1; row < n; ++row) {
        for (int i = 0; i < m; ++i) {
            const int s = state[i];
            const int cnt = popCount(s);
            for (int j = 0; j < m; ++j) {
                if (!lValid(s, state[j])) continue;
                for (int p = cnt; p <= k; ++p) {
                    if (p - cnt >= 0) {
                        dp[row][p][i] += dp[row - 1][p - cnt][j];
                    }
                }
            }
        }
    }
    long long res = 0;
    for (int i = 0; i < m; ++i) {
        res += dp[n - 1][k][i];
    }
    cout << res << endl;
    return 0;
}