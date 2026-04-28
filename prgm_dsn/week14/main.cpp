#include <bits/stdc++.h>
#define ll long long
using namespace std;
void dfs(const ll u, const ll fa, vector<vector<ll>>& tree, vector<ll>& len, vector<ll>& cnt, ll& max_d, ll& num_d) {
    for (const auto &i : tree[u]) {
        if (i == fa) continue; // 跳过父节点
        dfs(i, u, tree, len, cnt, max_d, num_d);
        const ll combined_len = len[u] + len[i] + 1;
        if (combined_len > max_d) {
            max_d = combined_len;
            num_d = cnt[i] * cnt[u];
        } else if (combined_len == max_d) {
            num_d += cnt[i] * cnt[u];
        }
        if (len[i] + 1 > len[u]) {
            len[u] = len[i] + 1;
            cnt[u] = cnt[i];
        } else if (len[i] + 1 == len[u]) {
            cnt[u] += cnt[i];
        }
    }
}
int main() {
    ll n;
    cin >> n;
    vector<vector<ll>> tree(n + 1); // 邻接表存储树
    for (ll i = 1; i < n; i++) {
        ll a, b;
        cin >> a >> b;
        tree[a].push_back(b);
        tree[b].push_back(a);
    }
    vector<ll> len(n + 1, 0); // 记录节点的最大深度
    vector<ll> cnt(n + 1, 1); // 记录节点的最大深度的数量
    ll max_d = 0, num_d = 0;  // 记录最大直径和其数量
    dfs(1, 0, tree, len, cnt, max_d, num_d); // 从节点 1 开始深度优先搜索
    cout << max_d << " " << num_d << endl;
    return 0;
}