#include <bits/stdc++.h>
using namespace std;
typedef long long ll;
ll zuidashendu[1000000] = {0};         //记录节点的最大深度
ll zuidashendushuliang[1000000] = {0}; //记录节点的最大深度的数量
ll max_d = 0, num_d = 0;               //记录最大直径和他的数量
vector<vector<int>> tree(1000000);
int vis[1000000] = {0}; //记录这个点有没有被访问过

void dfs(ll s)
{
    for (auto &i : tree[s])
    {
        if (vis[i] == 0)
        {
            vis[i] = 1;
            dfs(i);

            //更新直径和直径的方案
            if (zuidashendu[s] + zuidashendu[i] + 1 > max_d) //注意这里的形式，可以直接包括三种情况
            {
                max_d = zuidashendu[s] + zuidashendu[i] + 1;
                num_d = zuidashendushuliang[i] * zuidashendushuliang[s];
            }
            else if (zuidashendu[s] + zuidashendu[i] + 1 == max_d)
                num_d += zuidashendushuliang[i] * zuidashendushuliang[s];

            //更新当前这棵树的根节点的最大深度和最大深度的数量
            if (zuidashendu[i] + 1 > zuidashendu[s])
            {
                zuidashendu[s] = zuidashendu[i] + 1;
                zuidashendushuliang[s] = zuidashendushuliang[i];
            }
            else if (zuidashendu[i] + 1 == zuidashendu[s])
                zuidashendushuliang[s] += zuidashendushuliang[i];
        }
    }
}

int main()
{
    ll n;
    cin >> n;

    for (ll i = 1; i < n; i++)
    {
        ll a, b;
        cin >> a >> b;
        tree[a].push_back(b);
        tree[b].push_back(a);
        zuidashendushuliang[i] = 1;
    }
    for (ll i = 1; i <= n; i++) //!注意这里要先初始化每个节点最大深度的数量为1，不然遇到有叶子节点的最大深度就直接把方案数变成0了
        zuidashendushuliang[i] = 1;

    vis[1] = 1;
    dfs(1);
    cout << max_d << ' ' << num_d << endl;
    return 0;
}
