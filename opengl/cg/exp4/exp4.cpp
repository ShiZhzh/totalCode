// - 左键添加/拖拽控制点，右键删除控制点
// - 按 B 在 Bézier / B-Spline 间切换
// - 按 [ / ] 或 - / = 调整 B-Spline 次数
// - 使用 de Casteljau 与 de Boor 算法评估曲线

#include <GLFW/glfw3.h>
#include <GL/gl.h>
#include <vector>
#include <cmath>
#include <algorithm>
#include <iostream>

using namespace std;

#define WINDOW_WIDTH 1536
#define WINDOW_HEIGHT 1024

// 控制点结构
struct Pt { double x, y; };

// 全局状态
static vector<Pt> g_ctrl;          // 控制点集合（点击添加/右键删除/拖拽移动）
static bool g_isBezier = true;      // true: Bézier；false: B 样条
static int  g_degree = 3;           // B 样条次数 p（阶数=次数+1）
static bool g_dragging = false;     // 是否正在拖拽控制点
static int  g_dragIdx = -1;         // 被拖拽的控制点索引
static double g_pickRadius = 12.0;  // 命中半径（像素）
static int  g_fbW = WINDOW_WIDTH, g_fbH = WINDOW_HEIGHT; // 当前 framebuffer 尺寸

// 窗口像素 -> 世界坐标
// - 考虑 framebuffer 尺寸与固定世界尺寸的缩放关系
static Pt win2world(const double xPos, const double yPos) {
    // 以 framebuffer 尺寸映射到固定世界宽高
    const double sx = static_cast<double>(WINDOW_WIDTH) / max(1, g_fbW);
    const double sy = static_cast<double>(WINDOW_HEIGHT) / max(1, g_fbH);
    // OpenGL 世界 y 向上，窗口 y 向下
    return Pt{ xPos * sx, (g_fbH - yPos) * sy };
}

// 计算两点间欧氏距离的平方
static double dist2(const Pt& a, const Pt& b) {
    const double dx = a.x - b.x, dy = a.y - b.y;
    return dx*dx + dy*dy;
}

// 在命中半径内查找最近的控制点；未命中返回 -1
static int findNearestCtrl(const Pt& p, const double radius) {
    if (g_ctrl.empty()) return -1;
    const double r2 = radius * radius;
    int best = -1; double bestD = 1e100;
    for (int i = 0; i < static_cast<int>(g_ctrl.size()); ++i) {
        if (const double d = dist2(p, g_ctrl[i]); d <= r2 && d < bestD) { bestD = d; best = i; }
    }
    return best;
}

// 基础绘制：点与折线（控制点、控制多边形、曲线）
static void drawPoint(const Pt& p, float r, float g, float b, float size=8.f) {
    glColor3f(r,g,b);
    glPointSize(size);
    glBegin(GL_POINTS);
    glVertex2d(p.x, p.y);
    glEnd();
}
static void drawLineStrip(const vector<Pt>& pts, const float r, const float g, const float b, const float width=1.5f) {
    if (pts.size() < 2) return;
    glColor3f(r,g,b);
    glLineWidth(width);
    glBegin(GL_LINE_STRIP);
    for (const auto&[x, y] : pts) glVertex2d(x, y);
    glEnd();
}

// 使用 de Casteljau 算法评估 Bézier 曲线点
// - 输入：控制点序列 cps，参数 t ∈ [0,1]
// - 思想：沿相邻控制点做线性插值，逐层逼近，最终收敛为曲线点
static Pt castelJau(const vector<Pt>& cps, const double t) {
    vector<Pt> a = cps;            // 工作数组，逐层覆盖
    for (int k = 1; k < static_cast<int>(cps.size()); ++k) {          // 第 k 层
        for (int i = 0; i < static_cast<int>(cps.size())-k; ++i) {    // 层内插值
            // 线性插值：a[i] = (1-t)*a[i] + t*a[i+1]
            a[i].x = (1.0 - t) * a[i].x + t * a[i+1].x;
            a[i].y = (1.0 - t) * a[i].y + t * a[i+1].y;
        }
    }
    return a[0]; // 顶层结果
}

// 采样并绘制 Bézier 曲线
static void drawBezier(const vector<Pt>& cps) {
    if (cps.size() < 2) return;
    // 采样段数：随控制点数线性增加，并保证下限
    const int seg = max(200, static_cast<int>(cps.size())*40);
    vector<Pt> curve; curve.reserve(seg+1);
    for (int i = 0; i <= seg; ++i) {
        const double t = static_cast<double>(i) / seg; // 均匀参数化
        curve.push_back(castelJau(cps, t));
    }
    drawLineStrip(curve, 0.0f, 0.6f, 1.0f, 2.0f); // 蓝色曲线
}

