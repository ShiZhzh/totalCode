#include <iostream>
#include <queue>

#define N 300000
#define INF 99999999

using std::pair;
using std::queue;
using std::make_pair;

int dis[N], v[N], point[N], nex[N], w[N];
int can[N], cnt[N];
int tot = 0;

void add(int x1, int x2, int wi)
{
    // x1 + w >= x2
    tot++;
    nex[tot] = point[x1];
    point[x1] = tot;
    v[tot] = x2;
    w[tot] = wi;
}

bool spfa(int s, int n)
{
    queue<int> q;
    for (int i = 1; i <= n; i++)
    {
        dis[i] = INF;
        can[i] = 0;
    }
    dis[s] = 0;
    can[s] = 1;
    q.push(s);
    while (!q.empty())
    {
        int x = q.front();
        q.pop();
        for (int i = point[x]; i; i = nex[i])
        {
            if (dis[v[i]] > dis[x] + w[i])
            {
                dis[v[i]] = dis[x] + w[i];
                cnt[v[i]] = cnt[x] + 1;
                if (cnt[v[i]] >= n)
                {
                    return false;
                }
                if (!can[v[i]])
                {
                    can[v[i]] = 1;
                    q.push(v[i]);
                }
            }
        }
        can[x] = 0;
    }
    return true;
}

int main()
{
    int n, m;
    scanf("%d %d", &n, &m);
    for (int i = 0; i < m; i++)
    {
        int k, x, y, wi;
        scanf("%d %d %d %d", &k, &x, &y, &wi);
        if (k == 1)
            add(x, y + 1, wi);
        if (k == 2)
            add(y + 1, x, -wi);
        if (k == 3)
            add(x, y + 1, wi - 1);
        if (k == 4)
            add(y + 1, x, -wi - 1);
        if (k == 5)
        {
            add(x, y + 1, wi);
            add(y + 1, x, -wi);
        }
    }
    for (int i = 1; i < n + 1; i++)
    {
        add(i, i + 1, 1);
        add(i + 1, i, 0);
    }
    bool getted = spfa(1, n + 1);
    if (getted)
        printf("%d\n", dis[n + 1]);
    else
        printf("impossible\n");
    return 0;
}

