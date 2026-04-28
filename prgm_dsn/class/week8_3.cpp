/*
* 对于一个 n 个点、 m 条边的有向无环图， 1 号点为起点， n 号点为终点，每条
边连接两个不同的顶点并拥有两个参数，分别为最大承重量 C 和通行时间 D 。
•
现要从起点向终点运送货物，一条路径所能承受的最大重量为路径经过的
边中最大承重量 C 的最小值。
•
你只有 T 时间可以运送货物，即从起点到终点的运输时间（经过边的通行时
间之和）必须小于等于 T ，求可以运送的最大重量。
* */
#include <iostream>
#include <vector>
#include <limits.h>
#include <algorithm>
using namespace std;

const int N = 1e4 + 10;
const int M = 5e4 + 10;

// 边的结构体
struct Edge {
    int to, c, d;
};

vector<Edge> g[N];
int n, m, T;
int dis[N];
bool vis[N];

// 判定函数，判断给定最小承重量mid下能否在时间T内到达终点
bool check(int mid) {
    fill(dis, dis + N, INT_MAX);
    fill(vis, vis + N, false);
    dis[1] = 0;
    for (int i = 0; i < n; i++) {
        int t = -1;
        for (int j = 1; j <= n; j++) {
            if (!vis[j] && (t == -1 || dis[j] < dis[t])) {
                t = j;
            }
        }
        if (t == -1) break;
        vis[t] = true;
        for (auto e : g[t]) {
            if (e.c >= mid && dis[e.to] > dis[t] + e.d) {
                dis[e.to] = dis[t] + e.d;
            }
        }
    }
    return dis[n] <= T;
}

int main() {
    cin >> n >> m >> T;
    for (int i = 0; i < m; i++) {
        int u, v, c, d;
        cin >> u >> v >> c >> d;
        g[u].push_back({v, c, d});
    }
    int l = 1, r = 1e7;
    while (l < r) {
        int mid = (l + r + 1) >> 1;
        if (check(mid)) {
            l = mid;
        } else {
            r = mid - 1;
        }
    }
    cout << l << endl;
    return 0;
}