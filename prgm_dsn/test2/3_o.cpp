#include<bits/stdc++.h>
using namespace std;
int main(){
    int n;
    cin>>n;
    vector<long long int>diff(n+1,0);
    for(int i=0;i<n;i++){
        char c;
        cin>>c;
        if(i>0)diff[i]= c-'1'+1+diff[i-1];
        else diff[i]= c-'1'+1;
    }
    //for(int i=0;i<n;i++)cout<<diff[i];
    int ans=0;
    for(int i=0;i<n;i++){
        for(int j=i;j<n;j++){
            long long int sum=0;
            if(i==0)sum=diff[j];
            else sum=diff[j]-diff[i-1];
            if(sum==j-i+1)ans++;
        }
    }
    cout<<ans;
}