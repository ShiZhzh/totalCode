#include <bits/stdc++.h>
using namespace std;

int main() {
    // 有序数组示例
    vector arr = {1, 3, 3, 3, 5, 7, 9};
    
    // 查找第一个大于等于4的元素位置
    if (const auto lower = ranges::lower_bound(arr, 4); lower != arr.end()) {
        cout << "lower_bound at position: " << distance(arr.begin(), lower) << endl;
    } else {
        cout << "lower_bound not found" << endl;
    }
    
    // 查找第一个大于4的元素位置
    if (const auto upper = ranges::upper_bound(arr, 4); upper != arr.end()) {
        cout << "upper_bound at position: " << distance(arr.begin(), upper) << endl;
    } else {
        cout << "upper_bound not found" << endl;
    }
    
    // 统计值为3的元素个数
    const size_t count = ranges::upper_bound(arr, 3) -
                ranges::lower_bound(arr, 3);
    cout << "Number of 3s: " << count << endl;
    
    return 0;
}    