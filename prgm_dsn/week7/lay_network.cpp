#include<bits/stdc++.h>
using namespace std;

vector<vector<int>>E;
int c=0;
void dfs(const int u, const int fa,vector<int>&d) {
    for (const int v : E[u]) {
        if (v == fa) continue;
        d[v] = d[u] + 1;
        if (d[v] > d[c]) c = v;
        dfs(v, u,d);
    }
}
int main() {
    int n;
    cin >> n;
    vector<int>d1;
    vector<int>d2;
    d1.resize(n+1,0);
    d2.resize(n+1,0);
    E.resize(n+1);
    int a,b;
    for (int i=0;i<n-1;i++) {
        cin >> a >> b;
        E[a].push_back(b);
        E[b].push_back(a);
    }
    dfs(1, 0,d1);
    d1[c]=0;
    dfs(c,0,d1);
    dfs(c,0,d2);
    for (int i=1;i<=n;i++) cout << max(d1[i],d2[i]) << " ";
    cout << endl;
    return 0;
}