// 构造 open uniform（开放均匀）B 样条结点向量 U
// - 首尾各重复 p+1 次，内部等距递增 1
// - 返回的有效参数区间为 [U[p], U[n+1]] = [0, s]
static vector<double> makeOpenUniform(const int nCtrl, const int p) {
    const int n = nCtrl - 1;                // 控制点最后索引
    const int m = n + p + 1;                // 结点最后索引
    vector<double> U(m+1, 0.0);
    if (n < p) return U;                    // 控制点不足以定义曲线
    const int s = n - p + 1;                // 内部段数（曲线段数量）
    // 首端重复 p+1 次
    for (int i = 0; i <= p; ++i) U[i] = 0.0;
    // 中间等距递增
    for (int i = p+1; i <= n; ++i) U[i] = static_cast<double>(i - p);
    // 尾端重复 p+1 次
    for (int i = n+1; i <= m; ++i) U[i] = static_cast<double>(s);
    return U;
}

// 在结点向量 U 中二分查找参数 u 所在的区间 [U[k], U[k+1])
static int findSpan(const int n, const int p, const double u, const vector<double>& U) {
    if (u >= U[n+1]) return n; // 右端点特殊处理（闭端包含）
    int low = p, high = n+1, mid = (low+high)/2;
    while (u < U[mid] || u >= U[mid+1]) {
        if(u < U[mid])
            high = mid;
        else
            low = mid;
        mid = (low+high)/2;
    }
    return mid;
}

// 使用 de Boor 算法评估 B 样条曲线点
// - 输入：控制点 cps，次数 p，结点向量 U，参数 u ∈ [U[p], U[n+1]]
// - 思想：在参数区间内自底向上进行递推插值，类似 Casteljau 的广义形式
static Pt deBoor(const vector<Pt>& cps, const int p, const vector<double>& U, const double u) {
    const int n = static_cast<int>(cps.size()) - 1;
    const int k = findSpan(n, p, u, U); // 找到活跃区间索引
    // 初始化工作数组 d[j] = P[k-p+j]（当前影响的 p+1 个控制点）
    vector<Pt> d(p+1);
    for (int j = 0; j <= p; ++j) d[j] = cps[k - p + j];
    // 自底向上递推
    for (int r = 1; r <= p; ++r) {
        for (int j = p; j >= r; --j) {
            const int i = k - p + j;
            const double denom = U[i + p - r + 1] - U[i];
            // alpha 为局部线性插值权重，处理 denom=0 的重结点情况
            const double alpha = denom == 0.0 ? 0.0 : (u - U[i]) / denom;
            d[j].x = (1.0 - alpha) * d[j-1].x + alpha * d[j].x;
            d[j].y = (1.0 - alpha) * d[j-1].y + alpha * d[j].y;
        }
    }
    return d[p]; // 顶层结果
}

// 采样并绘制 B 样条曲线
static void drawBSpline(const vector<Pt>& cps, const int p) {
    const int nCtrl = static_cast<int>(cps.size());
    if (nCtrl < p+1) return; // B 样条需要至少 p+1 个控制点
    const auto U = makeOpenUniform(nCtrl, p);
    const int n = nCtrl - 1;
    const double u0 = U[p], u1 = U[n+1]; // 有效参数区间
    const int seg = max(200, nCtrl*40);  // 采样密度
    vector<Pt> curve; curve.reserve(seg+1);
    for (int i = 0; i <= seg; ++i) {
        const double u = u0 + (u1 - u0) * static_cast<double>(i) / seg; // 均匀采样 u
        curve.push_back(deBoor(cps, p, U, u));
    }
    drawLineStrip(curve, 0.1f, 0.8f, 0.2f, 2.0f); // 绿色曲线
}

// 回调：窗口尺寸变化，更新视口与 framebuffer 尺寸
static void framebuffer_size_callback(GLFWwindow*, const int w, const int h) {
    g_fbW = max(1, w);
    g_fbH = max(1, h);
    glViewport(0, 0, g_fbW, g_fbH);
}

// 回调：鼠标按键（左键添加/拖拽，右键删除控制点；同时维护 B 样条次数上限）
static void mouse_button_callback(GLFWwindow* window, const int button, const int action, int) {
    double xPos, yPos; glfwGetCursorPos(window, &xPos, &yPos);
    const Pt p = win2world(xPos, yPos);

    if (button == GLFW_MOUSE_BUTTON_LEFT) {
        if (action == GLFW_PRESS) {
            if (const int idx = findNearestCtrl(p, g_pickRadius); idx >= 0) {
                g_dragging = true; g_dragIdx = idx; // 命中则进入拖拽
            } else {
                g_ctrl.push_back(p);               // 未命中则插入新控制点
                // B 样条次数不超过 n（控制点数-1），且至少为 1
                g_degree = min(g_degree, max(1, static_cast<int>(g_ctrl.size())-1));
            }
        } else if (action == GLFW_RELEASE) {
            g_dragging = false; g_dragIdx = -1;
        }
    } else if (button == GLFW_MOUSE_BUTTON_RIGHT && action == GLFW_PRESS) {
        if (const int idx = findNearestCtrl(p, g_pickRadius); idx >= 0) {
            g_ctrl.erase(g_ctrl.begin() + idx);    // 删除命中控制点
            g_degree = min(g_degree, max(1, static_cast<int>(g_ctrl.size())-1));
        }
    }
}

