#include<bits/stdc++.h>
using namespace std;
int n,m,k;
int  board[501][501];
int deliver[501][4];
int pos[2][2];
const int dx[4]={1,0,-1,0};
const int dy[4]={0,1,0,-1};
int dis[501][501];
int bfs(){
    queue<pair<int,int>>qu;
    memset(dis,-1,sizeof(dis));
    dis[pos[0][0]][pos[0][1]]=0;
    qu.emplace(pos[0][0],pos[0][1]);
    while(!qu.empty()){
        auto [x,y]=qu.front();qu.pop();
        if(board[x][y]>0){
            int b[2]={deliver[board[x][y]][0],deliver[board[x][y]][1]};
            int e[2]={deliver[board[x][y]][2],deliver[board[x][y]][3]};
            if(dis[b[0]][b[1]]!=-1&&dis[e[0]][e[1]]==-1){
                dis[e[0]][e[1]]=dis[x][y]+1;
                qu.emplace(e[0],e[1]);
            }
            else if(dis[b[0]][b[1]]==-1&&dis[e[0]][e[1]]!=-1){
                dis[b[0]][b[1]]=dis[x][y]+1;
                qu.emplace(b[0],b[1]);
            }
        } 
        for(int i=0;i<4;i++){
            int nx=x+dx[i];int ny=y+dy[i];
            if(nx<1||nx>n||ny<1||ny>m) continue;
            if(dis[nx][ny]!=-1||board[nx][ny]==-1) continue;
            dis[nx][ny]=dis[x][y]+1;
            qu.emplace(nx,ny);
        }
    }
    return dis[pos[1][0]][pos[1][1]];
}
int main(){
    cin>>n>>m>>k;
    char c;
    for(int i=1;i<=n;i++){
        for(int j=1;j<=m;j++){
            cin>>c;
            if(c=='#'){ board[i][j]=-1;}
            if(c=='.') {board[i][j]=0;}
            if(c=='S'){ pos[0][0]=i;pos[0][1]=j;board[i][j]=0;}
            if(c=='E'){ pos[1][0]=i;pos[1][1]=j;board[i][j]=0;}
        }
    }
    for(int i=1;i<=k;i++){
        for(int j=0;j<4;j++){
            cin>>deliver[i][j];
            deliver[i][j]++;
        }
        board[deliver[i][0]][deliver[i][1]]=i;
        board[deliver[i][2]][deliver[i][3]]=i;
    }
    // for(int i=1;i<=n;i++){
    //     for(int j=1;j<=m;j++){
    //         cout<<board[i][j]<<" ";
    //     }cout<<endl;
    // }
    // cout<<pos[0][0]<<pos[0][1]<<pos[1][0]<<pos[1][1];
    cout<<bfs()<<endl;
    return 0;
} 