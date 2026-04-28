#include <bits/stdc++.h>
int main() {
    int n;
    std::cin >> n;
    std::vector<long long> numbers(n);
    for (int i = 0; i < n; ++i) {
        std::cin >> numbers[i];
    }
    std::sort(numbers.begin(), numbers.end());
    long long max_product = std::max(1ll * numbers[0] * numbers[1],
                                    1ll * numbers[n - 1] * numbers[n - 2]);
    std::cout << max_product << std::endl;
    return 0;
}