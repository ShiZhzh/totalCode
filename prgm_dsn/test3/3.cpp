#include<bits/stdc++.h>
using namespace std;
constexpr int maxn=10000+15; // 定义最大节点数
int n,m,sum,tim,top,s; // n: 节点数, m: 边数, sum: 边计数, tim: 时间戳, top: 栈顶指针, s: 缓存边计数
int p[maxn],head[maxn],sd[maxn],dfn[maxn],low[maxn]; // p: 每个节点的权值, head: 邻接表头指针, sd: 强连通分量代表节点, dfn: 深度优先搜索次序编号, low: 最早可追溯节点编号
int stac[maxn],vis[maxn]; // stac: 辅助栈, vis: 节点是否在栈中
int h[maxn],in[maxn],dist[maxn]; // h: 缓存图的邻接表头指针, in: 入度, dist: 最长路径权值
struct EDGE
{
    int to;int next;int from; // to: 目标节点, next: 下一条边, from: 起始节点
}edge[maxn*10],ed[maxn*10]; // edge: 原图边集, ed: 缓存图边集

// 添加边到邻接表
void add(const int x, const int y)
{
    edge[++sum].next=head[x]; // 更新邻接表头指针
    edge[sum].from=x; // 起始节点
    edge[sum].to=y; // 目标节点
    head[x]=sum; // 更新头指针
}

// Tarjan算法用于求解强连通分量
void tarjan(const int x)
{
    low[x]=dfn[x]=++tim; // 初始化dfn和low为当前时间戳
    stac[++top]=x; // 将当前节点压入栈
    vis[x]=1; // 标记节点在栈中
    for (int i=head[x];i;i=edge[i].next) // 遍历邻接表
    {
        const int v=edge[i].to; // 获取目标节点
        if (!dfn[v]) { // 如果目标节点未访问
            tarjan(v); // 递归访问
            low[x]=min(low[x],low[v]); // 更新low值
        }
        else if (vis[v]) // 如果目标节点在栈中
        {
            low[x]=min(low[x],low[v]); // 更新low值
        }
    }
    if (dfn[x]==low[x]) // 如果当前节点是强连通分量的根节点
    {
        int y;
        while ((y=stac[top--])) // 弹出栈中的节点
        {
            sd[y]=x; // 标记强连通分量的代表节点
            vis[y]=0; // 标记节点不在栈中
            if (x==y) break; // 如果回到根节点，停止
            p[x]+=p[y]; // 合并权值
        }
    }
}

// 拓扑排序并计算最长路径
int topo()
{
    queue <int> q; // 队列用于拓扑排序
    int tot=0; // 计数器
    for (int i=1;i<=n;i++) // 初始化队列
        if (sd[i]==i&&!in[i]) // 如果节点是强连通分量代表且入度为0
        {
            q.push(i); // 入队
            dist[i]=p[i]; // 初始化路径权值
        }
    while (!q.empty()) // 拓扑排序
    {
        const int k=q.front();q.pop(); // 弹出队首节点
        for (int i=h[k];i;i=ed[i].next) // 遍历邻接表
        {
            int v=ed[i].to; // 获取目标节点
            dist[v]=max(dist[v],dist[k]+p[v]); // 更新最长路径权值
            in[v]--; // 减少入度
            if (in[v]==0) q.push(v); // 如果入度为0，入队
        }
    }
    int ans=0; // 存储最长路径权值
    for (int i=1;i<=n;i++) // 遍历所有节点
        ans=max(ans,dist[i]); // 更新最长路径权值
    return ans; // 返回结果
}

int main()
{
    scanf("%d%d",&n,&m); // 输入节点数和边数
    for (int i=1;i<=n;i++)
        scanf("%d",&p[i]); // 输入每个节点的权值
    for (int i=1;i<=m;i++)
    {
        int u,v;
        scanf("%d%d",&u,&v); // 输入边
        add(u,v); // 添加到邻接表
    }
    for (int i=1;i<=n;i++)
        if (!dfn[i]) tarjan(i); // 求解强连通分量
    for (int i=1;i<=m;i++)
    {
        const int x=sd[edge[i].from];
        const int y=sd[edge[i].to];
        if (x!=y) // 如果边连接不同的强连通分量
        {
            ed[++s].next=h[x]; // 添加到缓存图
            ed[s].to=y;
            ed[s].from=x;
            h[x]=s;
            in[y]++; // 增加入度
        }
    }
    printf("%d",topo()); // 输出最长路径权值
    return 0;
}