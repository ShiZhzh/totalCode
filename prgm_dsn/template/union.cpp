#include<bits/stdc++.h>
using namespace std;
//并查集类
class Union {
    vector<int> parent;//父节点
    vector<int> rank;//秩
    int unconnected=0;//未连接的节点数，等于连通分支数

public:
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
     * @return 当前连通分支数
     */
    int unite(const int x, const int y) {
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
        return unconnected;
    }
    //x y是否在一个连通分支
    bool connected(const int x, const int y) {
        return find(x) == find(y);
    }
};
