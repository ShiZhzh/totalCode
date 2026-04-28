#include<bits/stdc++.h>
#define p 998244353
using namespace std;
using ll=unsigned long long;
// 快速幂计算 (a^b) % mod
ll fastPow(ll a, ll b, const ll mod) {
    ll res = 1;
    while (b > 0) {
        if (b % 2 == 1) res = res * a % mod;
        a = a * a % mod;
        b /= 2;
    }
    return res;
}
int main() {
    int T;
    cin>>T;
    while(T--) {
        ll n;
        cin>>n;
        // 计算 3^n % p
        const ll power3 = fastPow(3, n, p);
        const ll result =(power3/4) % p + 1;
        cout << result << endl;
    }
    return 0;
}