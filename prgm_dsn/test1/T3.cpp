#include <bits/stdc++.h>

using namespace std;

int main(){
    int n, m, k;
    cin >> n >> m >> k;

    map<pair<int, int>, vector<pair<int, int>>> mp;

    vector <string> da(n);
    pair<int, int> s, e;
    for(int i = 0; i < n; i ++){
        cin >> da[i];
        for(int j = 0; j < m; j ++){
            if (da[i][j] == 'S') {
                s = {i, j};
                da[i][j] = '.';
            }
            if (da[i][j] == 'E') {
                e = {i, j};
                da[i][j] = '.';
            }
        }
    }

    for (int i = 0; i < k; i ++){
        int xa, ya, xb, yb;
        cin >> xa >> ya >> xb >> yb;
        mp[{xa, ya}].emplace_back(xb, yb);
        mp[{xb, yb}].emplace_back(xa, ya);
    }

    int inf = 500 * 500 + 1;

    vector <vector<int>> dis(n, vector<int>(m, inf));
    dis[s.first][s.second] = 0;

    queue <pair<int, int>> q;
    q.emplace(s.first, s.second);

    int dir[4][2] = {
            {0, 1}, {0, -1}, {1, 0}, {-1, 0}
    };

    while(!q.empty()){
        auto x = q.front();
        q.pop();

        if (x == e) break;

        for (auto v: dir){
            int nx = x.first + v[0], ny = x.second + v[1];
            if (nx >= 0 && nx < n && ny >= 0 && ny < m){
                if (da[nx][ny] == '.' && dis[nx][ny] == inf){
                    dis[nx][ny] = dis[x.first][x.second] + 1;
                    q.emplace(nx, ny);
                }
            }
        }

        for (auto v: mp[x]){
            int nx = v.first, ny = v.second;
            if (dis[nx][ny] == inf){
                dis[nx][ny] = dis[x.first][x.second] + 1;
                q.emplace(nx, ny);
            }
        }

    }

    if (dis[e.first][e.second] == inf){
        cout << "-1\n";
    }else{
        cout << dis[e.first][e.second] << "\n";
    }



}