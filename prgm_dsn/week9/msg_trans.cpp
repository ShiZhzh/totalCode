#include<bits/stdc++.h>
#define INF 1e8
using namespace std;
using Graph = vector<vector<int>>;

// 第一次深度优先搜索，将节点按完成搜索的顺序压入栈中
void dfs(const Graph& graph, vector<bool>& visited, stack<int>& order, const int u) {
    visited[u] = true;
    // 遍历当前节点的所有邻接节点
    for (const int v : graph[u]) {
        if (!visited[v]) {
            dfs(graph, visited, order, v);
        }
    }
    // 当前节点完成搜索，压入栈中
    order.push(u);
}

// 第二次深度优先搜索，划分强连通分量
void dfs_(const Graph& graph_, vector<bool>& visited, vector<int>& scc, const int u, const int begin) {
    visited[u] = true;
    // 标记当前节点所属的强连通分量
    scc[u] = begin;
    // 遍历当前节点在反向图中的所有邻接节点
    for (const int v : graph_[u]) {
        if (!visited[v]) {
            dfs_(graph_, visited, scc, v, begin);
        }
    }
}

// Kosaraju 算法实现
int kosaraju(const Graph& graph, const Graph& graph_, const int n) {
    vector<bool> visited(n + 1, false);
    stack<int> order;
    // 第一次深度优先搜索
    for (int i = 1; i <= n; ++i) {
        if (!visited[i]) {
            dfs(graph, visited, order, i);
        }
    }
    // 重置访问标记数组
    fill(visited.begin(), visited.end(), false);
    vector<int> scc(n + 1, 0);
    int unreach = 0;
    // 第二次深度优先搜索
    while (!order.empty()) {
        const int u = order.top();
        order.pop();
        if (!visited[u]) {
            ++unreach;
            dfs_(graph_, visited, scc, u, unreach);
        }
    }
    vector<int> in_deg(unreach + 1, 0);
    // 计算每个强连通分量的入度
    for (int u = 1; u <= n; ++u) {
        for (const int v : graph[u]) {
            if (scc[u] != scc[v]) {
                ++in_deg[scc[v]];
            }
        }
    }
    int count = 0;
    // 统计入度为 0 的强连通分量的数量
    for (int i = 1; i <= unreach; ++i) {
        if (in_deg[i] == 0) {
            ++count;
        }
    }
    return count;
}

int main() {
    int n, m;
    cin >> n >> m;
    Graph graph(n + 1);
    Graph graph_(n + 1);
    // 读取边的信息，构建图和反向图
    for (int i = 0; i < m;i++) {
        int a, b;
        cin >> a >> b;
        graph[a].push_back(b);
        graph_[b].push_back(a);
    }
    // 调用 Kosaraju 算法并输出结果
    cout << kosaraju(graph, graph_, n)<< endl;
    return 0;
}