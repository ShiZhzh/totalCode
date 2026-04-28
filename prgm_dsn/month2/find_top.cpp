#include<bits/stdc++.h>
using namespace std;
int n,m;
int find_top(const vector<vector<int>> &board) {
    int amt=0;
    for (int i=1;i<=n;i++) {
        for (int j=1;j<=m;j++) {
            bool is_top=true;
            if (i-1>=1&&board[i-1][j]>=board[i][j]) is_top=false;
            if (i+1<=n&&board[i+1][j]>=board[i][j]) is_top=false;
            if (j-1>=1&&board[i][j-1]>=board[i][j]) is_top=false;
            if (j+1<=m&&board[i][j+1]>=board[i][j]) is_top=false;
            if (is_top)amt++;
        }
    }
    return amt;
}
int main() {
    cin>>n>>m;
    vector<vector<int>> board(n+1,vector<int>(m+1,0));
    for (int i=1;i<=n;i++) {
        for (int j=1;j<=m;j++) {
            cin>>board[i][j];
        }
    }
    cout<<find_top(board);
    return 0;
}