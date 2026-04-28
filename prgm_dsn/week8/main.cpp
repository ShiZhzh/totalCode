#include <bits/stdc++.h>
using namespace std;
typedef long long ll;

//二分运输数量，迪杰斯特拉时间

ll dis[1000000] = {0};
int vis[1000000] = {0};
struct bian
{
     ll v, w1, w2; // w1运货量，w2时间
     bian() : v(0), w1(0), w2(0) {}
};
vector<vector<bian>> linjie(10005);
int main()
{
     ll X;
     cin >> X;
     for (ll I = 0; I < X; I++)
     {
          ll N, M, T;
          cin >> N >> M >> T;

          for (ll i = 0; i <= N; i++) //重新初始化
          {
               linjie[i].clear();
               vis[i] = 0;
               dis[i] = 100000000;
          }

          for (ll i = 0; i < M; i++)
          {
               ll a, b, c, d;
               cin >> a >> b >> c >> d;
               bian b1;
               bian b2;

               b1.v = b;
               b1.w1 = c;
               b1.w2 = d;

               b2.v = a;
               b2.w1 = c;
               b2.w2 = d;

               linjie[a].push_back(b1);
               linjie[b].push_back(b2);
          }

          //使用小根堆
          priority_queue<pair<ll, ll>> p; //第一个是到这个点时间、第二个是这个点的下标

          ll l = 0, r = 10000000;
          while (l < r)
          {
               ll mid = (l + r) / 2;
               for (ll i = 0; i <= N; i++)
               {
                    dis[i] = 10000000;
                    vis[i] = 0;
               }
               p.push(make_pair(0, 1));
               dis[1] = 0;
               while (p.size() != 0)
               {
                    ll x = p.top().second;
                    p.pop();
                    if (vis[x] == 1)
                         continue;
                    vis[x] = 1;
                    for (ll i = 0; i < linjie[x].size(); i++)
                    {
                         bian u = linjie[x][i]; //邻接点的信息
                         if (dis[u.v] > dis[x] + u.w2 && u.w1 >= mid)//要走能超过当前选择的承重量的路
                         {
                              dis[u.v] = dis[x] + u.w2;
                              p.push(make_pair(-dis[u.v], u.v));
                         }
                    }
               }

               if (dis[N] <= T) //可以到N点
                    l = mid + 1;
               else
                    r = mid;
          }

          //可能在最后剩两个数的时候会出现：在 L 的地方还满足，然后就执行了一个 L = mid + 1的步骤让承重量更大，然后停止循环发现，
          //糟糕了用R已经超了，用L虽然没有用尽但是还算是符合条件的了，这个时候就要重新计算一下换成L - 1，也就是执行下面这个步骤的原因。
          for (ll i = 0; i <= N; i++)
          {
               dis[i] = 100000000;
               vis[i] = 0;
          }
          p.push(make_pair(0, 1));
          dis[1] = 0;
          while (p.size() != 0)
          {
               ll x = p.top().second;
               p.pop();
               if (vis[x] == 1)
                    continue;
               vis[x] = 1;
               for (ll i = 0; i < linjie[x].size(); i++)
               {
                    bian u = linjie[x][i]; //邻接点的信息
                    if (dis[u.v] > dis[x] + u.w2 && u.w1 >= l)
                    {
                         dis[u.v] = dis[x] + u.w2;
                         p.push(make_pair(-dis[u.v], u.v));
                    }
               }
          }

          if (dis[N] <= T)
               cout << l << endl;
          else
               cout << l - 1 << endl;
     }
     return 0;
}