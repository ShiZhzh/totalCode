#include <bits/stdc++.h>
using namespace std;
int main() {
    int q;
    cin >> q;
    vector<pair<long long int, long long int>> qy;
    for (int i = 0; i < q; i++) {
        long long int a,b;
        cin >> a >> b;
        qy.emplace_back(a,b);
    }
    for (int i = 0; i < q; i++) {
        vector<pair<int, int>> ans;
        for (int num=2;num*num<=qy[i].first;num++) {
            int sq=0;
            while (qy[i].first%num == 0&&num!=1) {
                qy[i].first/=num;
                sq++;
            }
            if (sq>=qy[i].second) ans.emplace_back(num,sq);
        }
        long long int out=1;
        for (const auto &[fst, snd] : ans) {
            out*=static_cast<int>(pow(fst,snd));
        }
        cout << out << endl;
    }
}