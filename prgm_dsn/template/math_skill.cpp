#include<bits/stdc++.h>
using namespace std;
// 1. 前缀和与差分
// 一维前缀和
void PrefixSum(vector<int>& a) {
    int n = a.size();
    vector<int> sum(n);
    sum[0] = a[0];
    for (int i = 1; i < n; ++i) {
        sum[i] = sum[i - 1] + a[i];
    }
    // 计算区间和示例
    int L = 2, R = 4;
    int intervalSum = sum[R] - sum[L - 1];
}
// 二维前缀和
void twoD_PrefixSum(vector<vector<int>>& a) {
    int m = a.size();
    int n = a[0].size();
    vector<vector<int>> sum(m, vector<int>(n));
    sum[0][0] = a[0][0];
    // 初始化第一行和第一列
    for (int j = 1; j < n; ++j) {
        sum[0][j] = sum[0][j - 1] + a[0][j];
    }
    for (int i = 1; i < m; ++i) {
        sum[i][0] = sum[i - 1][0] + a[i][0];
    }
    // 计算二维前缀和
    for (int i = 1; i < m; ++i) {
        for (int j = 1; j < n; ++j) {
            sum[i][j] = sum[i - 1][j] + sum[i][j - 1] - sum[i - 1][j - 1] + a[i][j];
        }
    }
    // 计算区域和示例
    int a = 1, b = 1, c = 3, d = 3;
    int regionSum = sum[c][d] - sum[a - 1][d] - sum[c][b - 1] + sum[a - 1][b - 1];
}
// 差分
void difference(vector<int>& a) {
    int n = a.size();
    vector<int> b(n);
    b[0] = a[0];
    for (int i = 1; i < n; ++i) {
        b[i] = a[i] - a[i - 1];
    }
    // 区间加操作示例
    int L = 2, R = 4, c = 3;
    b[L] += c;
    if (R + 1 < n) {
        b[R + 1] -= c;
    }
    // 通过差分数组求原数组元素
    vector<int> newA(n);
    newA[0] = b[0];
    for (int i = 1; i < n; ++i) {
        newA[i] = newA[i - 1] + b[i];
    }
}

// 2. 尺取法
// 求长度最小的连续区间使区间和≥S
int smallestIntervalSum(vector<int>& a, int S) {
    int n = a.size();
    int L = 0, R = 0, sum = 0, ans = INT_MAX;
    while (R < n) {
        sum += a[R];
        while (sum >= S) {
            ans = min(ans, R - L + 1);
            sum -= a[L];
            L++;
        }
        R++;
    }
    return ans;
}
// 求最长的区间长度，使得区间内没有重复的数字
int longestUniqueInterval(vector<int>& a) {
    int n = a.size();
    vector<int> cnt(1000010, 0);
    int L = 0, R = 0, ans = 0;
    while (R < n) {
        cnt[a[R]]++;
        while (cnt[a[R]] > 1) {
            cnt[a[L]]--;
            L++;
        }
        ans = max(ans, R - L + 1);
        R++;
    }
    return ans;
}

// 3. 单调栈
// 单调递增栈示例
void increasingMonotoneStack(vector<int>& a) {
    stack<int> stk;
    for (int u : a) {
        while (!stk.empty() && stk.top() <= u) {
            stk.pop();
        }
        stk.push(u);
    }
}
// 单调递减栈示例
void decreasingMonotoneStack(vector<int>& a) {
    stack<int> stk;
    for (int u : a) {
        while (!stk.empty() && stk.top() >= u) {
            stk.pop();
        }
        stk.push(u);
    }
}

// 4. 单调队列
// 单调递增队列示例
void increasingMonotoneQueue(vector<int>& a, int k) {
    deque<int> q;
    for (int i = 0; i < a.size(); ++i) {
        while (!q.empty() && q.front() <= i - k) {
            q.pop_front();
        }
        while (!q.empty() && a[q.back()] >= a[i]) {
            q.pop_back();
        }
        q.push_back(i);
        if (i >= k - 1) {
            cout << a[q.front()] << " ";
        }
    }
    cout << endl;
}

// 5. 取模运算
// 计算 (a * b) % p，防止溢出
long long modMultiply(long long a, long long b, long long p) {
    return ((a % p) * (b % p)) % p;
}
// 计算 (a + b) % p，防止溢出
long long modAdd(long long a, long long b, long long p) {
    return ((a % p) + (b % p)) % p;
}

// 6. 快速幂
// 计算 a^b mod p
int q_pow(int a, int b, int p) {
    int res = 1;
    for (; b; b >>= 1, a = 1ll * a * a % p) {
        if (b & 1) {
            res = 1ll * res * a % p;
        }
    }
    return res;
}