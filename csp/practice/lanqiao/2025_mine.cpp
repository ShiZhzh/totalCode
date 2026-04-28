#include <iostream>
#include <vector>
#include <algorithm>
#include <cmath>
#include <iomanip>

using namespace std;

int main() {
    const double PI = acos(-1.0); // 更精确的PI定义
    int n;
    cin >> n;

    vector<pair<double, double>> intervals;

    for (int i = 0; i < n; ++i) {
        int x, y, r;
        cin >> x >> y >> r;

        double d = sqrt(x * x + y * y);

        // 关键：如果原点在地雷圆内，直接输出0
        if (d <= r) {
            cout << "0.000" << endl;
            return 0;
        }

        // 计算圆心角alpha和切线夹角beta
        double alpha = atan2(y, x);       // 圆心相对于原点的角度
        double beta = asin(r / d);         // 射线与圆相切的偏移角

        // 计算被遮挡的角度区间（限制在[0, PI/2]内）
        double start = max(0.0, alpha - beta);
        double end = min(PI / 2, alpha + beta);

        // 区间合并逻辑（统一处理，无需判空）
        auto it = lower_bound(intervals.begin(), intervals.end(),
            make_pair(end, 0.0),
            [](const pair<double, double>& a, const pair<double, double>& b) {
                return a.first < b.first;
            });

        // 向前合并所有重叠区间
        while (it != intervals.begin() && prev(it)->second >= start) {
            --it;
            start = min(start, it->first);
            end = max(end, it->second); // 修正：使用it->second
            it = intervals.erase(it);
        }

        intervals.insert(it, {start, end});
    }

    // 计算安全角度长度
    double safe = PI / 2;
    for (const auto& p : intervals) {
        safe -= p.second - p.first;
    }

    // 输出概率（保留3位小数）
    cout << fixed << setprecision(3) << safe * 2 / PI << endl;

    return 0;
}