#include <bits/stdc++.h>
using namespace std;
vector<vector<int>> dis;
#define INF 99999 //不可达取值是大于最大值的一个数
//弗洛伊德算法
void floyd(const int n) {
    for (int k=1;k<=n;k++) {
        for (int i=1;i<=n;i++) {
            for (int j=1;j<=n;j++) {
                if (dis[i][k]==INF||dis[k][j]==INF) continue;//由于有负边，防止INF参与计算出现错误
                dis[i][j]=min(dis[i][j],dis[i][k]+dis[k][j]);
            }
        }
    }
}
//初始化距离数组
void init(const int n) {
    dis.clear();
    dis.resize(n+1,vector<int>(n+1,INF));//互相不可达
    //对角线为0
    for (int i=1;i<=n;i++) {
        dis[i][i]=0;
    }
}
int main() {
    int f;
    cin >> f;
    while (f) {
        int n,m,w;
        cin >> n >> m >> w;
        init(n);
        int s,e,t;
        for (int i=0;i<m;i++) {
            cin >> s >> e >> t;
            //由于可能有多个边，取最短的边是最有可能穿越成功的
            if (dis[s][e]>t) {
                dis[s][e]=t;
            }
            if (dis[e][s]>t) {
                dis[e][s]=t;
            }
        }
        //回到过去的边设为负值
        for (int i=0;i<w;i++) {
            cin >> s >> e >> t;
            dis[s][e]=-t;
        }
        floyd(n);
        bool can=false;
        for (int i=1;i<=n;i++) {
            //有没有回到过去的边
            if (dis[i][i]<0) {
                can=true;
                cout << "YES" << endl;
                break;
            }
        }
        if (!can) {
            cout << "NO" << endl;
        }
        f--;
    }
    return 0;
}