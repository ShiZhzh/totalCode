
/*
    实验0，绘制三角形和圆形，实现鼠标控制的移动和旋转
*/
#include<glad/glad.h>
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
float circlePosX = -0.43f;//圆形标准X
float circlePosY = 0.25f;//圆形标准Y
// 添加着色器程序和缓冲区对象
unsigned int shaderProgram;
unsigned int circleVAO, circleVBO;
unsigned int triangleVAO, triangleVBO;
// 顶点着色器代码
auto vertexShaderSource = "#version 330 core\n"
    "layout (location = 0) in vec3 aPos;\n"
    "layout (location = 1) in vec3 aColor;\n"
    "uniform mat4 transform;\n"
    "out vec3 ourColor;\n"
    "void main()\n"
    "{\n"
    "   gl_Position = transform * vec4(aPos, 1.0);\n"
    "   ourColor = aColor;\n"
    "}\0";
// 片段着色器代码
auto fragmentShaderSource = "#version 330 core\n"
    "in vec3 ourColor;\n"
    "out vec4 FragColor;\n"
    "void main()\n"
    "{\n"
    "   FragColor = vec4(ourColor, 1.0f);\n"
    "}\0";
// 编译着色器
unsigned int compileShader(const unsigned int type, const char* source) {
    const unsigned int shader = glCreateShader(type);
    glShaderSource(shader, 1, &source, nullptr);
    glCompileShader(shader);

    int success;
    char infoLog[512];
    glGetShaderiv(shader, GL_COMPILE_STATUS, &success);
    if (!success) {
        glGetShaderInfoLog(shader, 512, nullptr, infoLog);
        cout << "ERROR::SHADER::COMPILATION_FAILED\n" << infoLog << endl;
    }
    return shader;
}

// 创建着色器程序
void createShaderProgram() {
    const unsigned int vertexShader = compileShader(GL_VERTEX_SHADER, vertexShaderSource);
    const unsigned int fragmentShader = compileShader(GL_FRAGMENT_SHADER, fragmentShaderSource);

    shaderProgram = glCreateProgram();
    glAttachShader(shaderProgram, vertexShader);
    glAttachShader(shaderProgram, fragmentShader);
    glLinkProgram(shaderProgram);

    int success;
    char infoLog[512];
    glGetProgramiv(shaderProgram, GL_LINK_STATUS, &success);
    if (!success) {
        glGetProgramInfoLog(shaderProgram, 512, nullptr, infoLog);
        cout << "ERROR::SHADER::PROGRAM::LINKING_FAILED\n" << infoLog << endl;
    }

    glDeleteShader(vertexShader);
    glDeleteShader(fragmentShader);
}

// 初始化圆形数据
void initCircle() {
    constexpr int segments = 1000;
    vector<float> vertices;

    // 中心点
    vertices.insert(vertices.end(), {0.0f, 0.0f, 0.0f, 0.5f, 0.5f, 0.5f});

    for (int i = 0; i <= segments; i++) {
        const float theta = 2.0f * PI * static_cast<float>(i) / static_cast<float>(segments);
        const float x = 0.25f * cosf(theta);
        const float y = 0.25f * sinf(theta);

        // 保持原有的渐变颜色逻辑
        float r = static_cast<float>(abs(pow(sinf(theta)*cosf(theta),0.5)));
        float g = static_cast<float>(abs(pow(sinf(theta)-cosf(theta),0.5)));
        float b = static_cast<float>(abs(pow(sinf(theta)+cosf(theta),0.5)));

        vertices.insert(vertices.end(), {x, y, 0.0f, r, g, b});
    }

    glGenVertexArrays(1, &circleVAO);
    glGenBuffers(1, &circleVBO);

    glBindVertexArray(circleVAO);
    glBindBuffer(GL_ARRAY_BUFFER, circleVBO);
    glBufferData(GL_ARRAY_BUFFER, vertices.size() * sizeof(float), vertices.data(), GL_STATIC_DRAW);

    // 位置属性
    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 6 * sizeof(float), static_cast<void *>(nullptr));
    glEnableVertexAttribArray(0);
    // 颜色属性
    glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, 6 * sizeof(float), reinterpret_cast<void *>(3 * sizeof(float)));
    glEnableVertexAttribArray(1);

    glBindBuffer(GL_ARRAY_BUFFER, 0);
    glBindVertexArray(0);
}

