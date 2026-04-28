#include <bits/stdc++.h>
#define ll long long
#define p 998244353
using namespace std;
//矩阵类，重载*符
class Matrix {
    public:
    Matrix(const int row, const int col) {
        m.resize(row);
        for (int i = 0; i < row; i++) {
            m[i].resize(col);
        }
        r = row;
        c = col;
    }
    Matrix(const Matrix &other) {
        m.clear();
        m = other.m;
        r = other.r;
        c = other.c;
    }
    Matrix operator*(const Matrix &other) const {
        Matrix ans(r, other.c);
        for (int i = 0; i < r; i++) {
            for (int j = 0; j < other.c; j++) {
                ans.m[i][j] = 0; 
                for (int k = 0; k < c; k++) {
                    ans.m[i][j] = (ans.m[i][j] + m[i][k] * other.m[k][j] % p) % p;
                }
            }
        }
        return ans;
    }
    vector<vector<ll>>m;
    int r, c;
};
//矩阵快速幂
Matrix quick_pow(Matrix a, ll x) {
    Matrix ret(a.r, a.c);
    for (int i = 0; i < a.r; i++) {
        for (int j = 0; j < a.c; j++) {
            if (i == j) ret.m[i][j] = 1;
            else ret.m[i][j] = 0;
        }
    }
    //利用结合律
    while (x) {
        if (x & 1) ret = ret * a;
        a = a * a;
        x >>= 1;
    }
    return ret;
}
int main(){
    int t;
    cin>>t;
    for(int i=0;i<t;i++){
        int n;
        cin>>n;
        //[0]：蓝绿全部偶数个 [1]：蓝绿全部奇数个 [2]：蓝绿一奇一偶
        Matrix ret(3,3);
        /*转移矩阵
         * 1 0 1
         * 0 1 1
         * 2 2 1
         */
        ret.m[0][0] = ret.m[0][2] = ret.m[1][1] = ret.m[1][2] = ret.m[2][2] = 1;
        ret.m[0][1] = ret.m[1][0] = 0;
        ret.m[2][0] = ret.m[2][1] = 2;
        Matrix b = quick_pow(ret,n);//进行dp
        cout<<b.m[0][0]% p<<endl;
    }
    return 0;
}