#include <bits/stdc++.h>
#define  INF  1e9
using namespace std;
int main() {
    int n;
    cin >> n;
    vector<int> a(n + 1), prefix(2 * n + 1, 0); // 使用前缀和优化，并扩展数组
    for (int i = 1; i <= n; ++i) {
        cin >> a[i];
    }
    // 模拟环形排列，将数组扩展为两倍长度
    for (int i = 1; i <= 2 * n; ++i) {
        prefix[i] = prefix[i - 1] + a[(i - 1) % n + 1];
    }
    // 动态规划数组
    vector<vector<int>> dp_min(2 * n + 1, vector<int>(2 * n + 1, INF)); // 合并得分总和最小值
    vector<vector<int>> dp_max(2 * n + 1, vector<int>(2 * n + 1, -INF)); // 合并得分总和最大值
    // 初始化单个区间的边界条件
    for (int i = 1; i <= 2 * n; ++i) {
        dp_min[i][i] = dp_max[i][i] = 0; // 单堆石子不需要合并
    }
    // 动态规划计算
    for (int len = 2; len <= n; ++len) { // 区间长度
        for (int i = 1; i + len - 1 <= 2 * n; ++i) { // 左端点
            const int j = i + len - 1; // 右端点
            for (int k = i; k < j; ++k) { // 枚举分割点
                const int sum = prefix[j] - prefix[i - 1]; // 区间和
                dp_min[i][j] = min(dp_min[i][j], dp_min[i][k] + dp_min[k + 1][j] + sum);
                dp_max[i][j] = max(dp_max[i][j], dp_max[i][k] + dp_max[k + 1][j] + sum);
            }
        }
    }
    // 枚举圆形排列的起点，取最优解
    int min_score = INF, max_score = -INF;
    for (int i = 1; i <= n; ++i) {
        min_score = min(min_score, dp_min[i][i + n - 1]);
        max_score = max(max_score, dp_max[i][i + n - 1]);
    }
    cout << min_score << endl;
    cout << max_score << endl;
    return 0;
}