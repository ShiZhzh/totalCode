#include<bits/stdc++.h>
using namespace std;
int main(){
    int n;int ans=0;
    cin>>n;
    vector<int>ele(n+1);
    set<int>now;
    for(int i=0;i<n;i++){
        cin>>ele[i];
    }
    int l=0;int r=0;
    ans=1;now.insert(ele[0]);r++;
    while(l<=r&&r<n){
        while(!now.count(ele[r])&&r<n){
            now.insert(ele[r]);
            //cout<<l<<" "<<r<<endl;
            ans=max(ans,r-l+1);
            r++;
        }
        now.erase(ele[l]);l++;
    }
    cout<<ans;
    return 0;
}