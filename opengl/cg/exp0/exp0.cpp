/*
    实验0，绘制三角形和圆形，实现鼠标控制的移动和旋转
*/
#include <GLFW/glfw3.h>
#include <bits/stdc++.h>
using namespace std;
# define  WINDOW_WIDTH  1024
# define  WINDOW_HEIGHT  1024
# define  PI  3.14159265359f
bool mouseLeftDown = false;     // 鼠标左键状态
enum actType {Translate=0,Rotate=1};
pair lockType = {false,Translate};//{lock,类型}
enum chosenType {None,Triangle,Circle};
chosenType selected = None;       // 1:选中三角形 2:选中圆形

double mouseX = 0.0, mouseY = 0.0;   // 鼠标位置
float triangleAngleX = 0.0f; // 三角形的X旋转角度
float triangleAngleY = 0.0f; // 三角形的Y旋转角度
float CircleAngleX = 0.0f;   // 圆形的X旋转角度
float CircleAngleY = 0.0f;   // 圆形的Y旋转角度
float trianglePosX = 0.0f;//三角形标准X
float trianglePosY = 0.0f;//三角形标准Y
float circlePosX = -0.55f;//圆形标准X
float circlePosY = 0.25f;//圆形标准Y

void drawCircle(const float centerX, const float centerY, const float radius, const float rotation) {
    glPushMatrix();
    glTranslatef(centerX, centerY, 0.0f);
    glRotatef(rotation, 0.0f, 0.0f, 1.0f);
    constexpr int segments = 1000;
    glBegin(GL_POLYGON);
    for (int i = 0; i < segments; i++) {
        const float theta = 2.0f * PI * static_cast<float>(i) / static_cast<float>(segments);
        const float x = radius * cosf(theta);
        const float y = radius * sinf(theta);
        // 根据角度设置渐变颜色
        glColor3f(
            static_cast<float>(abs(pow(sinf(theta)*cosf(theta),0.5))),
            static_cast<float>(abs(pow(sinf(theta)-cosf(theta),0.5))),
            static_cast<float>(abs(pow(sinf(theta)+cosf(theta),0.5)))
            );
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
    glColor3f(0.00, 0.32, 1.00);
    glVertex2f(0.0f, 0.5f);
    glVertex2f(-0.433f, -0.25f);
    glVertex2f(0.433f, -0.25f);
    glEnd();
    glPopMatrix();
}
// 渲染函数
void render() {
    //glClearColor(0.37f, 0.62f, 0.63f, 1.0f);
    glClearColor(0.95f, 0.95f, 0.95f, 1.0f);
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
    // 设置正交投影
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    glOrtho(-1.5, 1.5, -1.5, 1.5, -10.0, 10.0);
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();
    // 绘制三角形
    drawTriangle(trianglePosX, trianglePosY, triangleAngleX + triangleAngleY);
    // 绘制圆形
    drawCircle(circlePosX, circlePosY, 0.25f, CircleAngleX + CircleAngleY);
}
// 窗口大小变化（定比缩放）
void framebuffer_size_callback(GLFWwindow* window, int width,int height) {
    int nowW,nowH;
    glfwGetWindowSize(window, &nowW, &nowH);
    if (width!=nowW) {
        height=width*(WINDOW_HEIGHT/WINDOW_WIDTH);
    }
    else {
        width=height*(WINDOW_WIDTH/WINDOW_HEIGHT);
    }
    glViewport(0, 0, width, height);
}
// 鼠标按键回调
void mouse_button_callback(GLFWwindow* window, const int button, const int action, int mods) {
    if (button == GLFW_MOUSE_BUTTON_LEFT) {
        mouseLeftDown = action == GLFW_PRESS;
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
            selected = Triangle; // 选中三角形
        } else if (distToCircle <= 0.3f) {
            selected = Circle; // 选中圆形
        } else {
            selected = None; // 未选中
        }
    }
}
// 鼠标移动回调
void cursor_position_callback(GLFWwindow* window, const double xpos, const double yPos) {
    static double lastX = xpos;
    static double lastY = yPos;
    const auto lx = static_cast<float>(lastX / WINDOW_WIDTH * 3.0 - 1.5);
    const auto ly = static_cast<float>(1.5 - lastY / WINDOW_HEIGHT * 3.0);
    const auto deltaX = static_cast<float>(xpos - lastX);
    const auto deltaY = static_cast<float>(yPos - lastY);
    const auto x = static_cast<float>(xpos / WINDOW_WIDTH * 3.0 - 1.5);
    const auto y = static_cast<float>(1.5 - yPos / WINDOW_HEIGHT * 3.0);
    if (mouseLeftDown && selected != 0) {
        const float moveX = deltaX / WINDOW_WIDTH * 3.0f;
        const float moveY = -deltaY / WINDOW_HEIGHT * 3.0f;
        const float distToTriangle = sqrtf((trianglePosX - x) * (trianglePosX - x) +
                                   (trianglePosY - y) * (trianglePosY - y));
        const float distToCircle = sqrtf((circlePosX - x) * (circlePosX - x) +
                                 (circlePosY - y) * (circlePosY - y));
        // 平移
        if (selected == Triangle&&distToTriangle <= 0.3f&&((lockType.first&&!lockType.second)||!lockType.first)) {
            trianglePosX += moveX;
            trianglePosY += moveY;
            lockType.first = true;
            lockType.second = Translate;
        } else if (selected == Circle&&distToCircle <= 0.2f&&((lockType.first&&!lockType.second)||!lockType.first)) {
            circlePosX += moveX;
            circlePosY += moveY;
            lockType.first = true;
            lockType.second = Translate;
        }
        //旋转
        else if ((lockType.first&&lockType.second)||!lockType.first){
            constexpr float rotationSpeed = 0.3f;
            const float rotationX = deltaX * rotationSpeed;
            const float rotationY = deltaY * rotationSpeed;
            if (selected == 1) {
                triangleAngleX += (lx-trianglePosX)*(y-trianglePosY)-(ly-trianglePosY)*(x-trianglePosX)>0?abs(rotationX):-abs(rotationX);
                triangleAngleY += (lx-trianglePosX)*(y-trianglePosY)-(ly-trianglePosY)*(x-trianglePosX)>0?abs(rotationY):-abs(rotationY);
            } else if (selected == 2) {
                CircleAngleX += (lx-circlePosX)*(y-circlePosY)-(ly-circlePosY)*(x-circlePosX)>0?abs(rotationX):-abs(rotationX);
                CircleAngleY += (lx-circlePosX)*(y-circlePosY)-(ly-circlePosY)*(x-circlePosX)>0?abs(rotationY):-abs(rotationY);
            }
            lockType.first = true;
            lockType.second = Rotate;
        }
    }
    else {
        lockType.first=false;
    }
    lastX = xpos;
    lastY = yPos;
}
//Esc推出
void ifQuit(GLFWwindow* window) {
    if (glfwGetKey(window, GLFW_KEY_ESCAPE) == GLFW_PRESS) {
        glfwSetWindowShouldClose(window, GLFW_TRUE);
    }
}

int main() {
    // 初始化GLFW
    if (!glfwInit()) {
        cerr << "Failed to initialize GLFW" << endl;
        return -1;
    }
    glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR, 3);
    glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR, 1);
    // 创建窗口
    const auto window = glfwCreateWindow(WINDOW_WIDTH, WINDOW_HEIGHT,
        "按中部平移 按边缘旋转 Esc退出", nullptr, nullptr);
    if (!window) {
        cerr << "Failed to create GLFW window" << endl;
        glfwTerminate();
        return -1;
    }
    glfwMakeContextCurrent(window);
    // 设置回调函数
    glfwSetFramebufferSizeCallback(window, framebuffer_size_callback);
    glfwSetMouseButtonCallback(window, mouse_button_callback);
    glfwSetCursorPosCallback(window, cursor_position_callback);

    while (!glfwWindowShouldClose(window)) {
        render();
        glfwSwapBuffers(window);
        glfwPollEvents();
        ifQuit(window);
    }
    glfwTerminate();
    return 0;
}