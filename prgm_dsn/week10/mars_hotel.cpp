#include <bits/stdc++.h>
using namespace std;
#define ll long long int
int M;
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

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    ll p;
    cin >> M >> p;
    SegmentTree seg(M);
    ll qry = 0;
    for (int i = 0; i < M; i++) {
        string s;
        cin >> s;
        if (s == "Q") {
            ll len;
            cin >> len;
            // 查询前L个菜的最大美味度
            qry = seg.query_max(seg.size - len, seg.size - 1);
            cout << qry << endl;
        } else {
            ll value;
            cin >> value;
            value = (value + qry) % p; // 按规则计算美味度
            seg.add(seg.size, value);  // 新菜加入
            seg.size++;
        }
    }
    return 0;
}