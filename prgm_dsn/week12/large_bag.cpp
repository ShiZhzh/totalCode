#include<bits/stdc++.h>
#define ll long long
using namespace std;
// 生成所有子集的重量和价值
vector<pair<ll, ll>> get_subsets(const vector<pair<ll, ll>>& group) {
    vector<pair<ll, ll>> subsets;
    const int n = group.size();
    for (int i = 0; i < (1 << n); i++) {
        ll weight = 0, value = 0;
        for (int j = 0; j < n; j++) {
            if (i & (1 << j)) {
                weight += group[j].first;
                value += group[j].second;
            }
        }
        subsets.emplace_back(weight, value);
    }
    return subsets;
}
// 优化子集，去掉劣质的解
vector<pair<ll, ll>> deal_subsets(vector<pair<ll, ll>>& subsets) {
    sort(subsets.begin(), subsets.end());
    vector<pair<ll, ll>> optimized;
    ll max_value = 0;
    for (auto& [weight, value] : subsets) {
        if (optimized.empty() || value > max_value) {
            optimized.emplace_back(weight, value);
            max_value = value;
        }
    }
    return optimized;
}
int main() {
    int N;ll V;
    cin >> N >> V;
    vector<pair<ll, ll>> items(N);
    for (int i = 0; i < N; i++) {
        cin >> items[i].first >> items[i].second;
        if (items[i].first > V) { // 超过容量的物品无效
            items[i].second = 0;
        }
    }
    // 分组
    const vector<pair<ll, ll>> group1(items.begin(), items.begin() + N / 2);
    const vector<pair<ll, ll>> group2(items.begin() + N / 2, items.end());
    // 生成子集
    auto subsets1 = get_subsets(group1);
    auto subsets2 = get_subsets(group2);
    // 优化子集
    subsets1 = deal_subsets(subsets1);
    subsets2 = deal_subsets(subsets2);
    ll max_total_value = 0;
    for (auto& [weight1, value1] : subsets1) {
        if (weight1 > V) continue;
        const ll remaining_weight = V - weight1;
        // 二分查找找到组2的最优解
        ll best_value2 = 0;
        int left = 0, right = static_cast<int>(subsets2.size()) - 1;
        while (left <= right) {
            if (const int mid = (left + right) / 2; subsets2[mid].first <= remaining_weight) {
                best_value2 = subsets2[mid].second;
                left = mid + 1;
            } else {
                right = mid - 1;
            }
        }
        // 更新最大总价值
        max_total_value = max(max_total_value, value1 + best_value2);
    }
    cout << max_total_value << endl;
    return 0;
}