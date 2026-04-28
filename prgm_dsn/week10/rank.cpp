#include <bits/stdc++.h>
using namespace std;
#define ll long long int
template <class T>
class BIT {
    vector<T> tree; // 树状数组，tree[i] 记录以 i 为结尾的区间和
    ll size;        // 树状数组的大小
public:
    explicit BIT(const ll n) : tree(n + 1, 0), size(n) {}
    // 构造函数，初始化树状数组，长度为 n+1（下标从1开始）

    void add(ll i, T amt) {
        // 单点加操作：将第 i 个位置增加 amt
        while (i <= size) {
            tree[i] += amt; // 累加到当前位置
            i += i & -i;    // 跳到子节点
        }
    }
    [[nodiscard]] T query(ll i) const {
        // 查询前缀和：返回 [1, i] 的区间和
        T sum = 0;
        while (i > 0) {
            sum += tree[i]; // 累加当前节点的值
            i -= i & -i;    // 跳到父节点
        }
        return sum;
    }
};
int main() {
    ll n;
    scanf("%lld", &n);//cin解除同步后竟然超时
    vector<int> score(n, 0);//记录分数
    vector<pair<ll, ll>> prg(n);//记录程序：[用时,内存]
    ll max_mem = 0;//最大内存，用来规定树状数组大小
    for (ll i = 0; i < n; i++) {
        ll time, memory;
        scanf("%lld %lld", &time, &memory);
        prg[i] = {time, memory+1};
        max_mem = max(max_mem, memory+1);
    }
    sort(prg.begin(), prg.end());//先对一个因素排序
    BIT<ll> mem(max_mem);
    //对内存使用树状数组记录前面个数来得到排名
    for (ll i = 0; i < n; i++) {
        score[mem.query(prg[i].second)]++;
        mem.add(prg[i].second, 1);
    }
    for (ll i = 0; i < n; i++) {
        cout << score[i] << '\n';
    }
    return 0;
}