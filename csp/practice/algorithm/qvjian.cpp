#include<bits/stdc++.h>
using namespace std;

int main() {
    vector<pair<int, int>> v;
    int n;
    cin>>n;
    for(int i=0;i<n;i++) {
        int x,y;
        cin>>x>>y;
        v.emplace_back(x,y);
    }
    ranges::sort(v);

}