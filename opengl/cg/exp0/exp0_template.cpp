/*
程序启动后，窗口中显示一个圆形和一个三角形。
用户可以通过鼠标左键拖动图形实现平移，通过右键拖动实现旋转。
按下 Q 或 Esc 键退出程序。
*/
#include <GLFW/glfw3.h>
#include <iostream>
#include <cmath>

// 全局变量
GLFWwindow* window = nullptr;
constexpr int WINDOW_WIDTH = 1024;
constexpr int WINDOW_HEIGHT = 1024;

bool mouseLeftDown = false;     // 实时记录鼠标左键状态
bool mouseRightDown = false;    // 实时记录鼠标右键状态
double mouseX = 0.0, mouseY = 0.0;   // 实时记录鼠标位置
float triangleAngleX = 0.0f; // 存储三角形的X角度积分
float triangleAngleY = 0.0f; // 存储三角形的Y角度积分

float CircleAngleX = 0.0f;   // 存储圆形的X角度积分
float CircleAngleY = 0.0f;   // 存储圆形的Y角度积分

constexpr float PI = 3.14159265359f;

float trianglePosX = 0.6f;//三角形偏倚X
float trianglePosY = 0.6f;//三角形偏倚Y

int selected = 0;       // 0:未选中 1:选中三角形 2:选中圆形
float circlePosX = 0.0f;//圆形偏倚X
float circlePosY = 0.0f;//圆形偏倚Y

// GLFW和OpenGL回调函数声明
void framebuffer_size_callback(GLFWwindow* window, int width, int height);
void mouse_button_callback(GLFWwindow* window, int button, int action, int mods);
void cursor_position_callback(GLFWwindow* window, double xpos, double yPos);
void ifQuit(GLFWwindow* window, int key, int scancode, int action, int mods);

// 初始化OpenGL
void init() {
    glClearColor(0.0f, 0.0f, 0.0f, 1.0f);
    glEnable(GL_DEPTH_TEST);
}

// 窗口大小变化回调
void framebuffer_size_callback(GLFWwindow* window, const int width, const int height) {
    glViewport(0, 0, width, height);
}

// 绘制圆形
void drawCircle(const float centerX, const float centerY, const float radius, const float rotation) {
    glPushMatrix();
    glTranslatef(centerX, centerY, 0.0f);
    glRotatef(rotation, 0.0f, 0.0f, 1.0f);

    constexpr int segments = 80;
    glBegin(GL_POLYGON);
    for (int i = 0; i < segments; i++) {
        const float theta = 2.0f * PI * static_cast<float>(i) / static_cast<float>(segments);
        const float x = radius * cosf(theta);
        const float y = radius * sinf(theta);
        
        // 根据角度设置颜色
        glColor3f(1.0f - sinf(8.0f * theta), sinf(4.0f * theta), 0.0f);
        glVertex2f(x, y);
    }
    glEnd();
    glPopMatrix();
}

// 绘制三角形
void drawTriangle(const float centerX, const float centerY, const float rotation) {
    glPushMatrix();
    glTranslatef(centerX, centerY, 0.0f);
    glRotatef(rotation, 0.0f, 0.0f, 1.0f);
    
    glBegin(GL_TRIANGLES);
    glColor3f(0.0f, 1.0f, 0.0f);
    glVertex2f(0.0f, 0.5f);
    glVertex2f(-0.433f, -0.25f);
    glVertex2f(0.433f, -0.25f);
    glEnd();
    glPopMatrix();
}

// 渲染函数
void render() {
    glClearColor(0.37f, 0.62f, 0.63f, 1.0f);
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
    
    // 设置正交投影
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    glOrtho(-1.5, 1.5, -1.5, 1.5, -10.0, 10.0);
    
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();
    
    // 绘制圆形
    drawCircle(circlePosX, circlePosY, 0.25f, CircleAngleX + CircleAngleY);
    
    // 绘制三角形
    drawTriangle(trianglePosX, trianglePosY, triangleAngleX + triangleAngleY);
}

