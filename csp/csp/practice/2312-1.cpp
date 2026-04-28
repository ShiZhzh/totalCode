#include <bits/stdc++.h>
using namespace std;
int main() {
    int m,n;
    cin>>n>>m;
    vector v(n,vector<int>(m));
    for(int i=0;i<n;i++) {
        for(int j=0;j<m;j++) {
            cin>>v[i][j];
        }
    }
    int id=0;
    for (int k=0;k<n;k++) {
        id=0;bool find=false;
        for (int i=0;i<n&&!find;i++) {
            if (i==k)continue;
            for (int j=0;j<m;j++) {
                if (v[i][j]<=v[k][j])break;
                if (v[i][j]>v[k][j]&&j==m-1) {
                    id=i;
                    find=true;
                }
            }
        }
        cout<<(!find?0:id+1)<<endl;
    }
    return 0;
}