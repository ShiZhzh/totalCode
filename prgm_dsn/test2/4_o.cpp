#include<bits/stdc++.h>

using namespace std;


const int INF=999999;
void f(vector<vector<int>>&dis,int n){
    for(int k=1;k<=n;k++)
        for(int i=1;i<=n;i++)
            for(int j=1;j<=n;j++)
                dis[i][j]=min(dis[i][j],dis[i][k]+dis[k][j]);
}
int main(){
    int n,m;
    cin>>n>>m;vector<vector<int>> dis(510,vector<int>(510));
    vector<int>time(n+1);
    for(int i=0;i<n;i++)cin>>time[i+1];
    for(int i=1;i<=n;i++)
        for(int j=1;j<=n;j++){
            if(i==j) dis[i][j]=0;
            else dis[i][j]=INF;
        }
    int x,y,z;int t;
    for(int i=0;i<m;i++){
        cin>>x>>y>>z;
        dis[x][y]=dis[y][x]=z;
    }
    int q;
    cin>>q;
    for(int i=0;i<q;i++){
        cin>>x>>y>>t;
        vector<int>point;vector<vector<int>>dis_;
        int new_x,new_y;
        if(t<time[x]||t<time[y]){
            cout<<-1<<endl;
            continue;
        }
        int p=0;
        for(int j=1;j<=n;j++){
            if(t>=time[j]) { 
                point.push_back(j);if(j==x)new_x=j;if(j==y)new_y=j;
                p++;
            }
        }
        for(int a=0;a<p;a++){
            for(int b=0;b<p;b++){
                dis_[a][b]=dis[point[a]][point[b]];
            }
        }
        f(dis_,n);
        cout<<dis_[new_x][new_y]<<endl;
    }

}