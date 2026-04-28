#include<bits/stdc++.h>
using namespace std;
enum Type{Red,Black};
Type judge(const int n, const int k) {
    if (n==1)return Red;
    if (n==2&&k==1)return Red;
    if (n==2&&k==2)return Black;
    int idx=pow(2,n-1)+k-1;
    int reverseTimes=0;
    while (idx!=1) {
        if (idx%2!=0)reverseTimes++;
        idx=idx/2;
    }
    if (reverseTimes%2==1)return Black;
    else return Red;
}
int main() {
    int n;
    cin>>n;
    for (int i=1;i<=n;i++) {
        int ni,ki;
        cin>>ni>>ki;
        if (judge(ni,ki)==Red)cout<<"RED"<<endl;
        else cout<<"BLACK"<<endl;
    }
    return 0;
}