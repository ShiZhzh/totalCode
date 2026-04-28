#include <bits/stdc++.h>
using namespace std;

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

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    cin >> n >> m;
    BIT<long long int> bit(n);
    for (int i = 1; i <= n; i++) {
        int amt;
        cin >> amt;
        bit.add(i, amt);
    }
    for (int i = 0; i < m; i++) {
        int op, b, c;
        cin >> op >> b >> c;
        if (op == 1) {
            bit.add(b, c);
        } else {
            cout << bit.query(b, c) <<endl;
        }
    }
    return 0;
}
