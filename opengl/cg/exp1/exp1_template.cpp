#include <GLFW/glfw3.h>
#include <stdio.h>
#include <math.h>
#include <stdlib.h>

// -------------------------- 全局变量（保留核心逻辑，移除无用变量）--------------------------
int MODE = 0;          // 0-DDA直线, 1-Bresenham直线, 2-中点圆
bool mouseLeftDown = false;  // 鼠标左键状态
int startX = 0, startY = 0;  // 绘图起点（鼠标按下时记录）
int endX = 0, endY = 0;      // 绘图终点（鼠标拖动时更新）
float red = 1.0f, green = 1.0f, blue = 0.0f;  // 绘图颜色（默认黄色）
const float PI = 3.1415926535f;  // 修正PI值
int windowWidth = 1024, windowHeight = 1024;  // 窗口尺寸


// -------------------------- OpenGL初始化（投影矩阵/背景色）--------------------------
void initOpenGL() {
    glClearColor(0.0f, 0.0f, 0.0f, 1.0f);  // 背景色：黑色
    glColor3f(red, green, blue);           // 初始绘图颜色：黄色

    // 投影矩阵：正交投影（匹配原GLUT的gluOrtho2D）
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    glOrtho(0.0f, (float)windowWidth, 0.0f, (float)windowHeight, -1.0f, 1.0f);  // 窗口坐标：(0,0)左下角，(500,500)右上角

    // 模型视图矩阵：默认身份矩阵
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();

    glPointSize(5.0f);  // 点大小：5像素（确保绘制清晰）
}


// -------------------------- 核心绘图算法（保留原逻辑，无修改）--------------------------
// 1. DDA直线算法（x方向为主，斜率|k|≤1）- 修正函数名
void DDA_algorithm(int x0, int y0, int x1, int y1) {
    float dx = (float)(x1 - x0);
    float dy = (float)(y1 - y0);
    float k = dy / dx;
    float y = (float)y0;

    glBegin(GL_POINTS);
    for (int x = x0; x <= x1; x++) {
        glVertex2i(x, (int)(y + 0.5f));  // 四舍五入取整
        y += k;
    }
    glEnd();
}

// 2. DDA直线算法（y方向为主，斜率|k|>1）- 修正函数名
void y_DDA_algorithm(int x0, int y0, int x1, int y1) {
    float dx = (float)(x1 - x0);
    float dy = (float)(y1 - y0);
    float k = dx / dy;
    float x = (float)x0;

    glBegin(GL_POINTS);
    for (int y = y0; y <= y1; y++) {
        glVertex2i((int)(x + 0.5f), y);  // 四舍五入取整
        x += k;
    }
    glEnd();
}

// 3. Bresenham直线算法（x方向为主，斜率|k|≤1）- 修正负斜率处理
void Bresenham(int x0, int y0, int x1, int y1) {
    int dx = x1 - x0;
    int dy = y1 - y0;
    int stepY = 1;
    
    // 处理负斜率
    if (dy < 0) {
        stepY = -1;
        dy = -dy;
    }
    
    int e = -dx;  // 误差项初始值
    int x = x0;
    int y = y0;

    glBegin(GL_POINTS);
    for (int i = 0; i <= dx; i++) {
        glVertex2i(x, y);
        x++;
        e += 2 * dy;
        if (e >= 0) {
            y += stepY;
            e -= 2 * dx;
        }
    }
    glEnd();
}

// 4. Bresenham直线算法（y方向为主，斜率|k|>1）- 修正负斜率处理
void y_Bresenham(int x0, int y0, int x1, int y1) {
    int dx = x1 - x0;
    int dy = y1 - y0;
    int stepX = 1;
    
    // 处理负斜率
    if (dx < 0) {
        stepX = -1;
        dx = -dx;
    }
    
    int e = -dy;  // 误差项初始值
    int x = x0;
    int y = y0;

    glBegin(GL_POINTS);
    for (int i = 0; i <= dy; i++) {
        glVertex2i(x, y);
        y++;
        e += 2 * dx;
        if (e >= 0) {
            x += stepX;
            e -= 2 * dy;
        }
    }
    glEnd();
}

// 5. 中点圆算法：八对称绘制辅助函数
void circlePoints(int x, int y, int centerX, int centerY) {
    // 以(centerX, centerY)为圆心，绘制8个对称点
    glBegin(GL_POINTS);
    glVertex2i(centerX + x, centerY + y);
    glVertex2i(centerX + y, centerY + x);
    glVertex2i(centerX - x, centerY + y);
    glVertex2i(centerX - y, centerY + x);
    glVertex2i(centerX + x, centerY - y);
    glVertex2i(centerX + y, centerY - x);
    glVertex2i(centerX - x, centerY - y);
    glVertex2i(centerX - y, centerY - x);
    glEnd();
}

