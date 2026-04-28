/*
实验0，绘制三角形和圆形，实现鼠标控制的移动和旋转
*/
#include <GLFW/glfw3.h>
#include <bits/stdc++.h>
using namespace std;
# define  WINDOW_WIDTH  1536 //768
# define  WINDOW_HEIGHT  1024 //512
# define  PI  3.14159265359f
bool mouse_pressed = false;
int mouseX, mouseY;
int firstClickX = -1, firstClickY = -1;  
int secondClickX = -1, secondClickY = -1;
bool hasFirstClick = false;
bool ctrlZPressed = false;
bool dPressed = false;
bool bPressed = false;
bool cPressed = false;
enum Type{DAA,Bresenham,Circle};
struct drawElement {
    drawElement(const int x_0, const int y_0, const int x_1,const int y_1,
        const Type type_,const bool v) {
        x0=x_0;y0=y_0;x1=x_1;y1=y_1;type=type_;valid=v;
    }
    int x0=0;int y0=0;int x1=0;int y1=0;
    Type type=DAA;
    bool valid=true;
};
vector<drawElement> lines;
Type now=DAA;
void drawPixel(const int x, const int y) {
    const int x_=2*x;
    const int y_=2*y;
    glVertex2i(x_, y_);
    glVertex2i(x_ + 1, y_);
    glVertex2i(x_, y_ + 1);
    glVertex2i(x_ + 1, y_ + 1);
}
void draw8Points(const int centerX, const int centerY,const int x, const int y) {
    drawPixel(centerX+x, centerY+y);   // 第一象限（x,y）
    drawPixel(centerX+y, centerY+x);   // 第一象限（y,x）
    drawPixel(centerX-y, centerY+x);  // 第二象限（-y,x）
    drawPixel(centerX-x, centerY+y);  // 第二象限（-x,y）
    drawPixel(centerX-x, centerY-y); // 第三象限（-x,-y）
    drawPixel(centerX-y, centerY-x); // 第三象限（-y,-x）
    drawPixel(centerX+y, centerY-x);  // 第四象限（y,-x）
    drawPixel(centerX+x, centerY-y);  // 第四象限（x,-y）
}
void drawLineDAA(const int x0,const int y0,const int x1,const int y1) {
    const float dx = x1 - x0;
    const float dy = y1 - y0;
    glColor3f(0.0f, 0.0f, 0.0f);glBegin(GL_POINTS);
    if (dx==0) for (int i=min(y0,y1);i<max(y0,y1);i++)drawPixel(x0,i);
    else if (dy==0) for (int i=min(x0,x1);i<max(x0,x1);i++)drawPixel(i,y0);
    else {
        float x;float y;
        if (float k = dy / dx; k*k<=1) {
            y=x0>x1?y1:y0;x=x0>x1?x1:x0;
            for (;x<=max(x0,x1);x++) {
                drawPixel(x, static_cast<int>(lround(y + 0.5f)));
                y+=k;
            }
        }
        else {
            x=y0>y1?x1:x0;y=y0>y1?y1:y0;
            k=dx/dy;
            for (;y<=max(y0,y1);y++) {
                drawPixel(static_cast<int>(lround(x + 0.5f)), y);
                x+=k;
            }
        }
    }
    glEnd();
}
void drawLineBresenham(const int x0,const int y0,const int x1,const int y1) {
    glColor3f(0.0f, 0.0f, 0.0f);glBegin(GL_POINTS);
    int dx = x1 - x0;
    int dy = y1 - y0;
    if (dx==0) for (int i=min(y0,y1);i<max(y0,y1);i++)drawPixel(x0,i);
    else if (dy==0) for (int i=min(x0,x1);i<max(x0,x1);i++)drawPixel(i,y0);
    int x,y;int e;
    if (const float k=static_cast<float>(dy)/static_cast<float>(dx); k*k<=1) {
        if (dx<0){dx=-dx;dy=-dy;x=x1;y=y1;}
        else x=x0,y=y0;
        const bool add=dy>0;
        e = add?-dx:dx;
        for (int i=0;i<dx;i++) {
            drawPixel(x,y);
            x++;e+=2*dy;
            if (add&&e>=0){y++,e-=2*dx;}
            if (!add&&e<=0){y--,e+=2*dx;}
        }
    }
    else {
        if (dy<0){dx=-dx;dy=-dy;x=x1;y=y1;}
        else x=x0,y=y0;
        const bool add=dx>0;
        e = add?-dy:dy;
        for (int i=0;i<dy;i++) {
            drawPixel(x,y);
            y++;e+=2*dx;
            if (add&&e>=0){x++,e-=2*dy;}
            if (!add&&e<=0){x--,e+=2*dy;}
        }
    }
    glEnd();
}
void drawCircle(const int centerX, const int centerY, const int r) {
    glColor3f(0.0f, 0.0f, 0.0f);glBegin(GL_POINTS);
    int x = 0;
    int y = r;
    // 初始判别式（等价于 5/4 - r，浮点表示为 1.25 - r）
    float d = 1.25f - r;
    // x <= y 时迭代
    while (x <= y) {
        draw8Points(centerX,centerY,x,y);
        // 判别式更新与坐标迭代
        if (d < 0) {
            d = d + 2 * x + 3;
        } else {
            d = d + 2 * (x - y) + 5;
            y--;
        }
        x++;
    }
    glEnd();
}
// 渲染函数
void render() {
    glClearColor(0.95f, 0.95f, 0.95f, 1.0f);
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
    // 设置正交投影
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    glOrtho(0, 1536, 0, 1024, -1, 1);
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();
     // 绘制所有已保存的线条
    for (const auto&i : lines) {
        //drawLineBresenham(fst.first, fst.second, snd.first, snd.second);
        if (i.type==DAA) {
            drawLineDAA(i.x0,i.y0,i.x1,i.y1);
        }
        else if (i.type==Bresenham) {
            drawLineBresenham(i.x0,i.y0,i.x1,i.y1);
        }
        else if (i.type==Circle) {
            const double d=pow(pow(i.x0-i.x1,2) + pow(i.y0-i.y1,2), 0.5);
            drawCircle((i.x0+i.x1)/2, (i.y0+i.y1)/2, static_cast<int>(d/2));
        }
    }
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
void mouse_button_callback(GLFWwindow* window, const int button, const int action, int) {
    if (button == GLFW_MOUSE_BUTTON_LEFT && action == GLFW_PRESS) {
        double xPos, yPos;
        glfwGetCursorPos(window, &xPos, &yPos);
        const int currentX = static_cast<int>(xPos);
        int currentY = static_cast<int>(yPos);
        currentY = WINDOW_HEIGHT - currentY;
        if (!hasFirstClick) {
            firstClickX = currentX / 2;
            firstClickY = currentY / 2;
            hasFirstClick = true;
            secondClickX = -1;
            secondClickY = -1;
            // cout << "第一次点击: (" << firstClickX << ", " << firstClickY << ")" << endl;
        } else {
            secondClickX = currentX / 2;
            secondClickY = currentY / 2;
            // cout << "第二次点击: (" << secondClickX << ", " << secondClickY << ")" << endl;
            // cout << "画线 (" << firstClickX << ", " << firstClickY << ") 到 ("
            //      << secondClickX << ", " << secondClickY << ")" << endl;
            const auto de=drawElement(firstClickX, firstClickY, secondClickX, secondClickY,now,true);
            lines.push_back(de);
            hasFirstClick = false;
            secondClickX = -1;
            secondClickY = -1;
        }
    }
    else if (button == GLFW_MOUSE_BUTTON_RIGHT && action == GLFW_PRESS) {
        lines.clear();
    }
}

//键盘功能
void keyPress(GLFWwindow* window) {
    if (glfwGetKey(window, GLFW_KEY_ESCAPE) == GLFW_PRESS) {
        glfwSetWindowShouldClose(window, GLFW_TRUE);
    }
    else if ((glfwGetKey(window, GLFW_KEY_LEFT_CONTROL) == GLFW_PRESS ||
         glfwGetKey(window, GLFW_KEY_RIGHT_CONTROL) == GLFW_PRESS) && 
        glfwGetKey(window, GLFW_KEY_Z) == GLFW_PRESS) {
        if (!ctrlZPressed) {
            if (!lines.empty()) {
                lines.pop_back();
            }
            ctrlZPressed = true;
        }
    }
    else if((glfwGetKey(window, GLFW_KEY_LEFT_CONTROL) == GLFW_PRESS ||
         glfwGetKey(window, GLFW_KEY_RIGHT_CONTROL) == GLFW_PRESS) &&
         glfwGetKey(window, GLFW_KEY_D) == GLFW_PRESS) {
        if (!dPressed) {now=DAA;dPressed = true;glfwSetWindowTitle(window,"DAA模式");}
    }
    else if((glfwGetKey(window, GLFW_KEY_LEFT_CONTROL) == GLFW_PRESS ||
         glfwGetKey(window, GLFW_KEY_RIGHT_CONTROL) == GLFW_PRESS) &&
         glfwGetKey(window, GLFW_KEY_B) == GLFW_PRESS) {
        if (!bPressed) {now=Bresenham;bPressed = true;glfwSetWindowTitle(window,"Bresenham模式");}
    }
    else if((glfwGetKey(window, GLFW_KEY_LEFT_CONTROL) == GLFW_PRESS ||
         glfwGetKey(window, GLFW_KEY_RIGHT_CONTROL) == GLFW_PRESS) &&
         glfwGetKey(window, GLFW_KEY_C) == GLFW_PRESS) {
        if (!cPressed) {now=Circle;cPressed = true;glfwSetWindowTitle(window,"画圆模式");}
    }
    else {
        ctrlZPressed = false;dPressed = false;bPressed = false;cPressed = false;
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
        "点击两点，之间的距离画线，或作为直径画圆", nullptr, nullptr);
    if (!window) {
        cerr << "Failed to create GLFW window" << endl;
        glfwTerminate();
        return -1;
    }
    glfwMakeContextCurrent(window);
    // 设置回调函数
    glfwSetFramebufferSizeCallback(window, framebuffer_size_callback);
    glfwSetMouseButtonCallback(window, mouse_button_callback);

    while (!glfwWindowShouldClose(window)) {
        render();
        glfwSwapBuffers(window);
        glfwPollEvents();
        keyPress(window);
    }
    glfwTerminate();
    return 0;
}