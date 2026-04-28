#include <glad/glad.h>  // 1. 替换 GLEW 头文件为 GLAD 头文件
#include <GLFW/glfw3.h>
#include <glm/glm.hpp>
#include <glm/gtc/matrix_transform.hpp>
#include <glm/gtc/type_ptr.hpp>
#include <iostream>
#include <vector>

// 顶点着色器源码（无修改）
const char* vertexShaderSource = R"(
    #version 330 core
    layout (location = 0) in vec3 aPos;
    layout (location = 1) in vec3 aColor;

    uniform mat4 model;
    uniform mat4 view;
    uniform mat4 projection;

    out vec3 ourColor;

    void main()
    {
        gl_Position = projection * view * model * vec4(aPos, 1.0);
        ourColor = aColor;
    }
)";

// 片段着色器源码（无修改）
const char* fragmentShaderSource = R"(
    #version 330 core
    in vec3 ourColor;
    out vec4 FragColor;

    void main()
    {
        FragColor = vec4(ourColor, 1.0);
    }
)";

// 检查着色器编译错误（无修改）
static void checkShaderCompileErrors(GLuint shader, const std::string& type) {
    GLint success;
    GLchar infoLog[1024];
    if (type != "PROGRAM") {
        glGetShaderiv(shader, GL_COMPILE_STATUS, &success);
        if (!success) {
            glGetShaderInfoLog(shader, 1024, NULL, infoLog);
            std::cerr << "着色器编译错误 (" << type << "):\n" << infoLog << std::endl;
        }
    }
    else {
        glGetProgramiv(shader, GL_LINK_STATUS, &success);
        if (!success) {
            glGetProgramInfoLog(shader, 1024, NULL, infoLog);
            std::cerr << "着色器程序链接错误:\n" << infoLog << std::endl;
        }
    }
}

// 形状基类（无修改）
class Shape {
protected:
    glm::vec2 position;
    float rotation;
    glm::vec3 color;
    bool isSelected;
    GLuint VAO, VBO;
    std::vector<float> vertices;
    int vertexCount;

public:
    Shape(glm::vec2 pos, glm::vec3 col)
        : position(pos), rotation(0.0f), color(col), isSelected(false) {
    }

    virtual ~Shape() {
        glDeleteVertexArrays(1, &VAO);
        glDeleteBuffers(1, &VBO);
    }

    virtual void create() = 0;

    void draw(GLuint shaderProgram) const {
        glm::mat4 model = glm::mat4(1.0f);
        model = glm::translate(model, glm::vec3(position.x, position.y, 0.0f));
        model = glm::rotate(model, glm::radians(rotation), glm::vec3(0.0f, 0.0f, 1.0f));

        GLuint modelLoc = glGetUniformLocation(shaderProgram, "model");
        glUniformMatrix4fv(modelLoc, 1, GL_FALSE, glm::value_ptr(model));

        glBindVertexArray(VAO);
        glDrawArrays(GL_TRIANGLES, 0, vertexCount);
        glBindVertexArray(0);
    }

    virtual bool isPointInside(glm::vec2 point) = 0;
    void move(glm::vec2 delta) { position += delta; }
    void rotate(float angle) { rotation += angle; }
    void select() { isSelected = true; }
    void deselect() { isSelected = false; }
    bool getSelected() const { return isSelected; }
    glm::vec2 getPosition() const { return position; }
};

// 三角形类（无修改）
class Triangle : public Shape {
public:
    Triangle(glm::vec2 pos, glm::vec3 col) : Shape(pos, col) { create(); }

    void create() override {
        vertices = {
            -0.2f, -0.2f, 0.0f, color.r, color.g, color.b,
             0.2f, -0.2f, 0.0f, color.r, color.g, color.b,
             0.0f,  0.2f, 0.0f, color.r, color.g, color.b
        };
        vertexCount = 3;

        glGenVertexArrays(1, &VAO);
        glGenBuffers(1, &VBO);

        glBindVertexArray(VAO);
        glBindBuffer(GL_ARRAY_BUFFER, VBO);
        glBufferData(GL_ARRAY_BUFFER, vertices.size() * sizeof(float), vertices.data(), GL_STATIC_DRAW);

        glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 6 * sizeof(float), (void*)0);
        glEnableVertexAttribArray(0);
        glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, 6 * sizeof(float), (void*)(3 * sizeof(float)));
        glEnableVertexAttribArray(1);

        glBindBuffer(GL_ARRAY_BUFFER, 0);
        glBindVertexArray(0);
    }

    bool isPointInside(glm::vec2 point) override {
        return (point.x >= position.x - 0.2f && point.x <= position.x + 0.2f &&
                point.y >= position.y - 0.2f && point.y <= position.y + 0.2f);
    }
};

