#include "glad/glad.h"

// 原有其他头文件（无修改）
#include <GLFW/glfw3.h>
#include <glm/glm.hpp>
#include <glm/gtc/matrix_transform.hpp>
#include <glm/gtc/type_ptr.hpp>
#include <vector>
#include <random>
#include <iostream>
#include<Windows.h>
extern "C" {
    __declspec(dllexport) DWORD NvOptimusEnablement = 1;
}

auto vertexShaderSource = R"(
    #version 330 core
    layout (location = 0) in vec3 aPos;
    layout (location = 1) in vec4 aColor;
    uniform mat4 model;
    uniform mat4 view;
    uniform mat4 projection;
    out vec4 color;
    void main()
    {
        gl_Position = projection * view * model * vec4(aPos, 1.0);
        color = aColor;
    }
)";

auto fragmentShaderSource = R"(
    #version 330 core
    in vec4 color;
    out vec4 FragColor;
    void main()
    {
        FragColor = color;
    }
)";

auto computeShaderSource = R"(
    #version 430 core

    layout(local_size_x = 256) in;

    struct Particle {
        vec3 position;
        vec3 velocity;
        vec4 color;
        float mass;
        float lifetime;
        float padding[2];
    };

    layout(std430, binding = 0) buffer Particles {
        Particle particles[];
    };

    uniform float deltaTime;
    uniform vec3 gravity;
    uniform vec3 center;
    uniform float time;

    void main() {
        uint index = gl_GlobalInvocationID.x;

        // 更新粒子位置和速度
        particles[index].velocity += gravity * deltaTime;
        particles[index].position += particles[index].velocity * deltaTime;

        // 复杂力场效果
        vec3 toCenter = center - particles[index].position;
        float dist = length(toCenter);
        if (dist > 0.1) {
            vec3 force = toCenter * (10.0 / (dist * dist));
            particles[index].velocity += force * deltaTime;
        }

        // 流体阻力
        particles[index].velocity *= 0.995;

        // 周期性重置粒子
        particles[index].lifetime -= deltaTime;
        if (particles[index].lifetime <= 0.0) {
            float angle = time * 0.5 + index * 0.01;
            float radius = 2.0 + sin(time * 0.3 + index * 0.02) * 0.5;
            particles[index].position = vec3(
                cos(angle) * radius,
                sin(time * 0.4 + index * 0.005) * 0.5,
                sin(angle) * radius
            );

            // 随机速度
            particles[index].velocity = vec3(
                (sin(time * 0.7 + index * 0.03) * 0.5 + 0.5) * 0.01,
                (cos(time * 0.6 + index * 0.04) * 0.5 + 0.5) * 0.01,
                (sin(time * 0.8 + index * 0.05) * 0.5 + 0.5) * 0.01
            );

            // 随机颜色
            particles[index].color = vec4(
                sin(index * 0.001 + time * 0.2) * 0.5 + 0.5,
                cos(index * 0.002 + time * 0.3) * 0.5 + 0.5,
                sin(index * 0.003 + time * 0.4) * 0.5 + 0.5,
                1.0
            );
            particles[index].lifetime = 5.0 + sin(index * 0.001) * 2.0;
        }
    }
)";
// 粒子系统类（无修改）
class ParticleSystem {
private:
    GLuint particleBuffer{};
    GLuint shaderProgram{};
    GLuint computeProgram{};
    GLuint vao{}, vbo{};
    std::vector<double> particleData;
    unsigned int numParticles;

    // 粒子属性（无修改）
    struct Particle {
        glm::vec3 position;
        glm::vec3 velocity;
        glm::vec4 color;
        double mass;
        double lifetime;
    };

public:
    explicit ParticleSystem(const unsigned int count) : numParticles(count) {
        // 初始化粒子（无修改）
        std::vector<Particle> particles(numParticles);
        std::random_device rd;
        std::mt19937 gen(rd());
        std::uniform_real_distribution<> dis(-1.0, 1.0);

        for (unsigned int i = 0; i < numParticles; i++) {
            particles[i].position = glm::vec3(dis(gen), dis(gen), dis(gen));
            particles[i].velocity = glm::vec3(dis(gen) * 0.01, dis(gen) * 0.01, dis(gen) * 0.01);
            particles[i].color = glm::vec4(
                fabs(dis(gen)),
                fabs(dis(gen)),
                fabs(dis(gen)),
                1.0f
            );
            particles[i].mass = 1.0f;
            particles[i].lifetime = 10.0f * fabs(dis(gen));
        }

        // 创建粒子缓冲区（无修改）
        glGenBuffers(1, &particleBuffer);
        glBindBuffer(GL_SHADER_STORAGE_BUFFER, particleBuffer);
        glBufferData(GL_SHADER_STORAGE_BUFFER, numParticles * sizeof(Particle), particles.data(), GL_DYNAMIC_DRAW);
        glBindBufferBase(GL_SHADER_STORAGE_BUFFER, 0, particleBuffer);
        glBindBuffer(GL_SHADER_STORAGE_BUFFER, 0);

        // 创建VAO和VBO（无修改）
        glGenVertexArrays(1, &vao);
        glGenBuffers(1, &vbo);

        glBindVertexArray(vao);
        glBindBuffer(GL_ARRAY_BUFFER, vbo);
        glBufferData(GL_ARRAY_BUFFER, numParticles * sizeof(Particle), nullptr, GL_DYNAMIC_DRAW);

        // 设置顶点属性（无修改）
        // 位置属性
        glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, sizeof(Particle), (void*)0);
        glEnableVertexAttribArray(0);
        // 颜色属性
        glVertexAttribPointer(1, 4, GL_FLOAT, GL_FALSE, sizeof(Particle), (void*)offsetof(Particle, color));
        glEnableVertexAttribArray(1);

