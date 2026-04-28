#include<bits/stdc++.h>
using namespace std;
bool isSame(const char &a, const char& b) {
    if (a>='A'&&a<='Z')return b>='A'&&b<='Z';
    if (a>='0'&&a<='9')return b>='0'&&b<='9';
    if (a>='a'&&a<='z')return b>='a'&&b<='z';
    return false;
}
int main() {
    string s;
    cin>>s;
    int ans=0;
    char past='\0';
    for (const char &c : s) {
        if (!isSame(c,past)) {
            ans++;
        }
        past=c;
    }
    cout<<(s.size()<6?0:ans)<<endl;
    return 0;
}