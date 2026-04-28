#include "solve.h"
void KSP::init(istream& in) {
    ans.clear();all_paths.clear();
    in >> n >> m >> k >> a >> b;
    graph.clear();graph_rvs.clear();h.clear();
    graph.resize(n+1);
    graph_rvs.resize(n+1);
    for (int i = 0; i < m; ++i) {
        int u, v, l;
        in >> u >> v >> l;
        graph[u].emplace_back(v, l);
        graph_rvs[v].emplace_back(u, l);
    }
    h.resize(n + 1, INT_MAX);
}
/**
 * 从 b_ 点开始进行dijkstra
 * @param b_ 起点
 */
void KSP::dijkstra(const int b_) {
    priority_queue<pair<int, int>, vector<pair<int, int>>, greater<>> pq;
    h[b_] = 0;
    pq.emplace(0, b_);
    while (!pq.empty()) {
        auto [dist, u] = pq.top();
        pq.pop();
        if (dist > h[u]) continue;
        for (auto& [v, l] : graph_rvs[u]) {
            if (h[v] > dist + l) {
                h[v] = dist + l;
                pq.emplace(h[v], v);
            }
        }
    }
}
/**
 * O(kE(log(kE) + V))
 * @param a_ 起点
 * @param b_ 终点
 */
void KSP::a_star(const int a_,const int b_) {
    priority_queue<Tuple> heap;
    vector init_path = {a_};
    heap.emplace(this,a_, 0, init_path);

    int cnt = 0; // 记录找到的路径数量

    while (!heap.empty()) {
        auto tpl = heap.top();
        heap.pop();
        // 找到一条可行路径（到达终点）
        if (tpl.current == b_) {
            cnt++;all_paths.emplace_back(tpl.path);
            if (cnt == k) {
                // 找到第k短路径,存储在答案
                for (size_t i = 0; i < tpl.path.size();i++) {
                    if (i > 0) ans.push_back('-') ;
                    ans+=to_string(tpl.path[i]);
                }
                return;
            }
            continue;
        }
        // 枚举当前点出发的所有边，扩展新状态
        for (const auto&[fst, snd] : graph[tpl.current]) {
            int v = fst;  // 目标点
            const int weight = snd; // 边权
            // 如果路径中已经包含该点，跳过（防止环）
            bool found = false;
            for (const int node : tpl.path) {
                if (node == v) {
                    found = true;
                    break;
                }
            }
            if (found) continue;
            // 如果该点无法到终点，跳过
            if (h[v] == INT_MAX) continue;
            // 构造新路径并加入队列
            vector<int> new_path = tpl.path;
            new_path.push_back(v);
            heap.emplace(this,v, tpl.dis_from_org + weight, new_path);
        }
    }
}
void KSP::solve() {
    dijkstra(b);
    if (h[a] == INT_MAX) {//无路径
        cout << "No" << endl;
        return ;
    }
    a_star(a,b);
    if (ans.empty()) {
        cout << "No" << endl;
        return;
    }
    cout << ans << endl;
}

/**
 * 对前 k 条路径进行分析：统计节点频率和常见路径段
 */
void KSP::analyze_paths() const {
    // 统计节点和边的频次
    unordered_map<int, int> node_freq;
    unordered_map<string, int> edge_freq;
    for (const auto& path : all_paths) {
        if (path.empty()) continue; // 跳过空路径
        // 统计节点频次
        for (int node : path) {
            node_freq[node]++;
        }
        // 统计边频次（相邻节点对）
        for (size_t i = 0; i < path.size() - 1; ++i) {
            const int u = path[i];
            const int v = path[i + 1];
            string edge = to_string(u) + "-" + to_string(v);
            edge_freq[edge]++;
        }
    }
    // 按频次从高到低排序（节点和边分别处理）
    vector<pair<int, int>> sorted_node_freq(node_freq.begin(), node_freq.end());
    vector<pair<string, int>> sorted_edge_freq(edge_freq.begin(), edge_freq.end());
    // 节点排序规则：频次降序，节点编号升序（频次相同时）
    ranges::sort(sorted_node_freq,
                 [](const auto& a, const auto& b) {
                     if (a.second != b.second) return a.second > b.second;
                     return a.first < b.first; // 频次相同，节点小的优先
                 });
    // 边排序规则：频次降序，边字典序升序（频次相同时）
    ranges::sort(sorted_edge_freq,
                 [](const auto& a, const auto& b) {
                     if (a.second != b.second) return a.second > b.second;
                     return a.first < b.first; // 频次相同，边字典序小的优先
                 });
    // 输出节点频次
    cout << "=== 节点访问频次统计 ===" << endl;
    for (const auto& [node, freq] : sorted_node_freq) {
        cout << "节点 " << node << ": " << freq << " 次" << endl;
    }
    cout << endl;
    // 输出高频路径子段（频次≥1，可调整阈值）
    cout << "=== 高频路径子段（出现≥1次） ===" << endl;
    for (const auto& [seg, freq] : sorted_edge_freq) {
        cout << "子段 " << seg << ": " << freq << " 次" << endl;
    }
}
/**
 * 分析第 k 条路径与最短路径的总代价差距是否可接受
 */
bool KSP::is_viable() {
    if (all_paths.size() < 2) return false;
    // 计算一条路径的总代价
    auto get_cost = [&](const vector<int>& path) {
        int total = 0;
        for (int i = 0; i + 1 < path.size(); ++i) {
            for (auto& [v, w] : graph[path[i]]) {
                if (v == path[i+1]) {
                    total += w;
                    break;
                }
            }
        }
        return total;
    };
    const int cost_1 = get_cost(all_paths[0]);
    const int cost_k = get_cost(all_paths.back());
    cout <<endl<< "最短路代价: " << cost_1 << ", k短路代价: " << cost_k << endl;
    cout << "差别比例: " << ((cost_k - cost_1) * 100.0 / cost_1) << "%"<<endl;
    // 判断是否可接受：例如相差不超过20%
    return (cost_k - cost_1) <= 0.2 * cost_1;
}
void KSP::solve_lot(istream &in) {
    in >> n >> m >> k >> a;
    //此时 a 为 源-目标 数
    graph.clear();graph_rvs.clear();h.clear();
    graph.resize(n+1);
    graph_rvs.resize(n+1);
    for (int i = 0; i < m; ++i) {
        int u, v, l;
        in >> u >> v >> l;
        graph[u].emplace_back(v, l);
        graph_rvs[v].emplace_back(u, l);
    }
    for (int i = 0; i < a; i++) {
        h.clear();h.resize(n+1, INT_MAX);ans.clear();all_paths.clear();
        int u,v;
        in >> u >> v;
        dijkstra(v);
        a_star(u,v);
        cout<<ans<<endl;
        all_paths_map[{u,v}]=all_paths;
    }
}
