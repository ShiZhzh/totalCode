#include <GLFW/glfw3.h>
#include <GL/gl.h>
#include "exp2.h"
# define  WINDOW_WIDTH  1536
# define  WINDOW_HEIGHT  1024

bool ctrlZPressed = false;
void drawPixel(const int x, const int y) {
    glColor3f(0.0f, 0.7f, 1.0f);glBegin(GL_POINTS);
    glVertex2i(x,y);
    glEnd();
}
void input_points(vector<pair<int,int>>&p_set) {
    cout<<"画面尺寸:1536x1024"<<endl;cout<<"请输入多边形顶点坐标(输入q停止):"<<endl;
    while (true) {
        string w;cin>>w;
        if (ranges::all_of(w, ::isdigit)) {
            int first = stoi(w);int second;cin>>second;
            p_set.emplace_back(first,second);
        }
        else {
            if (w=="r") p_set.pop_back();
            if (w=="l") {
                for (const auto &[fst, snd]:p_set) cout<<"("<<fst<<" "<<snd<<")"<<endl;
            }
            if (w=="q") return;
        }
    }
}
void init_net(vector<Table>& net, const vector<pair<int,int>>&p_set) {
    for (size_t i=0;i<p_set.size();i++) {
        int x1=p_set[i].first;int y1=p_set[i].second;
        // int x2=p_set[i+1].first;int y2=p_set[i+1].second;
        // if (i==p_set.size()-1) {x2=p_set[0].first;y2=p_set[0].second;}
        int x2 = p_set[(i + 1) % p_set.size()].first; // 循环处理最后一条边
        int y2 = p_set[(i + 1) % p_set.size()].second;
        if (y1==y2) continue;
        if (y1>y2) {
            swap(y1,y2);swap(x1,x2);
        }
        const double delta_x=(x2-x1)/static_cast<double>(y2-y1);
        net[y1].insert_tail(x1,delta_x,y2);
    }
}
void draw(const vector<pair<int,int>>&p_set) {
    vector<Table> net(WINDOW_HEIGHT);
    Table aet;
    init_net(net, p_set);
    for (int i = 0; i < WINDOW_HEIGHT; i++) {
        // 删除yMax = i的节点
        aet.removeYMax(i);
        // 把NET[i]中的边节点插入AET表，按x坐标递增排序
        aet.merge_sorted(net[i]);
        // 遍历AET表，绘制配对交点区间上的像素
        auto curr = aet.get_head();
        while (curr != nullptr && curr->next != nullptr) {
            const double x1 = curr->p;
            const double x2 = curr->next->p;
            // 绘制区间[x1, x2)内的像素
            for (int x = static_cast<int>(x1); x < x2; x++) drawPixel(x, i);
            // 跳过配对的两个节点
            curr = curr->next->next;
        }
        // 更新yMax > i节点的x值
        aet.updateX();
        // 重新排序AET表（处理边自相交情况）
        aet.sort();
    }
}
void render(const vector<pair<int,int>>&p_set) {
    glClearColor(0.95f, 0.95f, 0.95f, 1.0f);
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
    // 设置正交投影
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    glOrtho(0, 1536, 0, 1024, -1, 1);
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();
    draw(p_set);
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

//键盘功能
void keyPress(GLFWwindow* window,vector<pair<int,int>> &p_set) {
    if (glfwGetKey(window, GLFW_KEY_ESCAPE) == GLFW_PRESS) {
        glfwSetWindowShouldClose(window, GLFW_TRUE);
    }
    else if ((glfwGetKey(window, GLFW_KEY_LEFT_CONTROL) == GLFW_PRESS ||
         glfwGetKey(window, GLFW_KEY_RIGHT_CONTROL) == GLFW_PRESS) &&
        glfwGetKey(window, GLFW_KEY_Z) == GLFW_PRESS) {
        if (!ctrlZPressed) {
            if (!p_set.empty()) {
                p_set.pop_back();
            }
            ctrlZPressed = true;
        }
    }
    else {
        ctrlZPressed = false;
    }
}
int main() {
    vector<pair<int,int>>p_set;
    //input_points(p_set);
     const vector<pair<int,int>>p={
          {200,200},{500,100},{1100,300},
          {1100,800},{500,500},{200,700}
      };
      for (const auto &i:p)p_set.push_back(i);
    // 初始化GLFW
    if (!glfwInit()) {
        cerr << "Failed to initialize GLFW" << endl;
        return -1;
    }
    glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR, 3);
    glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR, 1);
    // 创建窗口
    const auto window = glfwCreateWindow(WINDOW_WIDTH, WINDOW_HEIGHT,
        "多边形绘制", nullptr, nullptr);
    if (!window) {
        cerr << "Failed to create GLFW window" << endl;
        glfwTerminate();
        return -1;
    }
    glfwMakeContextCurrent(window);
    // 设置回调函数
    glfwSetFramebufferSizeCallback(window, framebuffer_size_callback);

    while (!glfwWindowShouldClose(window)) {
        render(p_set);
        glfwSwapBuffers(window);
        glfwPollEvents();
        keyPress(window,p_set);
    }
    glfwTerminate();
    return 0;
}