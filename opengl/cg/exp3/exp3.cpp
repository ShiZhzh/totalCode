#include <GLFW/glfw3.h>
#include <GL/gl.h>
#include <bits/stdc++.h>
using namespace std;

static constexpr int WINDOW_WIDTH  = 1536;
static constexpr int WINDOW_HEIGHT = 1024;

struct Vec2 {
    double x{0}, y{0};
};
struct Line {
    Vec2 p0, p1;
};
struct ClipRect {
    double xMin{400}, yMin{250}, xMax{1136}, yMax{774};
    void normalize() {
        if (xMin > xMax) swap(xMin, xMax);
        if (yMin > yMax) swap(yMin, yMax);
    }
};

static vector<Line> g_lines;
static ClipRect g_rect;
static GLFWwindow* g_window = nullptr;

// 拖拽状态
static bool g_dragging = false;
static int g_dragLineIdx = -1;   // 正在拖拽的线段索引
static int g_dragPoint   = -1;   // 0: 拖p0, 1: 拖p1

// 将鼠标窗口坐标转换到绘制坐标（原点在左下角）
static Vec2 cursorToWorld(const double cx, const double cy) {
    // 窗口固定大小，投影固定为WINDOW_WIDTH/HEIGHT
    return Vec2{ cx, WINDOW_HEIGHT - cy };
}

static void drawPoint(const double x, const double y, float r, float g, float b, float size = 6.f) {
    glColor3f(r, g, b);
    glPointSize(size);
    glBegin(GL_POINTS);
    glVertex2d(x, y);
    glEnd();
}
static void drawLine(const double x0, const double y0, const double x1, const double y1,
                    const float r,const  float g, const float b, const float w = 1.f) {
    glColor3f(r, g, b);
    glLineWidth(w);
    glBegin(GL_LINES);
    glVertex2d(x0, y0);
    glVertex2d(x1, y1);
    glEnd();
}
static void drawRect(const ClipRect& rc, float r, float g, float b, float w = 2.f) {
    glColor3f(r, g, b);
    glLineWidth(w);
    glBegin(GL_LINE_LOOP);
    glVertex2d(rc.xMin, rc.yMin);
    glVertex2d(rc.xMax, rc.yMin);
    glVertex2d(rc.xMax, rc.yMax);
    glVertex2d(rc.xMin, rc.yMax);
    glEnd();
}

// Liang-Bar sky 裁剪
static bool clipTest(const double p, const double q, double& u1, double& u2) {
    if (fabs(p) < 1e-12) { // p == 0
        if (q < 0) return false; // 平行且在外侧
        return true;             // 平行且在内侧
    }
    const double r = q / p;
    if (p < 0) {
        if (r > u2) return false;
        if (r > u1) u1 = r;
    } else { // p > 0
        if (r < u1) return false;
        if (r < u2) u2 = r;
    }
    return true;
}
static bool liangBarSky(const double x0, const double y0, const double x1, const double y1,
                        const ClipRect& rc,
                        double& nx0, double& ny0, double& nx1, double& ny1) {
    const double dx = x1 - x0;
    const double dy = y1 - y0;
    double u1 = 0.0;
    if (double u2 = 1.0; clipTest(-dx, x0 - rc.xMin, u1, u2)
                         &&clipTest( dx, rc.xMax - x0, u1, u2)
                         &&clipTest(-dy, y0 - rc.yMin, u1, u2)
                         &&clipTest( dy, rc.yMax - y0, u1, u2)
                         ){
        nx0 = x0 + u1 * dx; ny0 = y0 + u1 * dy;
        nx1 = x0 + u2 * dx; ny1 = y0 + u2 * dy;
        return true;
    }
    return false;
}

