#include<bits/stdc++.h>
#define ll /*__int128*/unsigned long long
using namespace std;
// istream& operator>>(std::istream& is, __int128& value) {
//     std::string str;
//     is >> str;
//     value = 0;
//     bool negative = false;
//     size_t i = 0;
//     if (str[0] == '-') {
//         negative = true;
//         i = 1;
//     }
//     for (; i < str.size(); ++i) {
//         if (!isdigit(str[i])) {
//             is.setstate(ios::failbit);
//             return is;
//         }
//         value = value * 10 + (str[i] - '0');
//     }
//     if (negative) {
//         value = -value;
//     }
//     return is;
// }
// ostream& operator<<(std::ostream& os, __int128 value) {
//     if (value == 0) {
//         return os << '0';
//     }
//     if (bool negative = (value < 0)) {
//         os << '-';
//         value = -value;
//     }
//     string str;
//     while (value > 0) {
//         str.push_back('0' + (value % 10));
//         value /= 10;
//     }
//     reverse(str.begin(), str.end());
//     return os << str;
// }
int main() {
    int n;cin>>n;
    ll h,x;cin>>h>>x;
    vector<ll>y(n+1);
    for(int i=1;i<=n;i++) {
        cin>>y[i];
    }
    bool success=true;
    int cnt=0;
    for(int i=1;i<=n;i++) {
        ll cost;
        if (y[i]>x) cost=y[i]-x;
        else cost=0;
        if (h>cost) {
            h-=cost;
            x=max(x,y[i]);
            cnt++;
        }
        else {
            success=false;
            break;
        }
    }
    if (success) {
        cout<<"YES"<<endl;
        cout<<h;
    }
    else {
        cout<<"NO"<<endl;
        cout<<cnt;
    }
    return 0;
}