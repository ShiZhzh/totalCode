#include <iostream>
#include <vector>
using namespace std;

class SegmentTree {
private:
    vector<int> tree;  // 线段树的节点值
    vector<int> lazy;  // 懒标记
    int n;

    // 构建线段树
    void build(vector<int>& arr, int node, int start, int end) {
        if (start == end) {
            // 叶子节点
            tree[node] = arr[start];
        } else {
            int mid = (start + end) / 2;
            int left_node = 2 * node + 1;
            int right_node = 2 * node + 2;
            build(arr, left_node, start, mid);
            build(arr, right_node, mid + 1, end);
            tree[node] = tree[left_node] + tree[right_node];
        }
    }

    // 处理懒标记
    void pushDown(int node, int start, int end) {
        if (lazy[node] != 0) {
            int left_node = 2 * node + 1;
            int right_node = 2 * node + 2;
            int mid = (start + end) / 2;

            // 更新当前节点的子节点
            lazy[left_node] += lazy[node];
            lazy[right_node] += lazy[node];
            tree[left_node] += (mid - start + 1) * lazy[node];
            tree[right_node] += (end - mid) * lazy[node];

            // 清除当前节点的懒标记
            lazy[node] = 0;
        }
    }

    // 区间更新
    void updateRange(int node, int start, int end, int l, int r, int val) {
        if (start > r || end < l) {
            // 当前区间完全不在更新区间内
            return;
        }
        if (start >= l && end <= r) {
            // 当前区间完全在更新区间内
            tree[node] += (end - start + 1) * val;
            lazy[node] += val;
            return;
        }
        pushDown(node, start, end);
        int mid = (start + end) / 2;
        int left_node = 2 * node + 1;
        int right_node = 2 * node + 2;
        updateRange(left_node, start, mid, l, r, val);
        updateRange(right_node, mid + 1, end, l, r, val);
        tree[node] = tree[left_node] + tree[right_node];
    }

    // 区间查询
    int queryRange(int node, int start, int end, int l, int r) {
        if (start > r || end < l) {
            // 当前区间完全不在查询区间内
            return 0;
        }
        if (start >= l && end <= r) {
            // 当前区间完全在查询区间内
            return tree[node];
        }
        pushDown(node, start, end);
        int mid = (start + end) / 2;
        int left_node = 2 * node + 1;
        int right_node = 2 * node + 2;
        return queryRange(left_node, start, mid, l, r) + queryRange(right_node, mid + 1, end, l, r);
    }

public:
    SegmentTree(vector<int>& arr) {
        n = arr.size();
        tree.resize(4 * n, 0);
        lazy.resize(4 * n, 0);
        build(arr, 0, 0, n - 1);
    }

    // 对外暴露的区间更新接口
    void update(int l, int r, int val) {
        updateRange(0, 0, n - 1, l, r, val);
    }

    // 对外暴露的区间查询接口
    int query(int l, int r) {
        return queryRange(0, 0, n - 1, l, r);
    }
};

int main() {
    vector<int> arr = {1, 3, 5, 7, 9, 11};
    SegmentTree segTree(arr);

    // 查询区间和
    cout << "区间[1, 3]的和: " << segTree.query(1, 3) << endl;

    // 更新区间
    segTree.update(1, 3, 2);
    cout << "更新后区间[1, 3]的和: " << segTree.query(1, 3) << endl;

    return 0;
}