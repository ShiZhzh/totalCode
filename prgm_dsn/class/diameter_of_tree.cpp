#include <iostream>
#include <cstring>
using namespace std;

//maxv：源点能到的最远点，maxdis:最远点对应的距离,
const int maxn = 1e4 + 5;
struct Edge { int to, next, w; }edges[2 * maxn];
int head[maxn], maxdis,maxv, ne;

void add(int u, int v, int w) {
    edges[ne] = { v, head[u], w };
    head[u] = ne++;
}

//u：dfs的源点，f: u点的父节点，d2s：u点到源点的距离
void dfs(int u, int f, int d2s) {
    if (maxdis < d2s){
        maxdis = d2s;
        maxv = u;
    }
    for (int e = head[u]; e != -1; e = edges[e].next) {
        int v = edges[e].to, w = edges[e].w;
        if (v == f) continue;  //父节点已经访问过，防止重复遍历，相反孩子不会重复遍历。
        dfs(v, u, d2s + w);
    }
}

int main() {
    int e, u, v, w, s;
    cin >> e;
    memset(head, -1, sizeof(head));
    for (int i = 1; i <= e; i++) {
        cin >> u >> v >> w;
        add(u, v, w), add(v, u, w);
    }
    dfs(1, -1, 0); //从结点1开始遍历，找到最远点maxv及对应的最远距离maxdis
    maxdis = 0;
    dfs(maxv, -1, 0);//从结点maxv开始遍历，找到最远点对应的距离maxdis
    cout << maxdis << endl;
    return 0;
}
//#include <cstdio>
// #include <algorithm>
// #include <cstring>
// using namespace std;
//
// const int maxn = 1e4 + 5;
//
// struct Edge {
//     int to, next, w;
// } edges[2 * maxn];
//
// int head[maxn], vis[maxn], d1[maxn], d2[maxn], maxv, n, ne;
//
// void add(int u, int v, int w) {
//     edges[ne] = {v, head[u], w};
//     head[u] = ne++;
// }
//
// void dfs(int u, int f, int depth, int *d) {
//     d[u] = depth;
//     if (d[maxv] < d[u]) maxv = u;
//     for (int e = head[u]; e != -1; e = edges[e].next) {
//         int v = edges[e].to, w = edges[e].w;
//         if (v == f) continue;
//         dfs(v, u, depth + w, d);
//     }
// }
//
// int main() {
//     int n, u, v, w, s;
//     while (~scanf("%d", &n)) {
//         memset(head, -1, sizeof(head));
//         ne = 0;
//         for (int i = 2; i <= n; i++) {
//             scanf("%d%d", &v, &w);
//             add(i, v, w), add(v, i, w);
//         }
//         s = 1, d1[maxv] = 0;
//         dfs(s, -1, 0, d1);
//         s = maxv, d1[maxv] = 0;
//         dfs(s, -1, 0, d1);
//         s = maxv, d2[maxv] = 0;
//         dfs(s, -1, 0, d2);
//
//         for (int i = 1; i <= n; i++)
//             printf("%d\n", max(d1[i], d2[i]));
//     }
//     return 0;
// }

//DP
// #include <cstdio>
// #include <algorithm>
// #include <cstring>
// using namespace std;
//
// const int maxn = 1e4 + 5;
// struct Edge { int to, next, w; }edges[2 * maxn];
// int head[maxn], dis[maxn][3], maxson[maxn], vis[maxn], n, tot;
//
// void add(int u, int v, int w) {
//     edges[tot] = { v, head[u], w };
//     head[u] = tot++;
// }
// void dfs1(int u) {
//     vis[u] = 1; dis[u][0] = dis[u][1] = 0;
//     for (int e = head[u]; e != -1; e = edges[e].next) {
//         int v = edges[e].to, w = edges[e].w;
//         if (vis[v]) continue;
//         dfs1(v);
//         int dist = dis[v][0] + w;
//         if (dist >= dis[u][0]) {
//             dis[u][1] = dis[u][0]; dis[u][0] = dist;
//             maxson[u] = v;
//         }
//         else if (dist > dis[u][1])
//             dis[u][1] = dist;
//     }
// }
// void dfs2(int u) {
//     vis[u] = 1;
//     for (int e = head[u]; e != -1; e = edges[e].next) {
//         int v = edges[e].to, w = edges[e].w;
//         if (vis[v]) continue;
//         if (v != maxson[u]) dis[v][2] = max(dis[u][0], dis[u][2]) + w;
//         else  dis[v][2] = max(dis[u][1], dis[u][2]) + w;
//         dfs2(v);
//     }
// }
//
// void init() {
//     memset(head, -1, sizeof(head));
//     memset(vis, 0, sizeof(vis));
//     memset(dis, 0, sizeof(dis));
//     memset(maxson, 0, sizeof(maxson));
//     tot = 0;
// }
//
// int main() {
//     int u, v, w;
//     while (~scanf("%d", &n)) {
//         init();
//         for (int i = 2; i <= n; i++) {
//             scanf("%d%d", &v, &w);
//             add(i, v, w);
//             add(v, i, w);
//         }
//         dfs1(1);
//         memset(vis, 0, sizeof(vis));
//         dfs2(1);
//         for (int i = 1; i <= n; i++)
//             printf("%d\n", max(dis[i][0], dis[i][2]));
//     }
//     return 0;
// }
