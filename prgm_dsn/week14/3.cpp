#include<bits/stdc++.h>
using namespace std;
using ll = long long;
// 矩阵乘法
vector<vector<ll>> mul(const vector<vector<ll>>& a, const vector<vector<ll>>& b, const ll p) {
    const int n = a.size();
    vector<vector<ll>> res(n, vector<ll>(n, 0));
    for (int i = 0; i < n; i++) {
        for (int j = 0; j < n; j++) {
            for (int k = 0; k < n; k++) {
                res[i][j] = (res[i][j] + a[i][k] * b[k][j]) % p;
            }
        }
    }
    return res;
}
// 矩阵快速幂
vector<vector<ll>> matPow(vector<vector<ll>> base, ll exp, ll p) {
    const int n = base.size();
    vector<vector<ll>> res(n, vector<ll>(n, 0));
    for (int i = 0; i < n; i++) res[i][i] = 1; // 单位矩阵
    while (exp) {
        if (exp % 2) res = mul(res, base, p);
        base = mul(base, base, p);
        exp /= 2;
    }
    return res;
}
// 计算斐波那契数列的第 n 项模 p
ll fibonacci(const ll n, const ll p) {
    if (n == 1 || n == 2) return 1 % p;
    const vector<vector<ll>> res = matPow({{1, 1}, {1, 0}}, n - 2, p);
    return (res[0][0] + res[0][1]) % p;
}
int main() {
    int T;
    cin >> T;
    while (T--) {
        ll n, p;
        cin >> n >> p;
        cout << fibonacci(n, p) << endl;
    }
    return 0;
}
