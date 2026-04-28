#include<bits/stdc++.h>
using namespace std;

const int N = 100010;
vector<int> e[N];
bool vis[N];

void bfs(int s) {
    queue<int> q;
    q.push(s);
    vis[s] = true;
    while (!q.empty()) {
        int u = q.front();
        q.pop();
        cout << u << '\n';
        for (int v : e[u]) {
            if (!vis[v]) {
                vis[v] = true;
                q.push(v);
            }
        }
    }
}
void dfs(int u) {
    cout << u << '\n';
    for (int v : e[u]) {
        if (!vis[v]) {
            vis[v] = true;
            dfs(v);
        }
    }
}



