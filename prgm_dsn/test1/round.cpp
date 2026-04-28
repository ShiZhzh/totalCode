#include <bits/stdc++.h>
using namespace std;
int main()
{
    int n;
    int position[1001][2]={0};
    int a[2];int r;
    cin>>n;
    for(int i=0;i<n;i++){
        cin>>position[i][0];
        cin>>position[i][1];
    }
    cin>>a[0]>>a[1]>>r;
    double dis=0;
    int cnt=0;
    for(int i=0;i<n;i++){
        dis=pow(pow(position[i][0]-a[0],2)+pow(position[i][1]-a[1],2),0.5);
        if(dis<=r){
            cnt++;
        }
    }
    cout<<cnt<<endl;
    return 0;
}