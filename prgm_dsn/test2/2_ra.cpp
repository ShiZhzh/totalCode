#include <iostream>
#include <vector>
#include <algorithm>
#include <functional>
using namespace std;

struct Edge {
    long long u, v, t, w;
    bool operator<(const Edge &other) const {
        return w < other.w;
    }
};

int main() {
    long long n, m;
    cin >> n >> m;
    vector<Edge> edges(m);
    for (long long i = 0; i < m; i++) {
        cin >> edges[i].u >> edges[i].v >> edges[i].t >> edges[i].w;
    }

    // 使用Kruskal算法构建MST
    sort(edges.begin(), edges.end());
    
    vector<vector<pair<long long, long long>>> adj(n + 1); // 邻接表表示MST，pair<目标城市, 道路类型>
    vector<long long> parent(n + 1);
    vector<long long> rank(n + 1, 0);
    
    for (long long i = 1; i <= n; i++) {
        parent[i] = i;
    }
    
    function<long long(long long)> find = [&](long long x) -> long long {
        if (parent[x] != x) {
            parent[x] = find(parent[x]);
        }
        return parent[x];
    };
    
    function<bool(long long, long long)> unite = [&](long long x, long long y) {
        long long rootX = find(x);
        long long rootY = find(y);
        if (rootX != rootY) {
            if (rank[rootX] < rank[rootY]) {
                parent[rootX] = rootY;
            } else {
                parent[rootY] = rootX;
                if (rank[rootX] == rank[rootY]) {
                    rank[rootX]++;
                }
            }
            return true;
        }
        return false;
    };
    
    long long totalCost = 0;
    for (const auto &edge : edges) {
        if (unite(edge.u, edge.v)) {
            totalCost += edge.w;
            adj[edge.u].push_back({edge.v, edge.t});
            adj[edge.v].push_back({edge.u, edge.t});
        }
    }
    
    // 检查连通性
    for (long long i = 2; i <= n; i++) {
        if (find(1) != find(i)) {
            cout << -1 << endl;
            return 0;
        }
    }
    
    // 检查从首都到每个城市的路径是否包含至少一条水泥路
    vector<bool> visited(n + 1, false);
    vector<bool> hasCementPath(n + 1, false);
    
    function<void(long long, bool)> dfs = [&](long long node, bool hasCement) {
        visited[node] = true;
        hasCementPath[node] = hasCement;
        
        for (const auto &[next, roadType] : adj[node]) {
            if (!visited[next]) {
                dfs(next, hasCement || (roadType == 1));
            }
        }
    };
    
    dfs(1, false); // 从首都开始DFS
    
    // 检查所有非首都城市是否有通往首都的水泥路径
    for (long long i = 2; i <= n; i++) {
        if (!hasCementPath[i]) {
            cout << -1 << endl;
            return 0;
        }
    }
    
    cout << totalCost << endl;
    return 0;
}
