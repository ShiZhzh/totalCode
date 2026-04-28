#include<bits/stdc++.h>
using namespace std;
#define P 998244353
#define ll long long int
int main() {
    int n, m, k;
    cin >> n >> m >> k;
    vector<bool> unsafe(n + 1, false);
    for (int i = 0; i < m; ++i) {
        int d;
        cin >> d;
        unsafe[d] = true;
    }
    vector<ll> dp(n + 1, 0), sum(n + 2, 0);
    dp[0] = 1;
    sum[1] = 1;
    for (int i = 1; i <= n; i++) {
        if (unsafe[i]) {
            dp[i] = 0;
        } else {
            const int l = max(0, i - k);
            const int r = i - 1;
            dp[i] = (sum[r + 1] - sum[l] + P) % P;
        }
        sum[i + 1] = (sum[i] + dp[i]) % P;
    }
    cout << dp[n] << endl;
    return 0;
}