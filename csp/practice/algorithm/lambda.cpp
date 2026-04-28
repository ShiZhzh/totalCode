#include<bits/stdc++.h>
using namespace std;
int main() {
    int n;
    cin>>n;
    auto fib = [](const int n_) {
        auto fib_impl = [](const auto& self, const int num) -> int {
            return num <= 2 ? 1 : self(self, num - 1) + self(self, num - 2);
        };
        return fib_impl(fib_impl, n_);
    };
    //max num is 46
    cout<<fib(n)<<endl;
    return 0;
}