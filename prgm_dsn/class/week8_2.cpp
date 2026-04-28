/*
* 题意
•
在喵星中，猫猫快线是市民从市内去喵星机场的首选交通
工具。猫猫快线分为经济线和商业线两种，线路、速度和
价钱都不同。 TT 有一张商业线车票，可以坐一站商业线，
而其他时候只能乘坐经济线。假设换乘时间忽略不计，你
的任务是找一条去喵星机场最快的线路。
•
输入猫猫快线中的车站总数，起点和终点，以及商业线与
经济线连接的两个车站和单程花费的时间
•
1≤车站数量≤1𝑒5,1≤商业线数量≤1𝑒5，1≤经济线数量≤1𝑒5
* */
#include <iostream>
#include <vector>
#include <algorithm>
#include <limits.h>
using namespace std;
const int N = 1e5 + 10;

// 边的结构体
struct Edge {
    int to, w;
};

// 思路1：枚举商业线
int solveByEnumeration(int n, int start, int end, int m1, int m2) {
    vector<Edge> g1[N], g2[N];
    int dis1[N], dis2[N];
    bool vis[N];

    auto dijkstra = [&](int s, vector<Edge> g[], int dis[]) {
        fill(dis, dis + N, INT_MAX);
        fill(vis, vis + N, false);
        dis[s] = 0;
        for (int i = 0; i < N; i++) {
            int t = -1;
            for (int j = 1; j < N; j++) {
                if (!vis[j] && (t == -1 || dis[j] < dis[t])) {
                    t = j;
                }
            }
            if (t == -1) break;
            vis[t] = true;
            for (auto e : g[t]) {
                if (dis[e.to] > dis[t] + e.w) {
                    dis[e.to] = dis[t] + e.w;
                }
            }
        }
    };

    for (int i = 0; i < m2; i++) {
        int u, v, w;
        cin >> u >> v >> w;
        g1[u].push_back({v, w});
        g2[v].push_back({u, w});
    }

    dijkstra(start, g1, dis1);
    dijkstra(end, g2, dis2);

    int res = dis1[end];
    for (int i = 0; i < m1; i++) {
        int u, v, w;
        cin >> u >> v >> w;
        res = min(res, min(dis1[u] + dis2[v] + w, dis1[v] + dis2[u] + w));
    }
    return res;
}

// 思路2：分层图
int solveByLayeredGraph(int n, int start, int end, int m1, int m2) {
    vector<Edge> g[N * 2];
    int dis[N * 2];
    bool vis[N * 2];

    auto dijkstra = [&](int s) {
        fill(dis, dis + N * 2, INT_MAX);
        fill(vis, vis + N * 2, false);
        dis[s] = 0;
        for (int i = 0; i < N * 2; i++) {
            int t = -1;
            for (int j = 1; j < N * 2; j++) {
                if (!vis[j] && (t == -1 || dis[j] < dis[t])) {
                    t = j;
                }
            }
            if (t == -1) break;
            vis[t] = true;
            for (auto e : g[t]) {
                if (dis[e.to] > dis[t] + e.w) {
                    dis[e.to] = dis[t] + e.w;
                }
            }
        }
    };

    for (int i = 0; i < m2; i++) {
        int u, v, w;
        cin >> u >> v >> w;
        g[u].push_back({v, w});
        g[v].push_back({u, w});
        g[u + n].push_back({v + n, w});
        g[v + n].push_back({u + n, w});
    }

    for (int i = 0; i < m1; i++) {
        int u, v, w;
        cin >> u >> v >> w;
        g[u].push_back({v + n, w});
        g[v].push_back({u + n, w});
    }

    dijkstra(start);
    return min(dis[end], dis[end + n]);
}

// 思路3：单源最短路变形
int solveByModifiedDijkstra(int n, int start, int end, int m1, int m2) {
    vector<Edge> g[N];
    int dis[N][2];
    bool vis[N][2];

    auto dijkstra = [&](int s) {
        fill(dis[0], dis[0] + 2 * N, INT_MAX);
        fill(vis[0], vis[0] + 2 * N, false);
        dis[s][0] = 0;
        for (int i = 0; i < 2 * N; i++) {
            int t = -1;
            for (int j = 1; j < N; j++) {
                for (int k = 0; k < 2; k++) {
                    if (!vis[j][k] && (t == -1 || dis[j][k] < dis[t / N][t % N])) {
                        t = j * N + k;
                    }
                }
            }
            if (t == -1) break;
            int u = t / N, k = t % N;
            vis[u][k] = true;
            for (auto e : g[u]) {
                int v = e.to;
                if (k == 0) {
                    if (dis[v][0] > dis[u][0] + e.w) {
                        dis[v][0] = dis[u][0] + e.w;
                    }
                    if (dis[v][1] > dis[u][0] + e.w) {
                        dis[v][1] = dis[u][0] + e.w;
                    }
                } else {
                    if (dis[v][1] > dis[u][1] + e.w) {
                        dis[v][1] = dis[u][1] + e.w;
                    }
                }
            }
        }
    };

    for (int i = 0; i < m2; i++) {
        int u, v, w;
        cin >> u >> v >> w;
        g[u].push_back({v, w});
        g[v].push_back({u, w});
    }

    for (int i = 0; i < m1; i++) {
        int u, v, w;
        cin >> u >> v >> w;
        g[u].push_back({v, w});
        g[v].push_back({u, w});
    }

    dijkstra(start);
    return min(dis[end][0], dis[end][1]);
}

int main() {
    int n, start, end;
    int m1, m2;
    cin >> n >> start >> end;
    cin >> m1 >> m2;

    int result1 = solveByEnumeration(n, start, end, m1, m2);
    int result2 = solveByLayeredGraph(n, start, end, m1, m2);
    int result3 = solveByModifiedDijkstra(n, start, end, m1, m2);

    cout << "思路1结果: " << result1 << endl;
    cout << "思路2结果: " << result2 << endl;
    cout << "思路3结果: " << result3 << endl;

    return 0;
}