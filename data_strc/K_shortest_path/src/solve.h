#ifndef SOLVE_H
#define SOLVE_H
#include <bits/stdc++.h>
using namespace std;
class KSP {
    public:
    KSP()=default;
    explicit KSP(istream& in){
        in >> n >> m >> k >> a >> b;
        graph.resize(n + 1);
        graph_rvs.resize(n + 1);
        for (int i = 0; i < m; ++i) {
            int u, v, l;
            in >> u >> v >> l;
            graph[u].emplace_back(v, l);
            graph_rvs[v].emplace_back(u, l);
        }
        h.resize(n + 1, INT_MAX);
    }

    void init(istream& in);//初始化图和成员变量
    void dijkstra(int b_);
    void a_star(int a_,int b_);
    void solve();//调用dijkstra和A*算法找出k短路
    void analyze_paths() const;//分析路径中点和路径子段的出现频率
    bool is_viable();//比较最短路和k短路
    void solve_lot(istream& in);//处理多源多目标K短路径

    vector<int>h;
    int n=0;int m=0;int k=0;int a=0;int b=0;
    vector<vector<pair<int, int>>> graph;        // 原图：从u到v的边
    vector<vector<pair<int, int>>> graph_rvs; // 反图：从v到u的边
    string ans;//最终k短路输出
    vector<vector<int>>all_paths;//存储1-k短路
    //对于pair的hash，用于map
    struct PairHash {
        size_t operator()(const pair<int, int>& p) const {
            return hash<int>()(p.first) ^ hash<int>()(p.second);
        }
    };
    unordered_map<pair<int,int>,vector<vector<int>>,PairHash>all_paths_map;//存储多源多目标K短路径
};
struct Tuple {
    int current;             // 当前所在节点编号
    int dis_from_org;        // 从起点到当前节点的总代价（路径长度）
    vector<int> path;        // 记录当前路径上的节点序列
    KSP* ksp;

    Tuple(KSP* ksp_,const int c, const int d, const vector<int>& p) :current(c), dis_from_org(d), path(p), ksp(ksp_) {}
    bool operator<(const Tuple& other) const {
        // f = g + h，是A*算法中的评估函数
        const int f = dis_from_org + ksp->h[current];
        if (const int other_f = other.dis_from_org + ksp->h[other.current]; f != other_f) {
            return f > other_f; // f小的优先，因此f大的在优先队列中靠后
        }
        // 如果f值相同，按照路径字典序比较
        const size_t min_len = min(path.size(), other.path.size());
        for (size_t i = 0; i < min_len; ++i) {
            if (path[i] != other.path[i]) {
                return path[i] > other.path[i]; // 字典序小的优先
            }
        }
        return path.size() > other.path.size(); // 如果前缀相同，短的优先
    }
};

#endif //SOLVE_H
