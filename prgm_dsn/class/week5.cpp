#include<bits/stdc++.h>
using namespace std;
long long int q_pow(int a,int b,const int p) {
    long long int res=1;
    for (;b;b>>=1,a=a*a%p) {
        if(b&1) res=res*a%p;
    }
    return res;
}
int main() {
    const int a=6;const int b=3;
    cout<<"6&3: "<<(a&b)<<endl;
    cout<<"6|3: "<<(b|a)<<endl;
    cout<<"6^3: "<<(a^b)<<endl;
    cout<<"~6: "<<~a<<endl;
    cout<<"6<<: "<<(a<<1)<<endl;

    cout<<q_pow(a,b,INT32_MAX)<<endl;
    return 0;
}