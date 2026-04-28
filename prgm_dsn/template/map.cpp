#include <bits/stdc++.h>
using namespace std;
vector<vector<int>> dis;
#define INF 99999
void floyd(const int n) {
    for (int k=1;k<=n;k++) {
        for (int i=1;i<=n;i++) {
            for (int j=1;j<=n;j++) {
                if (dis[i][k]==INF||dis[k][j]==INF) continue;
                dis[i][j]=min(dis[i][j],dis[i][k]+dis[k][j]);
            }
        }
    }
}
void init(const int n) {
    dis.clear();
    dis.resize(n+1,vector<int>(n+1,INF));
    for (int i=1;i<=n;i++) {
        dis[i][i]=0;
    }
}
struct Edge {
    int t;
    int weight;
    Edge(const int t, const int w) : t(t), weight(w) {}
};
vector<int> dijkstra(const vector<vector<Edge>>& graph, int start) {
    const size_t n = graph.size();
    vector<int> dist(n, INT_MAX);
    dist[start] = 0;
    priority_queue<pair<int, int>, vector<pair<int, int>>, greater<>> pq;
    pq.emplace(0, start);
    while (!pq.empty()) {
        const int u = pq.top().second;
        const int d = pq.top().first;
        pq.pop();
        if (d > dist[u]) continue;
        for (const Edge& edge : graph[u]) {
            int v = edge.t;
            if (const int weight = edge.weight; dist[u] + weight < dist[v]) {
                dist[v] = dist[u] + weight;
                pq.emplace(dist[v], v);
            }
        }
    }
    return dist;
}
// n 表示图中顶点的数量
int n, m, s;
// Bellman - Ford 算法实现（解决负环）
void bellman_ford() {
    // 初始化 dis 向量，将所有顶点到源点的距离初始化为一个很大的值（这里设为 1e9）
    // 表示初始时认为这些顶点到源点的距离是无穷大
    // dis 向量用于存储源点 s 到图中各个顶点的最短距离
    vector<int> dis;
    // eg 向量存储图的边信息，每个元素是一个三元组 (u, v, w)
    // 其中 u 是边的起点，v 是边的终点，w 是边的权重
    vector<std::tuple<int, int, int>> eg;
    dis.assign(dis.size(), 1e9);
    // 源点到自身的距离为 0
    dis[s] = 0;
    // Bellman - Ford 算法需要进行 n - 1 轮松弛操作
    // 因为在一个具有 n 个顶点的图中，任意两个顶点之间的最短路径最多包含 n - 1 条边
    for (int i = 1; i < n; ++i) {
        // 遍历图中的每一条边
        for (auto [u, v, w] : eg) {
            // 进行松弛操作，如果通过边 (u, v) 可以使得到达顶点 v 的距离更短
            // 则更新 dis[v] 的值
            dis[v] = min(dis[v], dis[u] + w);
        }
    }
}
typedef pair<int, int> pii;
// SPFA算法函数
void spfa() {
    vector<int> dis, inq;
    vector<vector<pii>> e;
    // 初始化距离数组，设各点到源点距离为极大值
    dis.assign(dis.size(), 1e9);
    // 初始化入队标记数组，设各点均未入队
    inq.assign(inq.size(), 0);
    queue<int> q;
    q.push(s);
    inq[s] = 1, dis[s] = 0;
    while (!q.empty()) {
        int u = q.front();
        q.pop();
        inq[u] = 0;
        for (auto [v, w] : e[u]) {
            if (dis[v] > dis[u] + w) {
                dis[v] = dis[u] + w;
                if (!inq[v]) {
                    q.push(v);
                    inq[v] = 1;
                }
            }
        }
    }
}
// SPFA算法函数，增加了判断负环功能
bool spfa_() {
    vector<int> dis, inq, cnt;
    vector<vector<pii>> e;
    // 初始化距离数组，设各点到源点距离为极大值
    dis.assign(dis.size(), 1e9);
    // 初始化入队标记数组，设各点均未入队
    inq.assign(inq.size(), 0);
    // 初始化每个点的入队次数数组，初始为0
    cnt.assign(cnt.size(), 0);
    queue<int> q;
    q.push(s);
    inq[s] = 1, dis[s] = 0;
    while (!q.empty()) {
        int u = q.front();
        q.pop();
        inq[u] = false;
        for (auto [v, w] : e[u]) {
            if (dis[v] > dis[u] + w) {
                // 若点v入队次数超过顶点数n，说明存在负环
                if (++cnt[v] > n)
                    return true;
                dis[v] = dis[u] + w;
                if (!inq[v]) {
                    q.push(v);
                    inq[v] = true;
                }
            }
        }
    }
    return false;
}

int main() {
    vector<vector<Edge>>graph(1000);
    vector<int> dist=dijkstra(graph,1);
    return 0;
}