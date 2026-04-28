#include<bits/stdc++.h>
using namespace std;
int main() {
    int n;
    cin>>n;
    vector<int> v(n);
    priority_queue<pair<int,int>> pq;
    for (int i=0;i<n;i++) {
        cin>>v[i];
        pq.emplace(v[i],i);
    }
    const int max_v=pq.top().first;
    int max_a=0;
    while (pq.top().first==max_v&&!pq.empty()) {
        const int max=pq.top().second;
        int l=max-1;int r=max+1;
        while (v[l]==v[max]&&l>=0) {
            l--;
            pq.pop();
        }
        while (v[r]==v[max]&&r<n) {
            r++;
            pq.pop();
        }
        if (r-l-1>max_a) {
            max_a=r-l-1;
        }
        pq.pop();
    }
    cout<<max_v<<" "<<max_a<<endl;
    return 0;
}