// 初始化三角形数据（彩色三角形）
void initTriangle() {
    constexpr float vertices[] = {
        // 位置              // 颜色
         0.0f,  0.5f, 0.0f,  1.0f, 0.0f, 0.0f,  // 顶点 - 红色
        -0.433f, -0.25f, 0.0f,  0.0f, 1.0f, 0.0f,  // 左下 - 绿色
         0.433f, -0.25f, 0.0f,  0.0f, 0.0f, 1.0f   // 右下 - 蓝色
    };

    glGenVertexArrays(1, &triangleVAO);
    glGenBuffers(1, &triangleVBO);

    glBindVertexArray(triangleVAO);
    glBindBuffer(GL_ARRAY_BUFFER, triangleVBO);
    glBufferData(GL_ARRAY_BUFFER, sizeof(vertices), vertices, GL_STATIC_DRAW);

    // 位置属性
    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 6 * sizeof(float), static_cast<void *>(nullptr));
    glEnableVertexAttribArray(0);
    // 颜色属性
    glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, 6 * sizeof(float), reinterpret_cast<void *>(3 * sizeof(float)));
    glEnableVertexAttribArray(1);

    glBindBuffer(GL_ARRAY_BUFFER, 0);
    glBindVertexArray(0);
}

// 矩阵乘法辅助函数
void multiplyMatrix(float result[16], const float a[16], const float b[16]) {
    for (int i = 0; i < 4; i++) {
        for (int j = 0; j < 4; j++) {
            result[i * 4 + j] = 0;
            for (int k = 0; k < 4; k++) {
                result[i * 4 + j] += a[i * 4 + k] * b[k * 4 + j];
            }
        }
    }
}

// 创建变换矩阵
void createTransform(float transform[16], float x, float y, float rotation) {
    // 单位矩阵
    float identity[16] = {
        1, 0, 0, 0,
        0, 1, 0, 0,
        0, 0, 1, 0,
        0, 0, 0, 1
    };

    // 平移矩阵
    const float translation[16] = {
        1, 0, 0, x,
        0, 1, 0, y,
        0, 0, 1, 0,
        0, 0, 0, 1
    };

    // 旋转矩阵
    const float cosR = cosf(rotation * PI / 180.0f);
    const float sinR = sinf(rotation * PI / 180.0f);
    const float rotationMatrix[16] = {
        cosR, -sinR, 0, 0,
        sinR,  cosR, 0, 0,
        0,     0,    1, 0,
        0,     0,    0, 1
    };

    float temp[16];
    multiplyMatrix(temp, translation, rotationMatrix);
    memcpy(transform, temp, sizeof(float) * 16);
}

// 绘制圆形
void drawCircle(const float centerX, const float centerY, const float radius, const float rotation) {
    float transform[16];
    createTransform(transform, centerX, centerY, rotation);

    glUseProgram(shaderProgram);
    const unsigned int transformLoc = glGetUniformLocation(shaderProgram, "transform");
    glUniformMatrix4fv(transformLoc, 1, GL_FALSE, transform);

    glBindVertexArray(circleVAO);
    glDrawArrays(GL_TRIANGLE_FAN, 0, 1002); // 中心点 + 1001个边界点
}

// 绘制三角形
void drawTriangle(const float centerX, const float centerY, const float rotation) {
    float transform[16];
    createTransform(transform, centerX, centerY, rotation);

    glUseProgram(shaderProgram);
    const unsigned int transformLoc = glGetUniformLocation(shaderProgram, "transform");
    glUniformMatrix4fv(transformLoc, 1, GL_FALSE, transform);

    glBindVertexArray(triangleVAO);
    glDrawArrays(GL_TRIANGLES, 0, 3);
}

// 渲染函数
void render() {
    glClearColor(0.37f, 0.62f, 0.63f, 1.0f);
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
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
    glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR, 3);
    glfwWindowHint(GLFW_OPENGL_PROFILE, GLFW_OPENGL_CORE_PROFILE);

    // 创建窗口
    const auto window = glfwCreateWindow(WINDOW_WIDTH, WINDOW_HEIGHT,
        "按中部平移 按边缘旋转 Esc退出", nullptr, nullptr);
    if (!window) {
        cerr << "Failed to create GLFW window" << endl;
        glfwTerminate();
        return -1;
    }
    glfwMakeContextCurrent(window);
    // 初始化GLAD
    if (!gladLoadGLLoader(reinterpret_cast<GLADloadproc>(glfwGetProcAddress))) {
        cerr << "Failed to initialize GLAD" << endl;
        return -1;
    }
    // 创建着色器程序和初始化数据
    createShaderProgram();
    initCircle();
    initTriangle();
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
    // 清理资源
    glDeleteVertexArrays(1, &circleVAO);
    glDeleteVertexArrays(1, &triangleVAO);
    glDeleteBuffers(1, &circleVBO);
    glDeleteBuffers(1, &triangleVBO);
    glDeleteProgram(shaderProgram);

    glfwTerminate();
    return 0;
}