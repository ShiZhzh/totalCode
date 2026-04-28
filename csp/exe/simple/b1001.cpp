#include<bits/stdc++.h>
using namespace std;
void cut(int& n) {
    if ((n&1)==1) {
        n=3*n+1;
        n=n/2;
    }
    else {
        n=n/2;
    }
}
int main() {
    int n;
    cin>>n;
    int times=0;
    while (n!=1) {
        cut(n);
        times++;
    }
    cout<<times<<endl;
    return 0;
}