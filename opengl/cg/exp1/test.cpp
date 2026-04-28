#include <GLFW/glfw3.h>
#include <stdio.h>
#include <stdlib.h>

// 使用2x2的像素块绘制一个点
void draw2x2Pixel(int x, int y) {
    // 绘制当前点及其右侧、下方和右下方的点，形成2x2像素块
    glVertex2i(x, y);
    glVertex2i(x + 1, y);
    glVertex2i(x, y + 1);
    glVertex2i(x + 1, y + 1);
}

// DDA画线算法，使用2x2像素块绘制
void DDALine(int x0, int y0, int x1, int y1, float r, float g, float b) {
    // 确保x0 < x1，处理从右到左画线的情况
    if (x0 > x1) {
        int temp = x0;
        x0 = x1;
        x1 = temp;
        temp = y0;
        y0 = y1;
        y1 = temp;
    }

    int x;
    float dx, dy, y, k;
    dx = x1 - x0;
    dy = y1 - y0;

    // 处理垂直线情况
    if (dx == 0) {
        // 确保y0 < y1
        if (y0 > y1) {
            int temp = y0;
            y0 = y1;
            y1 = temp;
        }

        glColor3f(r, g, b);
        glBegin(GL_POINTS);
        for (int y = y0; y <= y1; y++) {
            draw2x2Pixel(x0, y);
        }
        glEnd();
        return;
    }

    // 计算斜率
    k = dy / dx;
    y = y0;

    glColor3f(r, g, b);
    glBegin(GL_POINTS);
    for (x = x0; x <= x1; x++) {
        // 对y四舍五入后绘制2x2像素块
        draw2x2Pixel(x, (int)(y + 0.5f));
        y += k;  // y按斜率递推
    }
    glEnd();
}

int main() {
    // 1. 初始化GLFW
    if (!glfwInit()) {
        fprintf(stderr, "GLFW初始化失败\n");
        return -1;
    }

    // 2. 创建GLFW窗口（宽800，高600，窗口标题）
    GLFWwindow* window = glfwCreateWindow(800, 600, "DDA Line with 2x2 Pixels", NULL, NULL);
    if (!window) {
        fprintf(stderr, "窗口创建失败\n");
        glfwTerminate();
        return -1;
    }

    // 3. 将窗口设为当前OpenGL上下文
    glfwMakeContextCurrent(window);

    // 4. 配置OpenGL正交投影
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    // 由于使用2x2像素块，我们将投影范围扩大一倍，保持视觉效果一致
    glOrtho(0, 800, 0, 600, -1, 1);
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();

    // 5. 渲染循环
    while (!glfwWindowShouldClose(window)) {
        // 5.1 清除颜色缓冲（黑色背景）
        glClearColor(0.0f, 0.0f, 0.0f, 1.0f);
        glClear(GL_COLOR_BUFFER_BIT);

        // 5.2 调用DDA函数绘制线段（示例：从(100,100)到(500,400)，红色）
        DDALine(100, 100, 500, 400, 1.0f, 0.0f, 0.0f);
        // 再绘制几条不同颜色和方向的线段作为演示
        DDALine(200, 200, 300, 500, 0.0f, 1.0f, 0.0f);  // 绿色
        DDALine(600, 200, 200, 300, 0.0f, 0.0f, 1.0f);  // 蓝色
        DDALine(300, 100, 300, 400, 1.0f, 1.0f, 0.0f);  // 黄色垂直线

        // 5.3 交换前后缓冲
        glfwSwapBuffers(window);

        // 5.4 处理窗口事件
        glfwPollEvents();
    }

    // 6. 释放GLFW资源
    glfwTerminate();
    return 0;
}
