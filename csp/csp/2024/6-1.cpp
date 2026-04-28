#include<bits/stdc++.h>
using namespace std;
void work() {
    int n,m,p,q;
    cin >> n >> m >> p >> q;
    const auto a=new int[max(n*m,p*q)];
    for (int i = 0; i < n * m; i++) cin >> a[i];
    for (int i = 0; i < p * q; i++) cout << a[i] << " \n"[i % q == q - 1];
    delete[] a;
}
int main() {
    work();
    return 0;
}