// 圆形类（无修改）
class Circle : public Shape {
private:
    const int segments = 100;

public:
    Circle(glm::vec2 pos, glm::vec3 col) : Shape(pos, col) { create(); }

    void create() override {
        vertices.clear();
        for (int i = 0; i < segments; i++) {
            float angle = 2.0f * 3.1415926f * float(i) / float(segments);
            float x = 0.2f * cosf(angle);
            float y = 0.2f * sinf(angle);
            vertices.push_back(x);
            vertices.push_back(y);
            vertices.push_back(0.0f);
            vertices.push_back(color.r);
            vertices.push_back(color.g);
            vertices.push_back(color.b);
        }
        vertexCount = segments;

        glGenVertexArrays(1, &VAO);
        glGenBuffers(1, &VBO);

        glBindVertexArray(VAO);
        glBindBuffer(GL_ARRAY_BUFFER, VBO);
        glBufferData(GL_ARRAY_BUFFER, vertices.size() * sizeof(float), vertices.data(), GL_STATIC_DRAW);

        glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 6 * sizeof(float), (void*)0);
        glEnableVertexAttribArray(0);
        glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, 6 * sizeof(float), (void*)(3 * sizeof(float)));
        glEnableVertexAttribArray(1);

        glBindBuffer(GL_ARRAY_BUFFER, 0);
        glBindVertexArray(0);
    }

    bool isPointInside(glm::vec2 point) override {
        float distance = glm::distance(point, position);
        return (distance <= 0.2f);
    }
};

// 鼠标状态（无修改）
struct MouseState {
    bool leftButtonDown;
    bool rightButtonDown;
    glm::vec2 lastPos;
    Shape* selectedShape;
    bool rotating;

    MouseState() : leftButtonDown(false), rightButtonDown(false), selectedShape(nullptr), rotating(false) {}
};

MouseState mouseState;
std::vector<Shape*> shapes;

// 鼠标回调函数（无修改）
static void mouse_callback(GLFWwindow* window, int button, int action, int mods) {
    if (button == GLFW_MOUSE_BUTTON_LEFT) {
        if (action == GLFW_PRESS) {
            mouseState.leftButtonDown = true;
            double xpos, ypos;
            glfwGetCursorPos(window, &xpos, &ypos);

            int width, height;
            glfwGetFramebufferSize(window, &width, &height);
            float x = (2.0f * xpos) / width - 1.0f;
            float y = 1.0f - (2.0f * ypos) / height;
            glm::vec2 mousePos(x, y);

            mouseState.selectedShape = nullptr;
            for (auto it = shapes.rbegin(); it != shapes.rend(); ++it) {
                if ((*it)->isPointInside(mousePos)) {
                    mouseState.selectedShape = *it;
                    shapes.erase(std::next(it).base());
                    shapes.push_back(mouseState.selectedShape);
                    break;
                }
            }
            mouseState.lastPos = mousePos;
        }
        else if (action == GLFW_RELEASE) {
            mouseState.leftButtonDown = false;
            mouseState.selectedShape = nullptr;
        }
    }
    else if (button == GLFW_MOUSE_BUTTON_RIGHT) {
        if (action == GLFW_PRESS) {
            mouseState.rightButtonDown = true;
            double xpos, ypos;
            glfwGetCursorPos(window, &xpos, &ypos);

            int width, height;
            glfwGetFramebufferSize(window, &width, &height);
            float x = (2.0f * xpos) / width - 1.0f;
            float y = 1.0f - (2.0f * ypos) / height;
            glm::vec2 mousePos(x, y);

            mouseState.selectedShape = nullptr;
            for (auto it = shapes.rbegin(); it != shapes.rend(); ++it) {
                if ((*it)->isPointInside(mousePos)) {
                    mouseState.selectedShape = *it;
                    shapes.erase(std::next(it).base());
                    shapes.push_back(mouseState.selectedShape);
                    mouseState.rotating = true;
                    break;
                }
            }
            mouseState.lastPos = mousePos;
        }
        else if (action == GLFW_RELEASE) {
            mouseState.rightButtonDown = false;
            mouseState.selectedShape = nullptr;
            mouseState.rotating = false;
        }
    }
}

// 鼠标移动回调函数（无修改）
static void cursor_position_callback(GLFWwindow* window, double xpos, double yPos) {
    if (mouseState.leftButtonDown || mouseState.rightButtonDown) {
        int width, height;
        glfwGetFramebufferSize(window, &width, &height);
        float x = (2.0f * xpos) / width - 1.0f;
        float y = 1.0f - (2.0f * yPos) / height;
        glm::vec2 currentPos(x, y);

        glm::vec2 delta = currentPos - mouseState.lastPos;

        if (mouseState.selectedShape) {
            if (mouseState.leftButtonDown && !mouseState.rotating) {
                mouseState.selectedShape->move(delta);
            }
            else if (mouseState.rightButtonDown && mouseState.rotating) {
                glm::vec2 center = mouseState.selectedShape->getPosition();
                glm::vec2 prevDir = mouseState.lastPos - center;
                glm::vec2 currDir = currentPos - center;

                float crossZ = prevDir.x * currDir.y - prevDir.y * currDir.x;
                float angle = glm::degrees(atan2(crossZ, glm::dot(prevDir, currDir)));
                mouseState.selectedShape->rotate(angle);
            }
        }
        mouseState.lastPos = currentPos;
    }
}

