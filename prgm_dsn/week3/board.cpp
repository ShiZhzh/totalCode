#include<bits/stdc++.h>
using namespace std;
char board[10][10]={'\0'};
void dfs(const int n,const int k,int*accpy,
         const int x,const int amount,int &ant) {
    if (amount==k) {
        ant++;
        return;
    }
    if (x>n) return;
    for (int y=1;y<=n;y++) {
        if (board[x][y]=='#'&&accpy[y]==0) {
            accpy[y]=x;
            dfs(n,k,accpy,x+1,amount+1,ant);
            accpy[y]=0;
        }
    }
    dfs(n,k,accpy,x+1,amount,ant);
}
int main(){
    while (true) {
        int n,k;
        cin>>n>>k;
        if (n==-1 && k==-1) {
            break;
        }
        for (int i=1;i<=n;i++) {
            for (int j=1;j<=n;j++) {
                cin>>board[i][j];
            }
        }
        int accpy[n+1]={0};
        int ant=0;
        dfs(n,k,accpy,1,0,ant);
        cout<<ant<<endl;
    }
    return 0;
}