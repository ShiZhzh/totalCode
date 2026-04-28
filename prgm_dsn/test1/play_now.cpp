#include <bits/stdc++.h>
using namespace std;
int main() {
    int m, q;
    cin >> m >> q;
    set<int> occupiedRooms;
    for (int i = 0; i < q; ++i) {
        char op;
        cin >> op;
        if (op == 'M') {
            int x;
            cin >> x;
            occupiedRooms.insert(x);
        } else if (op == 'C') {
            int l, r;
            cin >> l >> r;
            const auto leftIt = occupiedRooms.lower_bound(l);
            const auto rightIt = occupiedRooms.upper_bound(r);
            int count = 0;
            for (auto it = leftIt; it != rightIt; ) {
                ++count;
                it = occupiedRooms.erase(it);
            }
            cout << count << endl;
        }
    }
    return 0;
}
/*
5 7
M 1
M 2
C 1 2
M 3
C 1 4
M 4
C 3 4

2
1
1
*/