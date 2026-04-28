#include<bits/stdc++.h>
#define INF 1e8
#define  EPS 1e-6
using namespace std;
struct Edge {
    int x, y;
    double value, cost;
};
vector<Edge> edges;
vector<vector<int>> adj;
int n, m;
bool spfa(const double mid) {
    vector<double> dist(n+1, 0.0);
    vector<int> cnt(n+1, 0);
    vector<bool> inq(n+1, true);
    deque<int> q;
    // 所有点入队，保证全图负环都能检测到
    for (int i = 1; i <= n; ++i) q.push_back(i);
    while (!q.empty()) {
        const int u = q.front(); q.pop_front();
        inq[u] = false;
        for (const int i : adj[u]) {
            const auto &e = edges[i];
            const double w = mid * e.cost - e.value;
            if (dist[u] + w < dist[e.y]) {
                dist[e.y] = dist[u] + w;
                if (++cnt[e.y] >= n)
                    return true;  // 存在趣味/费用 > mid 的回路
                if (!inq[e.y]) {
                    q.push_back(e.y);
                    inq[e.y] = true;
                }
            }
        }
    }
    return false;
}

double solve() {
    double l = 0.0, r = 1000.0;
    while (r - l > EPS) {
        const double mid = (l + r) / 2.0;
        if (spfa(mid)) {
            l = mid;
        }
        else {
            r = mid;
        }
    }
    return l;
}
int main() {
    cin >> n >> m;
    adj.resize(n+1);
    for (int i = 0; i < m; ++i) {
        int x, y;
        double value, cost;
        cin >> x >> y >> value >> cost;
        edges.push_back({x, y, value, cost});
        adj[x].push_back(i);
    }
    const double ans = solve();
    cout << fixed << setprecision(1) << ans << endl;
    return 0;
}