#include<bits/stdc++.h>
#define ll long long
using namespace std;
int main() {
    int n, k;
    cin >> n >> k;
    vector<ll> a(n);
    for (ll &x : a) cin >> x;
    vector<vector<ll>> dp(n, vector<ll>(1 << n, 0));
    // 初始化：每个元素单独作为起点
    for (int i = 0; i < n; ++i) dp[i][1 << i] = 1;
    // 枚举所有状态s
    for (int s = 1; s < (1 << n); ++s) {
        for (int i = 0; i < n; ++i) {
            if (!(s & (1 << i))) continue; // i不在当前状态s中，跳过
            for (int j = 0; j < n; ++j) {
                if (s & (1 << j)) continue; // j已在状态s中，跳过
                // 如果a[i]和a[j]的差值大于k，可以转移
                if (abs(a[i] - a[j]) > k) {
                    dp[j][s | (1 << j)] += dp[i][s]; // 累加方案数
                }
            }
        }
    }
    ll ans = 0;
    // 统计所有以任意元素结尾，且包含所有元素的排列方案数
    for (int i = 0; i < n; ++i)
        ans += dp[i][(1 << n) - 1];
    cout << ans << endl;
    return 0;
}
