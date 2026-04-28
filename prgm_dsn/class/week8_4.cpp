/*
有 n 个点， m 条边，边是有向边，每条边有两个权值 𝑉𝑖,𝑃𝑖，图不保证连通
•
求出在所有的回路中
σ 𝑉𝑖σ 𝑃𝑖的最大值是多少。
•
回路不一定包括所有的点，但是不可以包含重复的点
*/
#include <iostream>
#include <cstring>
#include <vector>
#include <queue>
using namespace std;

const int N = 2010;
const int M = 5010;
const double eps = 1e-6;

// 边的结构体
struct Edge {
    int to;
    double v, p;
    int next;
} edges[M];

int head[N], idx;
int n, m;
double dist[N];
int cnt[N];  // 记录每个点的入队次数，用于判断负环
bool st[N];  // 记录点是否在队列中

// 添加边的函数
void add(int u, int v, double vv, double pp) {
    edges[idx].to = v;
    edges[idx].v = vv;
    edges[idx].p = pp;
    edges[idx].next = head[u];
    head[u] = idx++;
}

// SPFA算法判断是否存在负环
bool spfa(double mid) {
    memset(dist, 0, sizeof dist);
    memset(cnt, 0, sizeof cnt);
    memset(st, 0, sizeof st);

    queue<int> q;
    for (int i = 1; i <= n; i++) {
        q.push(i);
        st[i] = true;
    }

    while (q.size()) {
        int t = q.front();
        q.pop();
        st[t] = false;

        for (int i = head[t]; i != -1; i = edges[i].next) {
            int j = edges[i].to;
            double new_dist = dist[t] + mid * edges[i].p - edges[i].v;
            if (dist[j] > new_dist) {
                dist[j] = new_dist;
                cnt[j] = cnt[t] + 1;
                if (cnt[j] >= n) return true;  // 存在负环
                if (!st[j]) {
                    q.push(j);
                    st[j] = true;
                }
            }
        }
    }
    return false;
}

int main() {
    memset(head, -1, sizeof head);
    cin >> n >> m;
    for (int i = 0; i < m; i++) {
        int u, v;
        double vv, pp;
        cin >> u >> v >> vv >> pp;
        add(u, v, vv, pp);
    }

    double l = 0, r = 200;
    while (r - l > eps) {
        double mid = (l + r) / 2;
        if (spfa(mid)) {
            l = mid;
        } else {
            r = mid;
        }
    }

    printf("%.1f\n", l);
    return 0;
}