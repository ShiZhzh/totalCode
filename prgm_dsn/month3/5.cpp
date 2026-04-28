#include<bits/stdc++.h>
using namespace std;

int main() {
    int h,w;cin>>h>>w;
    vector<std::vector<std::vector<int>>> pic(h,vector<vector<int>>(w,vector<int>(3)));
    // int pic[h][w][3];
    for(int i=0;i<h;i++) {
        for(int j=0;j<w;j++) {
            for (int k=0;k<3;k++) {
                cin>>pic[i][j][k];
            }
        }
    }
    int need=0;
    for(int i=0;i<h;i++) {
        for(int j=0;j<w;j++) {
            int r,g,b;
            cin>>r>>g>>b;
            if (r!=pic[i][j][0]||g!=pic[i][j][1]||b!=pic[i][j][2]) {
                need++;
            }
        }
    }
    cout<<h*w*24-need*48<<endl;
    return 0;
}