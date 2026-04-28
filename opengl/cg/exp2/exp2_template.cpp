#include <GLFW/glfw3.h>
#include <GL/gl.h>
#include <bits/stdc++.h>
using namespace std;
// 定义边结构体，包含边的最大y值、最小x值和斜率的倒数
struct Edge {
    int yMax;        // 边的终点y坐标
    float xMin;      // 边在当前扫描线的x坐标
    float slopeInverse; // 边的斜率的倒数（水平距离/垂直距离）
};
vector<pair<int, int>> vertices;    // 存储输入的顶点
vector<vector<Edge>> edgeTable;     // 边表，每个y值对应一个边列表
vector<Edge> activeEdgeTable;       // 活性边表，存储当前扫描线上的边
// 添加边到边表中
void addEdge(int x1, int y1, int x2, int y2) {
    if (y1 == y2) return; // 如果是水平线，则忽略
    if (y1 > y2) {
        swap(y1, y2); // 保证y1 < y2
        swap(x1, x2);
    }
    Edge edge;
    edge.yMax = y2;
    edge.xMin = x1;
    edge.slopeInverse = (x2 - x1) / static_cast<float>(y2 - y1); // 计算斜率的倒数
    edgeTable[y1].push_back(edge); // 将边添加到对应y值的边表中
}// 创建边表
void createEdgeTable() {
    int n = vertices.size();
    int yMin = INT_MAX;
    int yMax = INT_MIN;

    for (int i = 0; i < n; i++) {
        int x1 = vertices[i].first;
        int y1 = vertices[i].second;
        int x2 = vertices[(i + 1) % n].first; // 确保循环回到第一个顶点
        int y2 = vertices[(i + 1) % n].second;
        addEdge(x1, y1, x2, y2); // 添加边
        yMin = min(yMin, y1); // 更新y的最小值
        yMax = max(yMax, y2); // 更新y的最大值
    }
    edgeTable.resize(yMax + 1); // 根据y的最大值调整边表大小
}
// 扫描线填充算法
void scanLineFill() {
    // 遍历边表中的每一行
    for (size_t y = 0; y < edgeTable.size(); y++) {
        // 把该行的边加入到活性边表中
        activeEdgeTable.insert(activeEdgeTable.end(), edgeTable[y].begin(), edgeTable[y].end());
        // 删除已经处理完的边(yMax == y)
        activeEdgeTable.erase(remove_if(activeEdgeTable.begin(), activeEdgeTable.end(),
            [y](const Edge& e) { return e.yMax == y; }), activeEdgeTable.end());
        // 根据x值将活性边表中的边排序
        sort(activeEdgeTable.begin(), activeEdgeTable.end(), [](const Edge& a, const Edge& b)
            { return a.xMin < b.xMin; });
        // 根据x从小到大排序，成对处理(每对边之间填充颜色)
        for (size_t i = 0; i < activeEdgeTable.size(); i += 2) {
            if (i + 1 >= activeEdgeTable.size()) break;
            int xStart = static_cast<int>(ceil(activeEdgeTable[i].xMin));
            int xEnd = static_cast<int>(floor(activeEdgeTable[i + 1].xMin));
            // 在xStart和xEnd之间绘制点
            for (int x = xStart; x <= xEnd; x++) {
                glBegin(GL_POINTS);
                glVertex2i(x, y);
                glEnd();
                glFlush();
            }
        }
        // 更新活性边表中的边的起点位置
        for (auto& edge : activeEdgeTable) {
            edge.xMin += edge.slopeInverse;
        }
    }
}
void display()
{
    glClear(GL_COLOR_BUFFER_BIT);
    scanLineFill();
}

void init()
{
    glClearColor(0.0, 0.0, 0.0, 1.0);
    glColor3f(200.0/255.0, 145.0/255.0, 66.0/255.0);
    glPointSize(1.0);
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    glOrtho(0, 500, 0, 500, -1, 1);
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();
}
void inputVertices() {
    int n;
    // 提示用户输入顶点的数量
    cout << "Enter the number of vertices: ";
    cin >> n;

    // 根据用户输入的顶点数量调整顶点向量的大小
    vertices.resize(n);

    // 提示用户输入每个顶点的坐标
    cout << "Enter the vertices (x y):\n";
    for (int i = 0; i < n; i++) {
        // 读取用户输入的顶点坐标
        cin >> vertices[i].first >> vertices[i].second;
    }
    // 初始化边表的大小，假设屏幕高度为500
    edgeTable.resize(500);

    // 创建边表，为扫描线填充算法做准备
    createEdgeTable();
}
// 主函数，程序的入口点
int main(int argc, char** argv) {
    // 输入顶点坐标
    inputVertices();
    
    // 初始化GLFW
    if (!glfwInit()) {
        cout << "Failed to initialize GLFW" << endl;
        return -1;
    }
    
    // 创建窗口
    GLFWwindow* window = glfwCreateWindow(500, 500, "实验2：多边形的扫描转换与填充", NULL, NULL);
    if (!window) {
        cout << "Failed to create window" << endl;
        glfwTerminate();
        return -1;
    }
    
    // 设置当前OpenGL上下文
    glfwMakeContextCurrent(window);
    
    // 初始化OpenGL环境
    init();
    
    // 主循环
    while (!glfwWindowShouldClose(window)) {
        // 渲染
        display();
        
        // 交换缓冲区
        glfwSwapBuffers(window);
        
        // 处理事件
        glfwPollEvents();
    }
    
    // 清理资源
    glfwDestroyWindow(window);
    glfwTerminate();
    
    return 0;
}
