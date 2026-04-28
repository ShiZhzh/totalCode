#include<bits/stdc++.h>
using namespace std;
int main() {
    int n;
    cin>>n;
    vector<int> cnt(1000001,0);//差分还原数组
    vector<int> diff(1000001,0);//差分数组
    //将区间存入差分数组
    for(int i=0;i<2*n;i++) {
        int x,y;
        cin>>x>>y;
        diff[x]++;
        diff[y]--;
    }
    int time=0;//见面次数
    for(int i=1;i<=1000001;i++) {
        cnt[i]=cnt[i-1]+diff[i];//将差分数组还原
        //见面意味着区间重合，区间重合出现两次
        if (cnt[i]==2) {
            time++;
        }
    }
    cout<<time<<endl;
    return 0;
}