// 6. 中点圆算法（修正决策参数）
void midCircle(int centerX, int centerY, int radius) {
    if (radius <= 0) return;  // 添加边界检查
    
    int x = 0;
    int y = radius;
    int d = 1 - radius;  // 修正初始决策参数

    circlePoints(x, y, centerX, centerY);  // 绘制初始点
    while (x < y) {  // 修正循环条件
        if (d < 0) {
            // 选择右点：(x+1, y)
            d += 2 * x + 3;
        } else {
            // 选择右下点：(x+1, y-1)
            d += 2 * (x - y) + 5;
            y--;
        }
        x++;
        circlePoints(x, y, centerX, centerY);  // 绘制当前对称点
    }
}


// -------------------------- 渲染函数（绘制逻辑入口）--------------------------
void render() {
    glClear(GL_COLOR_BUFFER_BIT);  // 清空颜色缓冲区（刷新背景）
    glLoadIdentity();              // 重置模型视图矩阵
    glColor3f(red, green, blue);   // 设置当前绘图颜色

    // 根据模式选择绘制逻辑
    if (MODE == 0 || MODE == 1) {  // 绘制直线（DDA或Bresenham）
        int dx = abs(endX - startX);
        int dy = abs(endY - startY);

        // 确保从左到右/从下到上绘制（避免循环反向）
        if (MODE == 0) {  // DDA算法
            if (dy > dx) {  // 斜率|k|>1：y方向为主
                if (startY > endY) {
                    y_DDA_algorithm(endX, endY, startX, startY);
                } else {
                    y_DDA_algorithm(startX, startY, endX, endY);
                }
            } else {  // 斜率|k|≤1：x方向为主
                if (startX > endX) {
                    DDA_algorithm(endX, endY, startX, startY);
                } else {
                    DDA_algorithm(startX, startY, endX, endY);
                }
            }
        } else {  // Bresenham算法
            if (dy > dx) {  // 斜率|k|>1：y方向为主
                if (startY > endY) {
                    y_Bresenham(endX, endY, startX, startY);
                } else {
                    y_Bresenham(startX, startY, endX, endY);
                }
            } else {  // 斜率|k|≤1：x方向为主
                if (startX > endX) {
                    Bresenham(endX, endY, startX, startY);
                } else {
                    Bresenham(startX, startY, endX, endY);
                }
            }
        }
    } else if (MODE == 2) {  // 绘制圆（中点圆算法）
        // 半径 = 起点到终点的距离（鼠标拖动的距离）
        int radius = (int)sqrtf(
            (float)(endX - startX) * (float)(endX - startX) +
            (float)(endY - startY) * (float)(endY - startY)
        );
        midCircle(startX, startY, radius);  // 以起点为圆心
    }

    glFlush();  // 确保OpenGL命令执行
}


// -------------------------- GLFW回调函数（输入处理）--------------------------
// 1. 鼠标按钮回调（处理左键按下/松开）
void mouseButtonCallback(GLFWwindow* window, int button, int action, int mods) {
    if (button == GLFW_MOUSE_BUTTON_LEFT) {
        double x, y;
        glfwGetCursorPos(window, &x, &y);  // 获取鼠标当前坐标（窗口坐标系：左上角(0,0)）

        // 转换y坐标：GLFW鼠标y向上为0，OpenGL窗口y向下为0 → 统一为OpenGL坐标（左下角(0,0)）
        int mouseY_opengl = windowHeight - (int)y;
        int mouseX_opengl = (int)x;

        if (action == GLFW_PRESS) {  // 左键按下：记录起点
            mouseLeftDown = true;
            startX = mouseX_opengl;
            startY = mouseY_opengl;
            endX = mouseX_opengl;    // 初始终点=起点（避免初始绘制异常）
            endY = mouseY_opengl;
        } else if (action == GLFW_RELEASE) {  // 左键松开：固定终点
            mouseLeftDown = false;
        }
    }
}

// 2. 鼠标移动回调（处理拖动时更新终点）
void cursorPosCallback(GLFWwindow* window, double x, double y) {
    if (mouseLeftDown) {  // 仅当左键按下时，更新终点
        // 转换y坐标（同鼠标按钮回调）
        endY = windowHeight - (int)y;
        endX = (int)x;
    }
}

