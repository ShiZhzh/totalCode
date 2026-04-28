#include<bits/stdc++.h>
#define ll long long int
int M;
using namespace std;
//线段树
struct SegmentTree {
#define ls (i << 1)
#define rs (i << 1 | 1)
#define mid ((l + r) >> 1)
    vector<ll> sum;//区间和
    vector<ll> mx; // 区间最大值
    int size;//当前有效值数量
    explicit SegmentTree(const int n = M) {
        sum.resize(n << 2, 0);
        mx.resize(n << 2, 0);
        size = 1; //初始为1，表示第一个菜品下标为1
    }
    // 单点加法，同时维护最大值
    void add(const int p, const ll k, const int i = 1, const int l = 1, int r = -1) {
        if (r == -1) r = M;
        sum[i] += k;
        if (l == r) {
            mx[i] += k;//设置单点值
            return;
        }
        if (p <= mid) add(p, k, ls, l, mid);
        else add(p, k, rs, mid + 1, r);
        mx[i] = max(mx[ls], mx[rs]);//维护最大值是左右区间内的最大值
    }
    // 区间最大值查询，递归分治
    ll query_max(const int L, const int R, const int i = 1, const int l = 1, int r = -1) {
        if (r == -1) r = M;
        if (L > R) return LLONG_MIN; // 无效区间
        if (L <= l && r <= R) return mx[i]; // 完全覆盖
        if (l > R || r < L) return LLONG_MIN; // 无交集
        if (R <= mid)
            return query_max(L, R, ls, l, mid); // 只在左区间
        if (L > mid)
            return query_max(L, R, rs, mid + 1, r); // 只在右区间
        // 跨区间，取左右最大
        return max(
            query_max(L, R, ls, l, mid),
            query_max(L, R, rs, mid + 1, r)
        );
    }
};
//树状数组
template <class T>
class BIT {
    vector<T> tree;
    int size;

public:
    explicit BIT(const int n) : tree(n + 1, 0), size(n) {}
    // 单点加
    void add(int i, T amt) {
        while (i <= size) {
            tree[i] += amt;
            i += i & -i;
        }
    }
    // 前缀和查询
    [[nodiscard]] T query(int i) const {
        T sum = 0;
        while (i > 0) {
            sum += tree[i];
            i -= i & -i;
        }
        return sum;
    }
    // 区间和查询
    [[nodiscard]] T query(const int l, const int r) const {
        return query(r) - query(l - 1);
    }
    // 单点赋值
    void set(const int i, T value) {
        T current = get(i);
        add(i, value - current);
    }
    // 单点查询
    [[nodiscard]] T get(const int i) const {
        return query(i) - query(i - 1);
    }
};

//懒标记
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

