#include<bits/stdc++.h>
using namespace std;
#define MAX 1000010
int main() {
    int n;
    cin >> n;
    vector<long long> cnt(MAX, 0);
    int max_num = 0;
    for (int i = 0; i < n; i++) {
        int num;
        cin >> num;
        cnt[num] += num;
        if (num > max_num) max_num = num;
    }
    vector<long long> dp(MAX, 0);
    dp[0] = 0;
    dp[1] = cnt[1];
    for (int i = 2; i <= max_num; i++) {
        dp[i] = max(dp[i-1], dp[i-2] + cnt[i]);
    }
    cout << dp[max_num] << endl;
    return 0;
}
