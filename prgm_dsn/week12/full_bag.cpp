#include<bits/stdc++.h>
using namespace std;
int main() {
    int n,v;
    cin>>n>>v;
    vector<int>w(n+1);
    vector<int>c(n+1);
    for (int i=1;i<=n;i++) {
        cin>>w[i]>>c[i];
    }
    vector<int>f(v+1,0);
    for (int i=1;i<=n;i++) {
        for (int j=1;j<=v;j++) {
            if (j>=w[i]) {
                f[j]=max(f[j],f[j-w[i]]+c[i]);
            }
        }
    }
    cout<<f[v]<<endl;
    return 0;
}