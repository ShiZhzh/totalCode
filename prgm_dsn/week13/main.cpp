#include <iostream>
using namespace std;
int main() {
    int a=0;
    int n;cin>>n;
    for (int s = 0; s < (1 << n); ++s)
        for (int t = s; ; t = (t - 1) & s) {
            a++;
            if (t == 0) break;
        }
    cout<<a<<endl;
    return 0;
}