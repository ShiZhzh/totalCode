#include<bits/stdc++.h>
using namespace std;
//使用结构体，主要为了记录步数
struct flr {
    int num;
    int step;
};
/**
 * @brief 借用隐式图，用bfs处理问题
 * @param vis 记录楼层是否访问到
 * @param n 一共几层
 * @param a 起始层
 * @param b 目标层
 * @param k[] 每层可移动层数
 * @return int 操作步数
 */
int bfs(bool *vis,const int n,const int a,const int b,
         const int k[]) {
    queue<flr>qu;//使用emplace导致了错误WA，因为没有flr的构造函数
    vis[a]=true;
    const flr begin={a,0};
    qu.push(begin);//将起始楼层入队
    //广搜
    while (!qu.empty()) {
        const flr out=qu.front();
        qu.pop();
        //到达目标楼层
        if (out.num==b) {
            return out.step;
        }
        const int up=out.num+k[out.num];//上升可达楼层
        const int down=out.num-k[out.num];//下降可达楼层
        if (up<=n&&vis[up]==false) {//检查上行是否已到达
            vis[up]=true;
            flr up_flr={up,out.step+1};
            qu.push(up_flr);
        }
        if (down>=1&&vis[down]==false) {//检查下行是否已到达
            vis[down]=true;
            flr down_flr={down,out.step+1};
            qu.push(down_flr);
        }
    }
    return -1;//广搜没有结果返回-1
}
int main() {
    int n,a,b;
    while (true) {
        cin>>n;
        int k[n+1]={0};
        if (n==0) {
            break;
        }
        cin>>a>>b;
        for (int i=0;i<n;i++) {
            cin>>k[i+1];
        }
        bool vis[n+1]={false};
        cout<<bfs(vis,n,a,b,k)<<endl;
    }
    return 0;
}