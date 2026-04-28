#include <bits/stdc++.h>
using namespace std;
enum Type{Black,White,None};
class Board {
    public:
    vector<vector<Type>>board={
        {Black,White,None,White,None,None},
        {None,None,None,White,None,None},
        {None,None,None,None,White,White},
        {None,None,None,None,None,None},
        {None,None,Black,None,None,Black},
        {None,White,None,None,Black,None}
    };
    Board() = default;
    void set(pair<int ,int>&p,Type val) {
        board[p.first][p.second]=val;
    }
};
bool judge(const Board& b) {
    unordered_map<string,int>mp;
    for (int i=0;i<6;i++) {
        int countB=0;int countW=0;
        string str;
        for (int j=0;j<6;j++) {
            if (b.board[i][j]==White) {
                countW++;
                str+=b.board[i][j]+'0';
            }
            else{
                countB++;
                str+=b.board[i][j]+'0';
            }
        }
        if (countB!=countW||mp.find(str)!=mp.end()) return false;
        if (str.find("111")!=string::npos||str.find("000")!=string::npos)
            return false;
    }
    mp.clear();
    for (int j=0;j<6;j++) {
        int countB=0;int countW=0;
        string str;
        for (int i=0;i<6;i++) {
            if (b.board[i][j]==White) {
                countW++;
                str+=b.board[i][j]+'0';
            }
            else {
                countB++;
                str+=b.board[i][j]+'0';
            }
        }
        if (countB!=countW||mp.find(str)!=mp.end()) return false;
        if (str.find("111")!=string::npos||str.find("000")!=string::npos)
            return false;
    }
    return true;
}
void print(const Board& b) {
    for (int i=0;i<6;i++) {
        for (int j=0;j<6;j++) {
            cout<<b.board[i][j]<<" ";
        }
        cout<<endl;
    }
}
int main() {
    const vector<vector<Type>>oboard={
        {Black,White,None,White,None,None},
        {None,None,None,White,None,None},
        {None,None,None,None,White,White},
        {None,None,None,None,None,None},
        {None,None,Black,None,None,Black},
        {None,White,None,None,Black,None}
    };
    Board b;
    vector<pair<int,int>>empty;
    for (int i=0;i<6;i++) {
        for (int j=0;j<6;j++) {
            if (b.board[i][j]==None) empty.emplace_back(i,j);
        }
    }
    const unsigned long long all=1<<(empty.size());
    for (unsigned long long i_=0;i_<all;i_++) {
        unsigned long long i=i_;
        if (i&1)continue;
        if (!((i&7)^6)||!((i&7)^0))continue;
        for (auto& pr:empty) {
            if (i&1)b.set(pr,White);
            else b.set(pr,Black);
            i>>=1;
        }
        if (judge(b)) {
            print(b);
            break;
        }
        // print(b);
        // cout<<endl;
        b.board=oboard;
    }
    return 0;
}