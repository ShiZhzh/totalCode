#include <bits/stdc++.h>
using namespace std;

int main() {
    int n;
    cin >> n;
    vector<int> v(n);
    vector<long long> sum(n + 1), sum_p(n + 1);

    long long part = 0;
    for (int i = 0; i < n; ++i) {
        cin >> v[i];
        sum[i + 1] = sum[i] + v[i];
        part += v[i] * (v[i] + 1) / 2;
        sum_p[i + 1] = sum_p[i] +  v[i] * sum[i];
    }
    long long l_sum = 0;
    long long l_sum_p = 0;
    long long min_cost = LLONG_MAX;
    for (int f = n; f >= 0; --f) {
        long long l = sum_p[f];
        long long r = l_sum_p - l_sum * sum[f];
        long long cost = part + l + r;
        min_cost = min(min_cost, cost);
        if (f > 0) {
            l_sum += v[f - 1];
            l_sum_p += v[f - 1] * sum[f - 1];
        }
    }
    cout << min_cost << endl;
    return 0;
}
