#include <bits/stdc++.h>
using namespace std;
typedef long long ll;

const int N = 2000010;
ll n;
ll a[N], s[N];
vector<ll> memories;

struct node {
    ll tim, use;
    node(ll a, ll b) : tim(a), use(b) {}
    bool operator < (const node& A) const {
        return tim < A.tim || (tim == A.tim && use < A.use);
    }
};

inline ll lb(ll x) { return x & -x; }
inline void upd(ll x, ll v) { for (; x < N; x += lb(x)) s[x] += v; }
inline ll ask(ll x) {
    ll res = 0;
    for (; x > 0; x -= lb(x)) res += s[x];
    return res;
}

int main() {
    scanf("%lld", &n);
    vector<node> g;
    for (ll i = 0; i < n; i++) {
        ll b, c;
        scanf("%lld%lld", &b, &c);
        g.emplace_back(b, c);
        memories.push_back(c);
    }

    // 离散化 memory
    sort(memories.begin(), memories.end());
    memories.erase(unique(memories.begin(), memories.end()), memories.end());

    auto get_id = [&](ll mem) {
        int l = 0, r = memories.size() - 1, ans = memories.size();
        while (l <= r) {
            int m = (l + r) / 2;
            if (memories[m] >= mem) ans = m, r = m - 1;
            else l = m + 1;
        }
        return ans + 1;
    };

    sort(g.begin(), g.end());

    for (int i = 0; i < n; i++) {
        int id = get_id(g[i].use);
        a[ask(id)]++;
        upd(id, 1);
    }

    for (int i = 0; i < n; i++) printf("%lld\n", a[i]);

    return 0;
}
