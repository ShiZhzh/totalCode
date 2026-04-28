#include<bits/stdc++.h>
#define ll long long int
using namespace std;
int main() {
    int n,v;
    cin>>n>>v;
    vector<int>w(n+1);
    vector<int>c(n+1);
    vector<vector<int>>group_(n+1);
    int k_;int numGroup=0;
    for(int i=1;i<=n;i++) {
        cin >> w[i] >> c[i] >> k_;
        if (k_ >= group_.size()) {
            group_.resize(k_ + 1);
        }
        group_[k_].push_back(i);
    }
    vector<vector<int>>group(1);
    for (const auto& i:group_) {
        if (!i.empty()) {
            group.push_back(i);
        }
    }
    numGroup=static_cast<int>(group.size());
    vector<vector<ll>>f(numGroup+1,vector<ll>(v+1,0));
    for (int i = 1; i <= numGroup;i++){
        for (int j = 1; j <= v; j++){
            f[i][j] = f[i - 1][j];
            for (const int k : group[i]){
                if (j - w[k] >= 0) f[i][j] = max(f[i][j], f[i - 1][j - w[k]] + c[k]);
            }
        }
    }
    cout<<f[numGroup][v]<<endl;
    return 0;
}