// 3. 键盘回调（处理退出、切换颜色、切换模式）
void keyCallback(GLFWwindow* window, int key, int scancode, int action, int mods) {
    if (action == GLFW_PRESS) {  // 仅处理按键按下事件
        switch (key) {
            // 退出程序（同原GLUT的'q'/'Q'）
            case GLFW_KEY_Q:
            case GLFW_KEY_ESCAPE:
                glfwSetWindowShouldClose(window, GLFW_TRUE);
                break;

            // 切换颜色（替代原GLUT菜单的颜色选择）
            case GLFW_KEY_R:  // 红色
                red = 1.0f;
                green = 0.0f;
                blue = 0.0f;
                break;
            case GLFW_KEY_B:  // 蓝色
                red = 0.0f;
                green = 0.0f;
                blue = 1.0f;
                break;
            case GLFW_KEY_Y:  // 黄色（默认）
                red = 1.0f;
                green = 1.0f;
                blue = 0.0f;
                break;

            // 切换绘图模式（替代原GLUT菜单的模式选择）
            case GLFW_KEY_1:  // 1-DDA直线
                MODE = 0;
                printf("当前模式：DDA直线算法\n");
                break;
            case GLFW_KEY_2:  // 2-Bresenham直线
                MODE = 1;
                printf("当前模式：Bresenham直线算法\n");
                break;
            case GLFW_KEY_3:  // 3-中点圆
                MODE = 2;
                printf("当前模式：中点圆算法\n");
                break;
        }
    }
}

// 4. 窗口大小变化回调（更新投影矩阵）
void framebufferSizeCallback(GLFWwindow* window, int width, int height) {
    windowWidth = width;
    windowHeight = height;
    glViewport(0, 0, width, height);  // 更新视口

    // 重新设置投影矩阵（确保窗口缩放后坐标正确）
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    glOrtho(0.0f, (float)width, 0.0f, (float)height, -1.0f, 1.0f);
    glMatrixMode(GL_MODELVIEW);
}


// -------------------------- 主函数（GLFW初始化+事件循环）--------------------------
int main(int argc, char** argv) {
    // 1. 初始化GLFW
    if (!glfwInit()) {
        fprintf(stderr, "GLFW初始化失败！\n");
        return -1;
    }

    // 2. 配置GLFW窗口参数（兼容OpenGL固定管线）
    glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR, 2);   
    glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR, 1);   
    glfwWindowHint(GLFW_RESIZABLE, GLFW_TRUE);       // 窗口可缩放

    // 3. 创建GLFW窗口
    GLFWwindow* window = glfwCreateWindow(
        windowWidth, windowHeight, 
        "计算机图形学实验1（GLFW）", 
        NULL, NULL
    );
    if (!window) {
        fprintf(stderr, "GLFW窗口创建失败！\n");
        glfwTerminate();
        return -1;
    }

    // 4. 设置当前窗口为OpenGL上下文
    glfwMakeContextCurrent(window);

    // 5. 移除GLAD加载，直接使用系统OpenGL
    // OpenGL 2.1及以下版本的函数通常由系统直接提供

    // 检查OpenGL版本
    printf("OpenGL版本: %p\n", glGetString(GL_VERSION));
    printf("渲染器: %p\n", glGetString(GL_RENDERER));

    // 6. 注册GLFW回调函数
    glfwSetMouseButtonCallback(window, mouseButtonCallback);   // 鼠标按钮
    glfwSetCursorPosCallback(window, cursorPosCallback);       // 鼠标移动
    glfwSetKeyCallback(window, keyCallback);                   // 键盘
    glfwSetFramebufferSizeCallback(window, framebufferSizeCallback);  // 窗口缩放

    // 7. 初始化OpenGL（投影矩阵/背景色）
    initOpenGL();

    // 8. 打印操作提示
    printf("操作说明：\n");
    printf("1. 按1/2/3切换模式：1-DDA直线，2-Bresenham直线，3-中点圆\n");
    printf("2. 按R/B/Y切换颜色：红/蓝/黄\n");
    printf("3. 鼠标左键拖动：绘制图形（直线：起点→终点；圆：起点=圆心，终点=圆周）\n");
    printf("4. 按Q或ESC退出\n");

    // 9. GLFW主循环（替代GLUT的glutMainLoop）
    while (!glfwWindowShouldClose(window)) {
        render();                          // 执行渲染逻辑
        glfwSwapBuffers(window);           // 交换双缓冲（避免画面闪烁）
        glfwPollEvents();                  // 处理事件（鼠标/键盘/窗口）
    }

    // 10. 释放资源
    glfwDestroyWindow(window);
    glfwTerminate();
    return 0;
}