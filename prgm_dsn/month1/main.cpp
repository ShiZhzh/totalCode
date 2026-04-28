#include<bits/stdc++.h>
using namespace std;
void print(__uint128_t num) {
    stack<int> digits;
    do {
        digits.push(num % 10);
        num /= 10;
    } while (num > 0);
    while (!digits.empty()) {
        cout << digits.top();
        digits.pop();
    }
}
int main(){
    unsigned long long int l, r;
    int k; cin >> k;
    cin >> l >> r;
    __uint128_t base_number = 1;
    bool exist = false;
    while(base_number <= r){
        if(base_number >= l){
            print(base_number);
            cout << " ";
            exist = true;
        }
        base_number *= k;
    }
    if(!exist){
        cout << -1;
    }
    return 0;
}