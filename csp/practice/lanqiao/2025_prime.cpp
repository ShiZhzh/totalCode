#include<bits/stdc++.h>
using namespace std;
vector<int>prime={2};
bool judge(const int num) {
    for (int i=0;prime[i]<num&&i<prime.size();i++) {
        if (num%prime[i]==0) return false;
    }
    return true;
}
int main() {
    int base=3;
    while (prime.size()<2025) {
        if (judge(base))prime.push_back(base);
        base+=2;
    }
    cout<<prime[2024]<<endl;
    return 0;
}