#include<bits/stdc++.h>
using namespace std;
using Graph = vector<vector<int>>;
bool toposort(const int n, const Graph& graph, vector<int> in_deg,vector<int>& ans) {
    priority_queue<int,vector<int>,greater<>>q;
    for (int i = 0; i < n; ++i) {
        if (in_deg[i] == 0) {
            q.push(i);
        }
    }
    while (!q.empty()) {
        int u = q.top();
        q.pop();
        ans.push_back(u);
        for (int v : graph[u]) {
            if (--in_deg[v] == 0) {
                q.push(v);
            }
        }
    }
    return ans.size() == n;
}
int main() {
    int n,m;
    cin>>n>>m;
    Graph graph(n);
    vector<int> in_deg(n, 0);
    for (int i = 0; i < m; ++i) {
        int u,v;
        cin>>u>>v;
        graph[u-1].push_back(v-1);
        in_deg[v-1]++;
    }
    vector<int> ans;
    toposort(n, graph,in_deg, ans);
    for (const int an : ans) {
        cout<<an+1<<" ";
    }
    cout<<endl;
    return 0;
}