// 找最近端点
static bool findNearestEndpoint(const Vec2& p, int& outLineIdx, int& outPoint, const double threshold) {
    double bestDist2 = threshold * threshold;
    bool found = false;
    for (int i = 0; i < static_cast<int>(g_lines.size()); ++i) {
        const auto&[p0, p1] = g_lines[i];
        const Vec2 pts[2] = { p0, p1 };
        for (int k = 0; k < 2; ++k) {
            const double dx = pts[k].x - p.x;
            const double dy = pts[k].y - p.y;
            if (const double d2 = dx*dx + dy*dy; d2 <= bestDist2) {
                bestDist2 = d2;
                outLineIdx = i;
                outPoint = k;
                found = true;
            }
        }
    }
    return found;
}
// 事件回调
static void cursorPosCallback(GLFWwindow*, const double cx, const double cy) {
    if (!g_dragging) return;
    const Vec2 w = cursorToWorld(cx, cy);
    if (g_dragLineIdx >= 0 && g_dragLineIdx < static_cast<int>(g_lines.size()) && (g_dragPoint == 0 || g_dragPoint == 1)) {
        if (g_dragPoint == 0)
            g_lines[g_dragLineIdx].p0 = w;
        else
            g_lines[g_dragLineIdx].p1 = w;
    }
}
static void mouseButtonCallback(GLFWwindow* window, const int button, const int action, int /*mods*/) {
    if (button != GLFW_MOUSE_BUTTON_LEFT) return;
    double cx, cy;
    glfwGetCursorPos(window, &cx, &cy);
    const Vec2 w = cursorToWorld(cx, cy);

    if (action == GLFW_PRESS) {
        int li = -1;
        if (int pi = -1; findNearestEndpoint(w, li, pi,10.0)) {
            g_dragging = true;
            g_dragLineIdx = li;
            g_dragPoint = pi;
        } else {
            // 新建线段，从当前点开始，拖拽p1
            Line L; L.p0 = w; L.p1 = w;
            g_lines.push_back(L);
            g_dragging = true;
            g_dragLineIdx = static_cast<int>(g_lines.size()) - 1;
            g_dragPoint = 1;
        }
    } else if (action == GLFW_RELEASE) {
        g_dragging = false;
        g_dragLineIdx = -1;
        g_dragPoint = -1;
    }
}
static void keyCallback(GLFWwindow* window, const int key, int /*scancode*/, const int action, int /*mods*/) {
    if (action != GLFW_PRESS && action != GLFW_REPEAT) return;
    switch (key) {
        case GLFW_KEY_ESCAPE:
            glfwSetWindowShouldClose(window, GLFW_TRUE);
            break;
        case GLFW_KEY_C: // 清空线段
            g_lines.clear();
            break;
        case GLFW_KEY_R: // 重置裁剪窗口
            g_rect = ClipRect{};
            break;
        case GLFW_KEY_LEFT:
            g_rect.xMin -= 10; g_rect.xMax -= 10; break;
        case GLFW_KEY_RIGHT:
            g_rect.xMin += 10; g_rect.xMax += 10; break;
        case GLFW_KEY_DOWN:
            g_rect.yMin -= 10; g_rect.yMax -= 10; break;
        case GLFW_KEY_UP:
            g_rect.yMin += 10; g_rect.yMax += 10; break;
        case GLFW_KEY_MINUS: // 缩小
        case GLFW_KEY_KP_SUBTRACT: {
            const double cx = (g_rect.xMin + g_rect.xMax) * 0.5;
            const double cy = (g_rect.yMin + g_rect.yMax) * 0.5;
            constexpr double sx = 0.95, sy = 0.95;
            const double hw = (g_rect.xMax - g_rect.xMin) * 0.5 * sx;
            const double hh = (g_rect.yMax - g_rect.yMin) * 0.5 * sy;
            g_rect.xMin = cx - hw; g_rect.xMax = cx + hw;
            g_rect.yMin = cy - hh; g_rect.yMax = cy + hh;
            break;
        }
        case GLFW_KEY_EQUAL:  // 放大
        case GLFW_KEY_KP_ADD: {
            const double cx = (g_rect.xMin + g_rect.xMax) * 0.5;
            const double cy = (g_rect.yMin + g_rect.yMax) * 0.5;
            constexpr double sx = 1.05, sy = 1.05;
            const double hw = (g_rect.xMax - g_rect.xMin) * 0.5 * sx;
            const double hh = (g_rect.yMax - g_rect.yMin) * 0.5 * sy;
            g_rect.xMin = cx - hw; g_rect.xMax = cx + hw;
            g_rect.yMin = cy - hh; g_rect.yMax = cy + hh;
            break;
        }
        default: break;
    }
    g_rect.normalize();
}

// 绘制一帧
static void render() {
    glClearColor(0.95f, 0.95f, 0.95f, 1.f);
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
    // 投影与模型矩阵
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    glOrtho(0, WINDOW_WIDTH, 0, WINDOW_HEIGHT, -1, 1);
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();
    // 裁剪窗口
    drawRect(g_rect, 0.f, 0.f, 0.f, 2.f);

    // 每条线：原线 + 裁剪结果
    for (const auto&[p0, p1] : g_lines) {
        // 原线条（淡蓝）
        drawLine(p0.x, p0.y, p1.x, p1.y, 0.3f, 0.5f, 0.9f, 1.0f);
        // 裁剪
        if (double x0,y0, x1, y1;
            liangBarSky(p0.x, p0.y, p1.x, p1.y, g_rect, x0, y0, x1, y1)) {
            // 裁剪后的线段（红色加粗）
            drawLine(x0, y0, x1, y1, 1.0f, 0.2f, 0.2f, 2.0f);
        }
        // 端点
        drawPoint(p0.x, p0.y, 0.1f, 0.1f, 0.1f, 6.f);
        drawPoint(p1.x, p1.y, 0.1f, 0.1f, 0.1f, 6.f);
    }
}

int main() {
    if (!glfwInit()) {
        cerr << "Failed to initialize GLFW" << endl;
        return -1;
    }
    glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR, 3);
    glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR, 1);
    glfwWindowHint(GLFW_RESIZABLE, GLFW_FALSE);

    g_window = glfwCreateWindow(WINDOW_WIDTH, WINDOW_HEIGHT, "Liang-Barsky 线段裁剪 (exp3)", nullptr, nullptr);
    if (!g_window) {
        cerr << "Failed to create GLFW window" << endl;
        glfwTerminate();
        return -1;
    }
    glfwMakeContextCurrent(g_window);

    // 回调
    glfwSetCursorPosCallback(g_window, cursorPosCallback);
    glfwSetMouseButtonCallback(g_window, mouseButtonCallback);
    glfwSetKeyCallback(g_window, keyCallback);

    // 主循环
    while (!glfwWindowShouldClose(g_window)) {
        render();
        glfwSwapBuffers(g_window);
        glfwPollEvents();
    }
    glfwTerminate();
    return 0;
}