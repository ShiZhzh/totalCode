#include<bits/stdc++.h>
using namespace std;
bool match(const char a, const char b) {
    return (a == '(' && b == ')') || (a == '[' && b == ']');
}
int main() {
    string s;
    cin >> s;
    const size_t n = s.size();
    vector<vector<int>> dp(n, vector<int>(n, 0));
    for (int l = 1; l <= n; ++l) {
        for (int i = 0; i + l - 1 < n; ++i) {
            const int j = i + l - 1;
            dp[i][j] = l; // 最坏情况添加 l 个括号
            if (match(s[i], s[j]))//要注意处理s长度为0
                dp[i][j] = min(dp[i][j], (i+1 <= j-1 ? dp[i+1][j-1] : 0));
            for (int k = i; k < j; ++k)
                dp[i][j] = min(dp[i][j], dp[i][k] + dp[k+1][j]);
        }
    }
    cout << dp[0][n-1] << endl;
    return 0;
}