int main() {
    // 初始化 GLFW（无修改）
    if (!glfwInit()) {
        std::cerr << "GLFW 初始化失败" << std::endl;
        return -1;
    }

    // 配置 GLFW（无修改）
    glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR, 3);
    glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR, 3);
    glfwWindowHint(GLFW_OPENGL_PROFILE, GLFW_OPENGL_CORE_PROFILE);
    glfwWindowHint(GLFW_OPENGL_FORWARD_COMPAT, GL_TRUE); // macOS 必需

    // 创建窗口（无修改）
    GLFWwindow* window = glfwCreateWindow(800, 600, "OpenGL Shapes", nullptr, nullptr);
    if (!window) {
        std::cerr << "窗口创建失败" << std::endl;
        glfwTerminate();
        return -1;
    }
    glfwMakeContextCurrent(window);

    // 2. 移除 GLEW 初始化，添加 GLAD 加载逻辑
    // 加载 OpenGL 函数（依赖 GLFW 的 glfwGetProcAddress）
    if (!gladLoadGLLoader((GLADloadproc)glfwGetProcAddress)) {
        std::cerr << "GLAD 初始化失败" << std::endl;
        glfwTerminate();
        return -1;
    }

    // 设置鼠标回调（无修改）
    glfwSetMouseButtonCallback(window, mouse_callback);
    glfwSetCursorPosCallback(window, cursor_position_callback);

    // 创建着色器程序（无修改）
    GLuint vertexShader = glCreateShader(GL_VERTEX_SHADER);
    glShaderSource(vertexShader, 1, &vertexShaderSource, nullptr);
    glCompileShader(vertexShader);
    checkShaderCompileErrors(vertexShader, "VERTEX");

    GLuint fragmentShader = glCreateShader(GL_FRAGMENT_SHADER);
    glShaderSource(fragmentShader, 1, &fragmentShaderSource, nullptr);
    glCompileShader(fragmentShader);
    checkShaderCompileErrors(fragmentShader, "FRAGMENT");

    GLuint shaderProgram = glCreateProgram();
    glAttachShader(shaderProgram, vertexShader);
    glAttachShader(shaderProgram, fragmentShader);
    glLinkProgram(shaderProgram);
    checkShaderCompileErrors(shaderProgram, "PROGRAM");

    glDeleteShader(vertexShader);
    glDeleteShader(fragmentShader);

    // 创建形状（无修改）
    shapes.push_back(new Triangle(glm::vec2(-0.5f, 0.0f), glm::vec3(1.0f, 0.0f, 0.0f))); // 红色三角形
    shapes.push_back(new Circle(glm::vec2(0.5f, 0.0f), glm::vec3(0.0f, 0.0f, 1.0f)));    // 蓝色圆形

    // 设置投影矩阵和视图矩阵（无修改）
    glm::mat4 projection = glm::ortho(-1.0f, 1.0f, -1.0f, 1.0f, -1.0f, 1.0f);
    GLuint projectionLoc = glGetUniformLocation(shaderProgram, "projection");
    glUseProgram(shaderProgram);
    glUniformMatrix4fv(projectionLoc, 1, GL_FALSE, glm::value_ptr(projection));

    glm::mat4 view = glm::mat4(1.0f);
    GLuint viewLoc = glGetUniformLocation(shaderProgram, "view");
    glUniformMatrix4fv(viewLoc, 1, GL_FALSE, glm::value_ptr(view));

    // 启用深度测试（无修改）
    glEnable(GL_DEPTH_TEST);

    // 主循环（无修改）
    while (!glfwWindowShouldClose(window)) {
        if (glfwGetKey(window, GLFW_KEY_ESCAPE) == GLFW_PRESS)
            glfwSetWindowShouldClose(window, true);

        glClearColor(0.2f, 0.3f, 0.3f, 1.0f);
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);

        glUseProgram(shaderProgram);
        for (auto shape : shapes) {
            shape->draw(shaderProgram);
        }

        glfwSwapBuffers(window);
        glfwPollEvents();
    }

    // 清理资源（无修改）
    for (auto shape : shapes) {
        delete shape;
    }
    shapes.clear();

    glDeleteProgram(shaderProgram);
    glfwTerminate();
    return 0;
}