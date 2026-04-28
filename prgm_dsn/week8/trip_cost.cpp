#include <bits/stdc++.h>
using namespace std;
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
int main() {
    ios_base::sync_with_stdio(false);
    cin.tie(nullptr);
    cout.tie(nullptr);
    int t;
    cin>>t;
    while(t--) {
        int n;int m;
        cin>>n>>m;
        vector<vector<Edge>>graph1(n+1);
        vector<vector<Edge>>graph2(n+1);
        for(int i=1;i<=m;i++) {
            int s,e,c;
            cin>>s>>e>>c;
            graph1[s].emplace_back(e,c);
            graph2[e].emplace_back(s,c);
        }
        vector<int> dist1=dijkstra(graph1,1);
        vector<int> dist2=dijkstra(graph2,1);
        int dis=0;
        for(int i=1;i<=n;i++) {
            dis+=dist1[i]+dist2[i];
        }
        cout<<dis<<endl;
    }
    return 0;
}