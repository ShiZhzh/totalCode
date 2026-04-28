#include<bits/stdc++.h>
using namespace std;
// 划分函数
int divide(vector<int>& nums, const int left, const int right) {
    const int pivot = nums[right];
    int i = left - 1;
    for (int j = left; j < right; j++) {
        if (nums[j] <= pivot) {
            i++;
            swap(nums[i], nums[j]);
        }
    }
    swap(nums[i + 1], nums[right]);
    return i + 1;
}
// 快速选择函数
int quick_select(vector<int>& nums, const int left, const int right, const int k) {
    if (left == right) return nums[left];
    const int pivot_index = divide(nums, left, right);
    if (k == pivot_index) {
        return nums[k];
    }
    if (k < pivot_index) {
        return quick_select(nums, left, pivot_index - 1, k);
    }
    return quick_select(nums, pivot_index + 1, right, k);
}
int main() {
    int n;
    cin>>n;
    int s=0;int b=0;
    vector<int> numbers(n);
    for(int i=0;i<n;i++) {
        int num;
        cin>>num;
        if (num>b)b=num;
        if (num<s)s=num;
        numbers[i]=num;
        if (i == 0) {
            s = numbers[i];
            b = numbers[i];
        }
    }
    if (s==b) {
        cout << b << " " << b << " " << s << endl;
    }
    else {
        double m=0;
        if (n % 2 == 0) {
            const int mid1 = quick_select(numbers, 0, n - 1, n / 2 - 1);
            const int mid2 = quick_select(numbers, 0, n - 1, n / 2);
            m = (mid1 + mid2) / 2.0;
        } else {
            m = quick_select(numbers, 0, n - 1, n / 2);
        }
        if (m==floor(m)||m==ceil(m))cout <<  b << " " << static_cast<int>(m) << " " << s << endl;
        else cout << fixed << setprecision(1) << b << " " << m << " " << s << endl;
    }
    return 0;
}
