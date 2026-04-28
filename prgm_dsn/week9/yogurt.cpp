#include<bits/stdc++.h>
#define INF 1e8
using namespace std;
using Graph = vector<vector<pair<int, int>>>;
bool spfa(const Graph& graph, vector<int>& dist, const int start) {
    const size_t n = graph.size();//节点数
    vector<bool> reach(n, false);//记录是否在队中
    vector<int> count(n, 0);//记录到达次数
    queue<int> q;//放置待处理节点
    dist[start] = 0;
    q.push(start);
    reach[start] = true;
    count[start] = 1;
    while (!q.empty()) {
        const int u = q.front();
        q.pop();
        reach[u] = false;//设为不在队中
        for (const auto& edge : graph[u]) {
            int v = edge.first;
            const int weight = edge.second;
            if (dist[v] > dist[u] + weight) {//松弛操作
                dist[v] = dist[u] + weight;
                if (!reach[v]) {
                    q.push(v);
                    reach[v] = true;//在队中
                    count[v]++;//访问次数加一
                    if (count[v] > n) {
                        return false; // 存在负权环
                    }
                }
            }
        }
    }
    return true;
}
int main() {
    int n, m;
    cin >> n >> m;
    Graph graph(n + 1);
    vector<int> dist(n + 1, INF);
    // 每个坑最多种一瓶酸奶的限制
    for (int i = 1; i <= n; i++) {
        graph[i - 1].emplace_back(i, 1);
        graph[i].emplace_back(i - 1, 0);
    }
    for (int i = 0; i < m; i++) {
        int k, a, b, c;
        cin >> k >> a >> b >> c;
        //使用差分约束的条件建立边
        switch (k) {
            case 1:
                graph[a - 1].emplace_back(b, c);
                break;
            case 2:
                graph[b].emplace_back(a - 1, -c);
                break;
            case 3:
                graph[a - 1].emplace_back(b, c - 1);
                break;
            case 4:
                graph[b].emplace_back(a - 1, -c - 1);
                break;
            case 5:
                graph[a - 1].emplace_back(b, c);
                graph[b].emplace_back(a - 1, -c);
                break;
            default:
                break;
        }
    }
    //跑spfa算法，看能否得到一条合法路径，其中负环是非法的
    if (spfa(graph, dist, 0)) {
        if (dist[n] == INF) {
            cout << "impossible" << endl;
        } else {
            cout << dist[n] << endl;
        }
    } else {
        cout << "impossible" << endl;
    }
    return 0;
}