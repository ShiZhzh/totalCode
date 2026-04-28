#include <bits/stdc++.h>

using namespace std;

int main(){
//    vector <int> x(200001, 0);
    set <int> x;
    int m, q;
    cin >> m >> q;
    for(int i = 0; i < q; i ++){
        string cmd;
        int p, l, r;
        cin >> cmd;
        if(cmd == "M"){
            cin >> p;
            x.emplace(p);
        }
        if (cmd == "C"){
            cin >> l >> r;
            int cnt = 0;
            vector <int> t;

            auto it = x.lower_bound(l);
            for (auto j = it; j != x.end(); ++ j){
                if (*j > r) break;
                t.emplace_back(*j);
                cnt += 1;
            }
//            for(auto d: x){
//                if (l <= d && d <= r){
//                    cnt += 1;
//                    t.emplace_back(d);
//                }
//            }
            for (auto d: t) x.erase(d);
            cout << cnt << "\n";
        }
    }
}