// 鼠标按键回调
void mouse_button_callback(GLFWwindow* window, const int button, const int action, int mods) {
    if (button == GLFW_MOUSE_BUTTON_LEFT) {
        mouseLeftDown = (action == GLFW_PRESS);
    } else if (button == GLFW_MOUSE_BUTTON_RIGHT) {
        mouseRightDown = (action == GLFW_PRESS);
    }
    
    if (action == GLFW_PRESS) {
        // 获取鼠标位置并转换为世界坐标
        double xpos, yPos;
        glfwGetCursorPos(window, &xpos, &yPos);
        
        // 转换坐标到OpenGL坐标系
        const auto x = static_cast<float>(xpos / WINDOW_WIDTH * 3.0 - 1.5);
        const auto y = static_cast<float>(1.5 - yPos / WINDOW_HEIGHT * 3.0);
        
        // 检测选中的对象
        const float distToTriangle = sqrtf((trianglePosX - x) * (trianglePosX - x) +
                                   (trianglePosY - y) * (trianglePosY - y));
        const float distToCircle = sqrtf((circlePosX - x) * (circlePosX - x) +
                                 (circlePosY - y) * (circlePosY - y));
        
        if (distToTriangle <= 0.5f) {
            selected = 1; // 选中三角形
        } else if (distToCircle <= 0.25f) {
            selected = 2; // 选中圆形
        } else {
            selected = 0; // 未选中
        }
    }
}

// 鼠标移动回调
void cursor_position_callback(GLFWwindow* window, const double xpos, const double yPos) {
    static double lastX = xpos;
    static double lastY = yPos;

    const auto deltaX = static_cast<float>(xpos - lastX);
    const auto deltaY = static_cast<float>(yPos - lastY);
    
    if (mouseLeftDown && selected != 0) {
        // 平移
        const float moveX = deltaX / WINDOW_WIDTH * 3.0f;
        const float moveY = -deltaY / WINDOW_HEIGHT * 3.0f;
        
        if (selected == 1) {
            trianglePosX += moveX;
            trianglePosY += moveY;
        } else if (selected == 2) {
            circlePosX += moveX;
            circlePosY += moveY;
        }
    }
    
    if (mouseRightDown && selected != 0) {
        // 旋转
        constexpr float rotationSpeed = 0.2f;
        const float rotation = (deltaX + deltaY) * rotationSpeed;
        
        if (selected == 1) {
            triangleAngleX += rotation;
        } else if (selected == 2) {
            CircleAngleX += rotation;
        }
    }
    
    lastX = xpos;
    lastY = yPos;
}

// 键盘回调
void ifQuit(GLFWwindow* window, const int key, int scancode, const int action, int mods) {
    if (action == GLFW_PRESS || action == GLFW_REPEAT) {
        switch (key) {
            case GLFW_KEY_Q:
            case GLFW_KEY_ESCAPE:
                glfwSetWindowShouldClose(window, true);
                break;
            default: ;
        }
    }
}

int main() {
    // 初始化GLFW
    if (!glfwInit()) {
        std::cerr << "Failed to initialize GLFW" << std::endl;
        return -1;
    }
    // 设置OpenGL版本（使用2.1兼容模式）
    glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR, 2);
    glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR, 1);
    // 创建窗口
    window = glfwCreateWindow(WINDOW_WIDTH, WINDOW_HEIGHT, "右键旋转 左键平移 Q退出", nullptr, nullptr);
    if (!window) {
        std::cerr << "Failed to create GLFW window" << std::endl;
        glfwTerminate();
        return -1;
    }
    // 设置OpenGL上下文
    glfwMakeContextCurrent(window);
    // 设置回调函数
    glfwSetFramebufferSizeCallback(window, framebuffer_size_callback);
    glfwSetMouseButtonCallback(window, mouse_button_callback);
    glfwSetCursorPosCallback(window, cursor_position_callback);
    glfwSetKeyCallback(window, ifQuit);
    // 初始化OpenGL
    init();
    // 主循环
    while (!glfwWindowShouldClose(window)) {
        render();
        glfwSwapBuffers(window);
        glfwPollEvents();
    }
    // 清理资源
    glfwTerminate();
    return 0;
} 