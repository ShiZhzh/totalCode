#include<bits/stdc++.h>
#define ll long long
using namespace std;

int main() {
    int n,m;
    cin>>n>>m;
    for (int i=0;i<m;i++) {
        int x,y;string s;
        cin>>x>>y>>s;
        for (const char &c:s) {
            if (c=='f') {
                y=y+1>n?y:y+1;
            }
            if (c=='b') {
                y=y-1<1?y:y-1;
            }
            if (c=='l') {
                x=x-1<1?x:x-1;
            }
            if (c=='r') {
                x=x+1>n?x:x+1;
            }
        }
        cout<<x<<" "<<y<<endl;
    }
    return 0;
}