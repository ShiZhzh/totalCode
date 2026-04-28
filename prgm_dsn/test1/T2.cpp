#include <bits/stdc++.h>

using namespace std;

int main(){
    string s;
    cin >> s;

    map <char, int> mp;
    for (auto c: s) mp[c] += 1;

    vector <pair<int, char>> v;
    for (auto p: mp) v.emplace_back(-p.second, p.first);

    sort(v.begin(), v.end());
    for (int i = 0; i < v.size(); i ++){
        cout << v[i].second << " \n"[i == v.size() - 1];
    }
}