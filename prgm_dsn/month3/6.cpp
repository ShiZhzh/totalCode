#include<bits/stdc++.h>
using namespace std;
int main() {
    int n;
    cin>>n;
    vector<int> a(n);
    vector<int>cnt(200002,0);
    set<int> s;int ans=0;
    for(int i=0;i<n;i++) {
        cin >> a[i];
        cnt[a[i]]++;
        if(cnt[a[i]]>1) s.insert(a[i]);
    }
    for (int i=0;i<n;i++) {
        if (!s.empty()) {
            cnt[a[i]]--;
            if (cnt[a[i]]<=1) {
                s.erase(a[i]);
            }
            ans++;
        }
        else break;
    }
    cout<<ans<<endl;
    return 0;
}