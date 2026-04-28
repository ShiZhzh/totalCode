#include<bits/stdc++.h>
using namespace std;

int main() {
    int n, m;
    cin >> n >> m;
    vector<long long> a(n + 1), sum(n + 1, 0);
    for (int i = 1; i <= n; i++) {
        cin >> a[i];
        sum[i] = sum[i - 1] + a[i]; // 前缀和
    }
    deque<long long> q;
    q.push_back(0); // 初始化队列
    long long ans = 0;
    for (int i = 1; i <= n; i++) {
        // 保持队列单调递增
        while (!q.empty() && sum[q.back()] > sum[i]) {
            q.pop_back();
        }
        q.push_back(i);
        // 保证区间长度不超过 m
        while (!q.empty() && i - q.front() > m) {
            q.pop_front();
        }
        // 更新答案
        if (!q.empty()) {
            ans = max(ans, 1LL * sum[i] - sum[q.front()]);
        }
    }
    cout << ans << endl;
    return 0;
}
