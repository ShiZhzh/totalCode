#include<bits/stdc++.h>
using namespace std;
int main() {
    int n;
    cin>>n;
    vector<char> s(n+1,'\0');
    s[1]='0';s[2]='1';
    for (int i=2;i<n;i*=2) {
        for (int j=i+1;j<=i*2&&j<=n;j++) {
            s[j-i]=='0'?s[j]='1':s[j]='0';
        }
    }
    string t;int cnt=0;
    cin>>t;
    for (int i=1;i<=n;i++) {
        if (t[0]==s[i]) {
            int i_=i;bool eq=true;
            for (const char &c:t) {
                if (s[i_]!=c) {
                    eq=false;
                    break;
                }
                i_++;
            }
            if (eq)cnt++;
        }
    }
    cout<<cnt<<endl;
    return 0;
}