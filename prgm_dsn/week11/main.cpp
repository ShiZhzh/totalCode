#include <bits/stdc++.h>
using namespace std;
int maximizeWindEnergy(int n, int D, vector<int>& positions, vector<int>& energies) {
    // dp[i] 表示在第 i 个位置放置风力发电机能获得的最大能量
    vector<int> dp(n, 0);

    // 初始化第一个位置的能量
    dp[0] = energies[0];

    // 遍历每个位置
    for (int i = 1; i < n; ++i) {
        // 初始值：当前位置的能量
        dp[i] = energies[i];

        // 检查之前的所有位置，确保满足距离限制
        for (int j = 0; j < i; ++j) {
            if (positions[i] - positions[j] >= D) {
                dp[i] = max(dp[i], dp[j] + energies[i]);
            }
        }
    }

    // 返回最大能量
    return *max_element(dp.begin(), dp.end());
}
int main() {
    std::cout << "Hello, World!" << std::endl;
    return 0;
}