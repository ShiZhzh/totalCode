#include<bits/stdc++.h>
using namespace std;
int quick_mul(int b,int n) {
    int rst=1;
    while (n) {
        if(n&1)rst*=b;
        b*=b;
        n/=2;
    }
    return rst;
}
int main() {
    int a,b;
    cin>>a>>b;
    cout<<quick_mul(a,b);
    return 0;
}