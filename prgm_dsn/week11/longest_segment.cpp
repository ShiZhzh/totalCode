#include<bits/stdc++.h>
using namespace std;
int main() {
    int n, m;
    cin >> n >> m;
    vector<int> a(n), b(m);
    for (int i = 0; i < n; i++) cin >> a[i];
    for (int j = 0; j < m; j++) cin >> b[j];

    vector<vector<int>> dp(n + 1, vector<int>(m + 1, 0)); // 初始化 dp 表
    for (int i = 1; i <= n; i++) { // 遍历序列 a 的每个字符
        for (int j = 1; j <= m; j++) { // 遍历序列 b 的每个字符
            if (a[i - 1] == b[j - 1]) // 如果当前字符相等
                dp[i][j] = dp[i - 1][j - 1] + 1; // 从左上方状态转移，加 1
            else // 如果当前字符不相等
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1]); // 从上方或左方状态转移，取较大值
        }
    }
    cout << dp[n][m] << endl;
    return 0;
}
