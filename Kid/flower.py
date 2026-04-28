import turtle as T
import random
import time
from math import radians, cos


# 画樱花的躯干(60,t)
def Tree(branch, t):
    time.sleep(0.0005)
    if branch > 3:
        if 8 <= branch <= 12:
            if random.randint(0, 2) == 0:
                t.color('snow')  # 白
            else:
                t.color('lightcoral')  # 淡珊瑚色
            t.pensize(branch / 3)
        elif branch < 8:
            if random.randint(0, 1) == 0:
                t.color('snow')
            else:
                t.color('lightcoral')  # 淡珊瑚色
            t.pensize(branch / 2)
        else:
            t.color('sienna')  # 赭(zhě)色
            t.pensize(branch / 10)  # 6
        t.forward(branch)
        a = 1.5 * random.random()
        t.right(20 * a)
        b = 1.5 * random.random()
        Tree(branch - 10 * b, t)
        t.left(40 * a)
        Tree(branch - 10 * b, t)
        t.right(20 * a)
        t.up()
        t.backward(branch)
        t.down()


# 掉落的花瓣
def Petal(m, t):
    for i in range(m):
        a = 200 - 400 * random.random()
        b = 10 - 20 * random.random()
        t.up()
        t.forward(b)
        t.left(90)
        t.forward(a)
        t.down()
        t.color('lightcoral')  # 淡珊瑚色
        t.circle(1)
        t.up()
        t.backward(a)
        t.right(90)
        t.backward(b)


def flw():
    # 绘图区域
    t = T.Turtle()
    # 画布大小
    w = T.Screen()
    t.hideturtle()  # 隐藏画笔
    t.getscreen().tracer(5, 0)
    w.screensize()  # wheat小麦
    t.left(90)
    t.up()
    t.backward(150)
    t.down()
    t.color('sienna')

    # 画樱花的躯干
    Tree(60, t)
    # 掉落的花瓣
    Petal(100, t)

    # 绑定点击事件，点击时执行 flw2
    w.onclick(lambda x, y: start_flw2(w))
    w.mainloop()  # 启动主循环


def start_flw2(screen):
    t2 = T.Turtle()
    screen.clear()  # 清空画布
    screen.bgcolor(0.878, 1, 1)  # 背景色
    t2.hideturtle()  # 隐藏turtle
    t2.speed(0)  # 速度 1 - 10渐进，0 最快
    screen.tracer(0, 0)  # 关闭自动更新
    t2.pu()  # 抬笔
    t2.backward(100)
    t2.left(90)  # 左转90度
    t2.pu()  # 抬笔
    t2.backward(300)  # 后退300
    tree(10, 100, t2, screen)  # 递归7层
    screen.exitonclick()


def tree(n, l, t, screen):
    t.pd()  # 下笔
    # 阴影效果
    shadow = cos(radians(t.heading() + 45)) / 8 + 0.25
    t.pencolor(shadow, shadow, shadow)
    t.pensize(n / 3)
    t.forward(l)  # 画树枝

    if n > 0:
        b = random.random() * 15 + 10  # 右分支偏转角度
        c = random.random() * 15 + 10  # 左分支偏转角度
        d = l * (random.random() * 0.25 + 0.7)  # 下一个分支的长度
        # 右转一定角度,画右分支
        t.right(b)
        screen.update()  # 更新画布显示当前绘制状态，在 Screen 对象上调用
        tree(n - 1, d, t, screen)
        # 左转一定角度，画左分支
        t.left(b + c)
        screen.update()  # 更新画布显示当前绘制状态，在 Screen 对象上调用
        tree(n - 1, d, t, screen)
        # 转回来
        t.right(c)
    else:
        # 画叶子
        t.right(90)
        leaf_color = cos(radians(t.heading() - 45)) / 4 + 0.5
        t.pencolor(leaf_color, leaf_color * 0.8, leaf_color * 0.8)
        t.fillcolor("lightcoral")  # 设置填充颜色
        t.begin_fill()  # 开始填充
        t.circle(6)  # 增大圆的半径，使叶子更大
        t.end_fill()  # 结束填充
        t.left(90)
        # 添加0.3倍的飘落叶子
        if random.random() > 0.7:
            t.pu()
            # 飘落
            current_heading = t.heading()
            an = -40 + random.random() * 40
            t.setheading(an)
            dis = int(800 * random.random() * 0.5 + 400 * random.random() * 0.3 + 200 * random.random() * 0.2)
            t.forward(dis)
            t.setheading(current_heading)
            # 画叶子
            t.pd()
            t.right(90)
            leaf_color = cos(radians(t.heading() - 45)) / 4 + 0.5
            t.pencolor(leaf_color * 0.5 + 0.5, 0.4 + leaf_color * 0.4, 0.4 + leaf_color * 0.4)
            t.fillcolor(leaf_color * 0.5 + 0.5, 0.4 + leaf_color * 0.4, 0.4 + leaf_color * 0.4)  # 设置填充颜色
            t.begin_fill()  # 开始填充
            t.circle(4)  # 增大圆的半径，使飘落叶子更大
            t.end_fill()  # 结束填充
            t.left(90)
            t.pu()
            # 返回
            t.setheading(an)
            t.backward(dis)
            t.setheading(current_heading)
    t.pu()
    t.backward(l)  # 退回
    screen.update()  # 更新画布显示当前绘制状态，在 Screen 对象上调用


if __name__ == '__main__':
    flw()