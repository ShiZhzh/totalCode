#include <bits/stdc++.h>
using namespace std;
struct Edge {
    int t;
    int weight;
    int time;
    Edge(const int t, const int w,const int ti) : t(t), weight(w), time(ti) {}
};
void dijkstra(const vector<vector<Edge>>& graph,vector<int>& dist, const int& mid) {
    int start=1;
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
            if (const int time = edge.time; dist[u] + time < dist[v]&&edge.weight >= mid) {
                dist[v] = dist[u] + time;
                pq.emplace(dist[v], v);
            }
        }
    }
}

int main() {
    int x;
    cin >> x;
    while (x--) {
        int n,m,t;
        cin >> n >> m >> t;
        vector<vector<Edge>> graph(n+1);
        for (int i = 0; i < m; i++) {
            int a,b,c,d;
            cin >> a >> b >> c >> d;
            graph[a].emplace_back(b,c,d);
            graph[b].emplace_back(a,c,d);
        }
        int l=0;int r=10000000;
        while (l<r) {
            int mid = (l+r)>>1;
            vector<int> dist(n+1,INT_MAX);
            dijkstra(graph,dist,mid);
            if (dist[n] <=t) {
                l = mid+1;
            }
            else {
                r = mid;
            }
        }
        vector<int> dist(n+1,INT_MAX);
        dijkstra(graph,dist,l);
        // for (int i=1;i<=n;i++) {
        //     cout << dist[i] << " ";
        // }cout << endl;
        if (dist[n] > t) {
            l-=1;
        }
        cout << l << endl;
    }
    return 0;
}