        glBindBuffer(GL_ARRAY_BUFFER, 0);
        glBindVertexArray(0);

        // 创建着色器程序（无修改）
        createShaders();
    }

    ~ParticleSystem() {
        // 资源清理（无修改）
        glDeleteBuffers(1, &particleBuffer);
        glDeleteVertexArrays(1, &vao);
        glDeleteBuffers(1, &vbo);
        glDeleteProgram(shaderProgram);
        glDeleteProgram(computeProgram);
    }

    void createShaders() {
        // 创建渲染着色器（无修改）
        GLuint vertexShader = glCreateShader(GL_VERTEX_SHADER);
        glShaderSource(vertexShader, 1, &vertexShaderSource, nullptr);
        glCompileShader(vertexShader);

        GLuint fragmentShader = glCreateShader(GL_FRAGMENT_SHADER);
        glShaderSource(fragmentShader, 1, &fragmentShaderSource, nullptr);
        glCompileShader(fragmentShader);

        shaderProgram = glCreateProgram();
        glAttachShader(shaderProgram, vertexShader);
        glAttachShader(shaderProgram, fragmentShader);
        glLinkProgram(shaderProgram);

        glDeleteShader(vertexShader);
        glDeleteShader(fragmentShader);

        // 创建计算着色器（无修改）
        GLuint computeShader = glCreateShader(GL_COMPUTE_SHADER);
        glShaderSource(computeShader, 1, &computeShaderSource, nullptr);
        glCompileShader(computeShader);

        computeProgram = glCreateProgram();
        glAttachShader(computeProgram, computeShader);
        glLinkProgram(computeProgram);

        glDeleteShader(computeShader);
    }

    void update(const float deltaTime, const float totalTime) const {
        // 计算着色器更新粒子（无修改）
        glUseProgram(computeProgram);

        // 设置计算着色器统一变量（无修改）
        GLint deltaTimeLoc = glGetUniformLocation(computeProgram, "deltaTime");
        GLint gravityLoc = glGetUniformLocation(computeProgram, "gravity");
        GLint centerLoc = glGetUniformLocation(computeProgram, "center");
        GLint timeLoc = glGetUniformLocation(computeProgram, "time");

        glUniform1f(deltaTimeLoc, deltaTime);
        glUniform3f(gravityLoc, 0.0f, -0.001f, 0.0f);
        glUniform3f(centerLoc, 0.0f, 0.0f, 0.0f);
        glUniform1f(timeLoc, totalTime);

        // 绑定粒子缓冲区（无修改）
        glBindBufferBase(GL_SHADER_STORAGE_BUFFER, 0, particleBuffer);

        // 执行计算着色器（无修改）
        unsigned int numGroups = (numParticles + 255) / 256;
        glDispatchCompute(numGroups, 1, 1);

        // 确保计算完成（无修改）
        glMemoryBarrier(GL_SHADER_STORAGE_BARRIER_BIT);

        // 解绑缓冲区（无修改）
        glBindBufferBase(GL_SHADER_STORAGE_BUFFER, 0, 0);
    }

    void render(const glm::mat4& view, const glm::mat4& projection) const{
        // 渲染粒子（无修改）
        glUseProgram(shaderProgram);

        // 设置统一变量（无修改）
        auto model = glm::mat4(1.0f);
        const GLint modelLoc = glGetUniformLocation(shaderProgram, "model");
        const GLint viewLoc = glGetUniformLocation(shaderProgram, "view");
        const GLint projectionLoc = glGetUniformLocation(shaderProgram, "projection");

        glUniformMatrix4fv(modelLoc, 1, GL_FALSE, glm::value_ptr(model));
        glUniformMatrix4fv(viewLoc, 1, GL_FALSE, glm::value_ptr(view));
        glUniformMatrix4fv(projectionLoc, 1, GL_FALSE, glm::value_ptr(projection));

        glBindVertexArray(vao);

        // 更新VBO数据
        glBindBuffer(GL_ARRAY_BUFFER, vbo);
        glBindBuffer(GL_COPY_READ_BUFFER, particleBuffer);
        glCopyBufferSubData(GL_COPY_READ_BUFFER, GL_ARRAY_BUFFER, 0, 0, numParticles * sizeof(Particle));

        // 绘制粒子
        glDrawArrays(GL_POINTS, 0, numParticles);

        // 解绑
        glBindBuffer(GL_ARRAY_BUFFER, 0);
        glBindBuffer(GL_COPY_READ_BUFFER, 0);
        glBindVertexArray(0);
    }
};
// 错误回调函数
static void error_callback(int error, const char* description) {
    std::cerr << "Error: " << description << std::endl;
}
// 键盘回调函数（无修改）
static void ifQuit(GLFWwindow* window, int key, int scancode, int action, int mods) {
    if (key == GLFW_KEY_ESCAPE && action == GLFW_PRESS)
        glfwSetWindowShouldClose(window, true);
}
int main() {
    // 初始化GLFW
    if (!glfwInit()) {
        std::cerr << "Failed to initialize GLFW" << std::endl;
        return -1;
    }
    // 设置OpenGL版本和配置
    glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR, 4);
    glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR, 3);
    glfwWindowHint(GLFW_OPENGL_PROFILE, GLFW_OPENGL_CORE_PROFILE);
    // 创建窗口
    GLFWwindow* window = glfwCreateWindow(1920, 1080, "GPU Stress Test - OpenGL Particle System", nullptr, nullptr);
    if (!window) {
        std::cerr << "Failed to create GLFW window" << std::endl;
        glfwTerminate();
        return -1;
    }
    // 绑定上下文并设置回调（无修改）
    glfwMakeContextCurrent(window);
    glfwSetErrorCallback(error_callback);
    glfwSetKeyCallback(window, ifQuit);

    if (!gladLoadGLLoader((GLADloadproc)glfwGetProcAddress)) {
        std::cerr << "Failed to initialize GLAD" << std::endl;
        glfwDestroyWindow(window);
        glfwTerminate();
        return -1;
    }

    std::cout << "OpenGL version: " << glGetString(GL_VERSION) << std::endl;
    std::cout << "GLSL version: " << glGetString(GL_SHADING_LANGUAGE_VERSION) << std::endl;
    std::cout << "Renderer: " << glGetString(GL_RENDERER) << std::endl;
    std::cout << "Vendor: " << glGetString(GL_VENDOR) << std::endl;

    // 设置视口
    glViewport(0, 0, 1920, 1080);

    // 启用OpenGL特性（无修改）
    glEnable(GL_DEPTH_TEST);       // 深度测试
    glEnable(GL_BLEND);            // 混合（透明粒子）
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA); // 混合因子
    glEnable(GL_PROGRAM_POINT_SIZE); // 支持可编程点大小

    // 创建粒子系统（150万粒子，无修改）
    ParticleSystem particleSystem(1500000);

    // 摄像机初始设置（无修改）
    glm::vec3 cameraPos = glm::vec3(0.0f, 0.0f, 7.0f);
    glm::vec3 cameraFront = glm::vec3(0.0f, 0.0f, -1.0f);
    glm::vec3 cameraUp = glm::vec3(0.0f, 1.0f, 0.0f);
    // 投影矩阵（透视投影，无修改）
    glm::mat4 projection = glm::perspective(glm::radians(45.0f), 1920.0f / 1080.0f, 0.1f, 100.0f);
    // 计时变量（无修改）
    double lastTime = glfwGetTime();
    double totalTime = 0.0f;

    // 主循环（无修改）
    while (!glfwWindowShouldClose(window)) {
        // 计算时间增量（无修改）
        double currentTime = glfwGetTime();
        double deltaTime = currentTime - lastTime;
        lastTime = currentTime;
        totalTime += deltaTime;

        // 处理输入事件（无修改）
        glfwPollEvents();

        // 清空缓冲区（无修改）
        glClearColor(0.0f, 0.0f, 0.0f, 1.0f);
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);

        // 1. 计算着色器更新粒子（GPU并行计算）
        particleSystem.update(static_cast<float>(deltaTime), static_cast<float>(totalTime));

        // 2. 相机绕原点旋转（无修改）
        double radius = 7.0f;
        double camX = sin(totalTime) * radius;
        double camZ = cos(totalTime) * radius;
        cameraPos = glm::vec3(camX, 0.0f, camZ);
        glm::vec3 target = glm::vec3(0.0f, 0.0f, 0.0f); // 看向原点
        glm::mat4 view = glm::lookAt(cameraPos, target, cameraUp);

        // 3. 渲染粒子（无修改）
        particleSystem.render(view, projection);

        // 交换双缓冲区（无修改）
        glfwSwapBuffers(window);
    }

    // 清理资源（无修改）
    glfwDestroyWindow(window);
    glfwTerminate();
    return 0;
}