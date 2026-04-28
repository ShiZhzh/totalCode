#include <bits/stdc++.h>
using namespace std;

int main() {
    int n, v;
    cin >> n >> v;
    vector<int> w(n + 1), c(n + 1);
    for (int i = 1; i <= n; i++) cin >> w[i] >> c[i];
    vector<vector<int>> f(n + 1, vector<int>(v + 1, 0)); // f[i][j] 表示前 i 件物品、容量为 j 时的最大价值
    vector<vector<bool>> g(n + 1, vector<bool>(v + 1, false)); // g[i][j] 记录是否选择了第 i 件物品
    //使用传统的dp
    for (int i = 1; i <= n; i++) {
        for (int j = 0; j <= v; j++) {
            if (j >= w[i]) { // 当前容量可以选择物品 i
                if (f[i - 1][j] < f[i - 1][j - w[i]] + c[i]) {
                    f[i][j] = f[i - 1][j - w[i]] + c[i]; // 选择物品 i
                    g[i][j] = true; // 记录选择了物品 i
                } else {
                    f[i][j] = f[i - 1][j]; // 不选择物品 i
                }
            } else {
                f[i][j] = f[i - 1][j]; // 当前容量不足以选择物品 i
            }
        }
    }
    cout << f[n][v] << endl;
    // 回溯寻找被选中的物品
    vector<int> items; // 用于存储选中的物品编号
    int remain = v;    // 当前剩余容量
    for (int i = n; i >= 1; i--) {
        if (g[i][remain]) { // 如果选择了物品 i
            items.push_back(i); // 将物品编号加入结果
            remain -= w[i];     // 减去该物品的重量
        }
    }
    // 输出选中的物品编号（现在是从大到小，可以用reserve反转）
    for (const int item : items) {
        cout << item << " ";
    }
    cout << endl;
    return 0;
}