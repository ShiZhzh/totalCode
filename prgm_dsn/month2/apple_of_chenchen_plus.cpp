#include<bits/stdc++.h>
using namespace std;
int n;int sum=0;vector<int> values;
void dfs(const int i, const int s,int& amt) {
    if (s>sum) return;
    if (i==n) {
        if (s==sum)amt++;
        return;
    }
    dfs(i+1,s,amt);
    dfs(i+1,s+values[i],amt);
}
int main() {
    cin>>n;
    values.resize(n);
    for(int i=0;i<n;i++) {
        cin>>values[i];
        sum+=values[i];
    }
    if (sum%2==1) {
        cout<<0<<endl;
        return 0;
    }
    sum/=2;
    int amt=0;
    dfs(0,0,amt);
    cout<<amt<<endl;
    return 0;
}