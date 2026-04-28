#include <bits/stdc++.h>
using namespace std;
struct Pair {
    int first;
    int second;
    Pair(const int first, const int second) : first(first), second(second) {}
    bool operator<(const Pair &p) const {
        return second > p.second;
    }
};
int main() {
    Pair arr[] = {{1,3},{2,1},{3,0},{4,4}};
    sort(arr, arr + 4);
    for (const auto & i : arr) {
        cout << i.first << " " << i.second << endl;
    }
    return 0;
}