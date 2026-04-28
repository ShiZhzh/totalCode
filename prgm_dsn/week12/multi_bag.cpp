#include<bits/stdc++.h>
#define ll long long int
using namespace std;
//将一个物品加入到背包中，更新背包容量对应的价值
void addItem(const int w, const ll c, vector<ll>& f, const int v) {
    for (int j = v; j >= w; j--) { // 倒序遍历容量，防止覆盖之前的状态值
        f[j] = max(f[j], f[j - w] + c); // 更新容量 j 的最大价值
    }
}
int main() {
    int n, v;
    cin >> n >> v;
    vector<ll> f(v + 1, 0); // 动态规划数组，初始化为 0，表示初始时没有任何物品
    while (n--) {
        int w, c, k;
        cin >> w >> c >> k;
        // 将物品拆分为若干个 2 的幂次方件
        for (int i = 1; k > 0; k -= i, i *= 2) {
            const int sz = min(k, i); // 计算当前分组的数量，取 k 和 i 的较小值
            addItem(w * sz, c * sz, f, v); // 将分组后的物品加入背包
        }
    }
    cout << f[v] << endl;
    return 0;
}