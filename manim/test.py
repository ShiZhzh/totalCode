from manimlib import *

class test(Scene):
    def construct(self):
        # 创建文本对象
        title = Text("ManimGL 示例")
        formula = Tex("E=mc^2")
        
        # 位置调整
        title.to_corner(UL)
        formula.move_to(ORIGIN)
        
        # 添加对象到场景
        self.play(Write(title))
        self.wait(1)
        self.play(ShowCreation(formula))
        self.wait(2)
        
        # 变换动画
        new_formula = Tex("F=ma")
        self.play(Transform(formula, new_formula))
        self.wait()
        
        # 移动和旋转
        self.play(
            formula.shift, 2*DOWN,
            Rotate(formula, PI/2),
            run_time=2
        )
        self.wait()

if name=="__main__":
    scene = test()
    scene.run()