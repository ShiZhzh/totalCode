#include<bits/stdc++.h>
using namespace std;
int main() {
    string s;
    cin >> s;
    const size_t n = s.size();
    vector<vector<int>> dp(n, vector<int>(n, 0));
    for (int i = 0; i < n; ++i) dp[i][i] = 1;//初始长为1
    for (int len = 2; len <= n; ++len) {
        for (int i = 0; i + len - 1 < n; ++i) {
            if (const int j = i + len - 1; s[i] == s[j])
                dp[i][j] = dp[i+1][j-1] + 2;
            else
                dp[i][j] = max(dp[i+1][j], dp[i][j-1]);
        }
    }
    cout << dp[0][n-1] << endl;
    return 0;
}