#include<bits/stdc++.h>
using namespace std;

int main() {
    int r,y,g;
    cin>>r>>y>>g;
    int n;
    cin>>n;
    int t=0;
    for(int i=0;i<n;i++) {
        int type,time;
        cin>>type>>time;
        switch(type) {
        case 0:
            t+=time;break;
        case 1:
            t+=time;break;
        case 2:
            t+=time;
            t+=r;break;
        case 3:break;
        default:
            break;
        }
    }
    cout<<t<<endl;
    return 0;
}