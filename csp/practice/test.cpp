#include <cstdio>
#include <cstdint>
#include <cmath>

void safe_convert_velocity(double horizontal_velocity) {
    int16_t converted_velocity;

    // 1. 显式检查数值范围
    if (horizontal_velocity > INT16_MAX || horizontal_velocity < INT16_MIN) {
        printf("错误：速度值 %.2f 超出16位整数范围！\n", horizontal_velocity);
        // 2. 触发异常处理，而非继续传递错误数据
        exit(EXIT_FAILURE);
    }

    converted_velocity = (int16_t)horizontal_velocity;
    printf("转换成功：%d\n", converted_velocity);
}

int main() {
    // 场景1：在16位整数范围内，转换正常
    safe_convert_velocity(30000.0);
    // 场景2：超出16位整数范围，触发溢出
    safe_convert_velocity(40000.0);
    return 0;
}