// 回调：鼠标移动（拖拽时更新控制点位置）
static void cursor_pos_callback(GLFWwindow*, const double xPos, const double yPos) {
    if (!g_dragging || g_dragIdx < 0 || g_dragIdx >= static_cast<int>(g_ctrl.size())) return;
    const Pt p = win2world(xPos, yPos);
    g_ctrl[g_dragIdx] = p;
}

// 回调：键盘（模式切换、次数调整、清空）
static void key_callback(GLFWwindow*, const int key, int, const int action, int) {
    if (action != GLFW_PRESS) return;
    switch (key) {
        case GLFW_KEY_B:
            g_isBezier = !g_isBezier;
            cout << (g_isBezier ? "Mode: Bezier\n" : "Mode: B-Spline\n");
            break;
        case GLFW_KEY_LEFT_BRACKET: // 降低次数
        case GLFW_KEY_MINUS:
            g_degree = max(1, g_degree - 1);
            cout << "B-Spline degree: " << g_degree << "\n";
            break;
        case GLFW_KEY_RIGHT_BRACKET: // 提高次数
        case GLFW_KEY_EQUAL:
            // 次数上限不超过控制点数-1，同时设定一个绝对上限 10
            g_degree = min(10, min(g_degree + 1, max(1, static_cast<int>(g_ctrl.size())-1)));
            cout << "B-Spline degree: " << g_degree << "\n";
            break;
        case GLFW_KEY_C:
            g_ctrl.clear(); g_dragging = false; g_dragIdx = -1;
            cout << "Cleared control points.\n";
            break;
        default: break;
    }
}

// 渲染：设置投影/模型矩阵与清屏，绘制控制多边形/控制点/曲线
static void render() {
    // 背景与清屏
    glClearColor(0.95f, 0.95f, 0.95f, 1.0f);
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);

    // 2D 正交投影（与 win2world 对应）
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    glOrtho(0, WINDOW_WIDTH, 0, WINDOW_HEIGHT, -1, 1);
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();

    // 基础渲染设置
    glDisable(GL_DEPTH_TEST);
    glEnable(GL_POINT_SMOOTH);
    glHint(GL_POINT_SMOOTH_HINT, GL_NICEST);

    // 控制多边形（灰色）
    if (g_ctrl.size() >= 2) drawLineStrip(g_ctrl, 0.6f, 0.6f, 0.6f, 1.0f);
    // 控制点（红色）
    for (const auto& p : g_ctrl) drawPoint(p, 1.0f, 0.2f, 0.2f, 8.0f);

    // 曲线
    if (g_isBezier) {
        drawBezier(g_ctrl);
    } else {
        drawBSpline(g_ctrl, g_degree);
    }
}

int main() {
    // 控制台操作说明
    cout << "操作说明:\n"
         << "- 左键点击: 插入控制点；左键拖拽: 移动控制点；右键: 删除控制点\n"
         << "- B: 切换 Bezier/B-Spline；[/]: 调整 B-Spline 次数；C: 清空\n";

    // 初始化 GLFW 与上下文
    if (!glfwInit()) { cerr << "Failed to initialize GLFW\n"; return -1; }
    glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR, 3);
    glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR, 1);

    GLFWwindow* window = glfwCreateWindow(WINDOW_WIDTH, WINDOW_HEIGHT,
        "Bezier / B-Spline (de Casteljau & de Boor)", nullptr, nullptr);
    if (!window) { cerr << "Failed to create GLFW window\n"; glfwTerminate(); return -1; }
    glfwMakeContextCurrent(window);

    // 回调注册
    glfwSetFramebufferSizeCallback(window, framebuffer_size_callback);
    glfwSetMouseButtonCallback(window, mouse_button_callback);
    glfwSetCursorPosCallback(window, cursor_pos_callback);
    glfwSetKeyCallback(window, key_callback);

    // 初始化 viewport
    glfwGetFramebufferSize(window, &g_fbW, &g_fbH);
    glViewport(0, 0, g_fbW, g_fbH);

    while (!glfwWindowShouldClose(window)) {
        // ESC 退出
        if (glfwGetKey(window, GLFW_KEY_ESCAPE) == GLFW_PRESS) glfwSetWindowShouldClose(window, GLFW_TRUE);
        render();
        glfwSwapBuffers(window);
        glfwPollEvents();
    }

    glfwTerminate();
    return 0;
}
