#include<bits/stdc++.h>
using namespace std;
//并查集类
class Union {
    public:
    vector<int> parent;//父节点
    vector<int> rank;//秩
    int unconnected=0;//未连接的节点数，等于连通分支数
    //构造大小为n的元素0-n-1的并查集
    explicit Union(const int n) {
        parent.resize(n);
        rank.resize(n, 0);
        for (int i = 0; i < n; ++i) {
            parent[i] = i;
        }
        unconnected = n;
    }
    //找寻父节点
    int find(const int x) {
        if (parent[x] != x) {
            parent[x] = find(parent[x]);//路径压缩
        }
        return parent[x];
    }

    /**
     * 连接两个节点
     * @param x 节点1
     * @param y 节点2
     */
    void unite(const int x, const int y) {
        const int root_of_x = find(x);
        const int root_of_y = find(y);
        if (root_of_x != root_of_y) {//不在一个连通分支
            //合并进秩更大的连通分支
            if (rank[root_of_x] < rank[root_of_y]) {
                parent[root_of_x] = root_of_y;
            } else if (rank[root_of_x] > rank[root_of_y]) {
                parent[root_of_y] = root_of_x;
            } else {//秩相等选一个
                parent[root_of_y] = root_of_x;
                rank[root_of_x]++;
            }
            unconnected--;//连接后连通分支少一个
        }
    }
    //x y是否在一个连通分支
    bool connected(const int x, const int y) {
        return find(x) == find(y);
    }
};
//边结构体
struct Edge {
    int u, v;//两个顶点
    long long int weight;//边权
    Edge(const int u, const int v, const int weight) : u(u), v(v), weight(weight) {}
    //以权为比较标准，优先级队列使用
    bool operator>(const Edge& other) const {
        return weight > other.weight;
    }
};

/**
 * Kruskal 算法实现
 * @param n 点数
 * @param edges 边集
 * @return first：最小生成树权重（总水渠代价） second：连通分支数
 */
pair<long long int,int> kruskal(const int n, priority_queue<Edge,vector<Edge>,greater<>>edges) {
    Union un(n);
    long long int min_w = 0;//最小生成树权重
    //传入的边已经筛选了，遍历所有边
    while(!edges.empty()) {
        //边连接不可达的两节点
        if (const Edge edge=edges.top();(edge.u!=edge.v)&&(!un.connected(edge.u, edge.v))) {
            un.unite(edge.u, edge.v);
            min_w += edge.weight;
        }
        edges.pop();
    }
    return make_pair(min_w,un.unconnected);
}

int main() {
    int n,m;
    long long p;
    cin>>n>>m>>p;
    priority_queue<Edge,vector<Edge>,greater<>> pq;//边集，top是最小权重边
    for(int i=0;i<m;i++) {
        int u,v;
        long long int w;
        cin>>u>>v>>w;
        if (w<p) {//只有代价低于建水泵才存入
            pq.emplace(u,v,w);
        }
    }
    const auto [fst, snd]=kruskal(n,pq);
    const long long int ans=fst+p*snd;//连通分支一个水泵，加水渠代价
    cout<<ans;
    return 0;
}