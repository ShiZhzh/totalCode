#include<bits/stdc++.h>
using namespace std;
bool has_seven(int num) {
    while (num > 0) {
        if ((num%10)%7==0&&num%10>0) {
            return true;
        }
        num/=10;
    }
    return false;
}
int main() {
    int n,m;
    cin>>n>>m;
    vector<int> times(n,0);
    int p=0;
    for(int i=1;i<=m;i++) {
        if (i%7==0||has_seven(i)) {
            times[p]++;
        }
        p=(p+1)%n;
    }
    for (const auto &i:times) {
        cout<<i<<" ";
    }
    cout<<endl;
    return 0;
}