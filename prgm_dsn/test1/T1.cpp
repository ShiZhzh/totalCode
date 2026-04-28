#include <bits/stdc++.h>

using namespace std;

int main(){
    int n;
    cin >> n;

    vector <int> vx(n), vy(n);
    for (int i = 0; i < n; i ++){
        cin >> vx[i] >> vy[i];
    }

    int x, y, r;
    cin >> x >> y >> r;

    int cnt = 0;
    for (int i = 0; i < n; i ++){
        if((x - vx[i]) * (x - vx[i]) + (y - vy[i]) * (y - vy[i]) <= r * r){
            cnt += 1;
        }
    }

    cout << cnt;
}