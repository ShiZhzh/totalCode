#include<bits/stdc++.h>
#define ll long long int
using namespace std;
int main() {
    int n;
    cin >> n;
    vector<vector<int>> matrix(3, vector<int>(n));
    for (int i = 0; i < 3; ++i)
        for (int j = 0; j < n; ++j)
            cin >> matrix[i][j];
    vector<vector<ll>> dp(n, vector<ll>(3, LLONG_MAX));
    for (int i = 0; i < 3; ++i) {
        dp[0][i] = 0;
    }
    for (int col = 1; col < n; col++) {
        for (int row = 0; row < 3; row++) {
            for (int pre = 0; pre < 3; pre++) {
                dp[col][row] = min(dp[col][row], dp[col-1][pre] + abs(matrix[pre][col-1] - matrix[row][col]));
            }
        }
    }
    const ll ans = min({dp[n-1][0], dp[n-1][1], dp[n-1][2]});
    cout << ans << endl;
    return 0;
}
