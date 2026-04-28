#include<bits/stdc++.h>
using namespace std;
int main() {
    int n;
    cin>>n;
    int l=0;
    int now;
    for(int i=0;i<n;i++) {
        int r = now;
        cin>>now;
        if (i==0) {
            l=now;
            continue;
        }
        if (i==1) {
            cout<<(l+now)/2<<" ";
            r=now;
            continue;
        }
        cout<<(l+r+now)/3<<" ";
        if (i==n-1) {
            cout<<(r+now)/2<<endl;
        }
        l=r;
    }
    return 0;
}