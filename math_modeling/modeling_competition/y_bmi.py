import os
import tkinter as tk
from tkinter import filedialog, messagebox

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from scipy import stats

# 设置中文显示
plt.rcParams["font.family"] = ["SimHei"]
plt.rcParams["axes.unicode_minus"] = False  # 解决负号显示问题


class CorrelationAnalyzer:
    def __init__(self):
        self.data = None
        self.col1 = None
        self.col2 = None
        self.results = {}

    def load_data(self, file_path=None):
        """加载数据，可以从文件或手动输入"""
        if not file_path:
            root = tk.Tk()
            root.withdraw()  # 隐藏主窗口
            file_path = filedialog.askopenfilename(
                filetypes=[("CSV文件", "*.csv"), ("Excel文件", "*.xlsx;*.xls"), ("所有文件", "*.*")]
            )
            if not file_path:
                return False

        try:
            if file_path.endswith('.csv'):
                self.data = pd.read_csv(file_path)
            elif file_path.endswith(('.xlsx', '.xls')):
                self.data = pd.read_excel(file_path)
            else:
                messagebox.showerror("错误", "不支持的文件格式")
                return False

            if len(self.data.columns) < 2:
                messagebox.showerror("错误", "数据至少需要包含两列")
                return False

            return True
        except Exception as e:
            messagebox.showerror("错误", f"加载数据失败: {str(e)}")
            return False

    def input_data_manually(self):
        """手动输入数据"""
        try:
            # 创建简单的输入窗口
            root = tk.Tk()
            root.title("手动输入数据")

            tk.Label(root, text="请输入第一列数据（用逗号分隔）:").pack(pady=5)
            col1_entry = tk.Entry(root, width=50)
            col1_entry.pack(pady=5)

            tk.Label(root, text="请输入第二列数据（用逗号分隔）:").pack(pady=5)
            col2_entry = tk.Entry(root, width=50)
            col2_entry.pack(pady=5)

            result = [False]  # 用列表来存储结果，以便在内部函数中修改

            def on_submit():
                try:
                    col1_data = list(map(float, col1_entry.get().split(',')))
                    col2_data = list(map(float, col2_entry.get().split(',')))

                    if len(col1_data) != len(col2_data):
                        messagebox.showerror("错误", "两列数据长度必须相同")
                        return

                    if len(col1_data) < 2:
                        messagebox.showerror("错误", "数据点数量太少，至少需要2个")
                        return

                    self.data = pd.DataFrame({
                        '列1': col1_data,
                        '列2': col2_data
                    })
                    result[0] = True
                    root.destroy()
                except ValueError:
                    messagebox.showerror("错误", "请输入有效的数字，用逗号分隔")

            tk.Button(root, text="提交", command=on_submit).pack(pady=10)
            root.mainloop()

            return result[0]
        except Exception as e:
            messagebox.showerror("错误", f"输入数据失败: {str(e)}")
            return False

    def select_columns(self):
        """选择要分析的两列"""
        if self.data is None:
            return False

        # 如果只有两列，直接使用
        if len(self.data.columns) == 2:
            self.col1, self.col2 = self.data.columns[0], self.data.columns[1]
            return True

        # 否则让用户选择
        root = tk.Tk()
        root.title("选择列")

        tk.Label(root, text="请选择第一列:").pack(pady=5)
        col1_var = tk.StringVar(value=self.data.columns[0])
        col1_menu = tk.OptionMenu(root, col1_var, *self.data.columns)
        col1_menu.pack(pady=5)

        tk.Label(root, text="请选择第二列:").pack(pady=5)
        col2_var = tk.StringVar(value=self.data.columns[1])
        col2_menu = tk.OptionMenu(root, col2_var, *self.data.columns)
        col2_menu.pack(pady=5)

        result = [False]

        def on_select():
            self.col1 = col1_var.get()
            self.col2 = col2_var.get()
            if self.col1 == self.col2:
                messagebox.showerror("错误", "请选择不同的列")
                return
            result[0] = True
            root.destroy()

        tk.Button(root, text="确定", command=on_select).pack(pady=10)
        root.mainloop()

        return result[0]

    def analyze(self):
        """执行相关性分析"""
        if self.data is None or self.col1 is None or self.col2 is None:
            return False

        x = self.data[self.col1].dropna()
        y = self.data[self.col2].dropna()

        # 确保两个数组长度相同（删除了NaN值后）
        min_len = min(len(x), len(y))
        x = x[:min_len]
        y = y[:min_len]

        if len(x) < 2:
            messagebox.showerror("错误", "有效数据点太少，无法进行分析")
            return False

        # 计算各种相关性指标
        self.results['pearson'] = stats.pearsonr(x, y)  # 皮尔逊相关系数（线性关系）
        self.results['spearman'] = stats.spearmanr(x, y)  # 斯皮尔曼等级相关（单调关系）
        self.results['kendall'] = stats.kendalltau(x, y)  # 肯德尔tau相关（排序一致性）

        # 线性回归分析
        slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
        self.results['regression'] = {
            'slope': slope,
            'intercept': intercept,
            'r_value': r_value,
            'p_value': p_value,
            'std_err': std_err
        }

        # 可视化分析
        self.visualize(x, y)

        # 显示分析结果
        self.display_results()

        return True

    def visualize(self, x, y):
        """可视化数据关系"""
        fig, axes = plt.subplots(2, 2, figsize=(16, 14))
        fig.suptitle(f'{self.col1} 与 {self.col2} 的相关性分析', fontsize=16)

        # 散点图
        axes[0, 0].scatter(x, y, alpha=0.6)
        axes[0, 0].set_title('散点图')
        axes[0, 0].set_xlabel(self.col1)
        axes[0, 0].set_ylabel(self.col2)
        axes[0, 0].grid(True, linestyle='--', alpha=0.7)

        # 带回归线的散点图
        slope = self.results['regression']['slope']
        intercept = self.results['regression']['intercept']
        axes[0, 1].scatter(x, y, alpha=0.6)
        axes[0, 1].plot(x, intercept + slope * x, 'r--')
        axes[0, 1].set_title(f'带回归线的散点图 (R² = {self.results["regression"]["r_value"] ** 2:.4f})')
        axes[0, 1].set_xlabel(self.col1)
        axes[0, 1].set_ylabel(self.col2)
        axes[0, 1].grid(True, linestyle='--', alpha=0.7)

        # 第一列数据的分布
        sns.histplot(x, kde=True, ax=axes[1, 0])
        axes[1, 0].set_title(f'{self.col1} 的分布')
        axes[1, 0].grid(True, linestyle='--', alpha=0.7)

        # 第二列数据的分布
        sns.histplot(y, kde=True, ax=axes[1, 1])
        axes[1, 1].set_title(f'{self.col2} 的分布')
        axes[1, 1].grid(True, linestyle='--', alpha=0.7)

        plt.tight_layout()

        # 保存图像
        if not os.path.exists('analysis_results'):
            os.makedirs('analysis_results')
        plt.savefig(f'analysis_results/{self.col1}_vs_{self.col2}_correlation.png', dpi=300)
        plt.show()

    def display_results(self):
        """显示分析结果"""
        result_text = f"===== {self.col1} 与 {self.col2} 的相关性分析结果 =====\n\n"

        # 皮尔逊相关系数结果
        pearson_r, pearson_p = self.results['pearson']
        result_text += f"皮尔逊相关系数: {pearson_r:.4f}\n"
        result_text += f"皮尔逊相关显著性p值: {pearson_p:.4f}\n"
        result_text += f"皮尔逊相关解释: {'存在显著线性相关' if pearson_p < 0.05 else '线性相关不显著'}\n"
        result_text += f"相关强度: {self._interpret_correlation_strength(pearson_r)}\n\n"

        # 斯皮尔曼相关结果
        spearman_rho, spearman_p = self.results['spearman']
        result_text += f"斯皮尔曼等级相关系数: {spearman_rho:.4f}\n"
        result_text += f"斯皮尔曼相关显著性p值: {spearman_p:.4f}\n"
        result_text += f"斯皮尔曼相关解释: {'存在显著单调相关' if spearman_p < 0.05 else '单调相关不显著'}\n"
        result_text += f"相关强度: {self._interpret_correlation_strength(spearman_rho)}\n\n"

        # 肯德尔tau相关结果
        kendall_tau, kendall_p = self.results['kendall']
        result_text += f"肯德尔tau相关系数: {kendall_tau:.4f}\n"
        result_text += f"肯德尔相关显著性p值: {kendall_p:.4f}\n"
        result_text += f"肯德尔相关解释: {'存在显著排序相关' if kendall_p < 0.05 else '排序相关不显著'}\n\n"

        # 线性回归结果
        regression = self.results['regression']
        result_text += f"线性回归方程: {self.col2} = {regression['slope']:.4f} * {self.col1} + {regression['intercept']:.4f}\n"
        result_text += f"决定系数R²: {regression['r_value'] ** 2:.4f}\n"
        result_text += f"回归显著性p值: {regression['p_value']:.4f}\n\n"

        result_text += "===== 结果解释 ====="
        result_text += "\n1. 皮尔逊相关系数适用于评估线性关系"
        result_text += "\n2. 斯皮尔曼和肯德尔相关系数适用于评估单调关系（不一定是线性）"
        result_text += "\n3. p值 < 0.05 通常被认为具有统计显著性"
        result_text += "\n4. 相关系数范围: -1（完全负相关）到 1（完全正相关），0表示无相关"
        result_text += "\n\n可视化结果已保存到 analysis_results 文件夹"

        # 显示结果
        root = tk.Tk()
        root.title("分析结果")

        text_widget = tk.Text(root, wrap=tk.WORD, width=80, height=25)
        text_widget.pack(padx=10, pady=10)
        text_widget.insert(tk.END, result_text)
        text_widget.config(state=tk.DISABLED)  # 设为只读

        # 保存结果按钮
        def save_results():
            with open(f'analysis_results/{self.col1}_vs_{self.col2}_results.txt', 'w', encoding='utf-8') as f:
                f.write(result_text)
            messagebox.showinfo("成功", "分析结果已保存到 analysis_results 文件夹")

        tk.Button(root, text="保存结果", command=save_results).pack(pady=10)
        root.mainloop()

    def _interpret_correlation_strength(self, r):
        """解释相关系数的强度"""
        r_abs = abs(r)
        if r_abs < 0.1:
            return "几乎无相关"
        elif r_abs < 0.3:
            return "弱相关"
        elif r_abs < 0.5:
            return "中等偏弱相关"
        elif r_abs < 0.7:
            return "中等相关"
        elif r_abs < 0.9:
            return "较强相关"
        else:
            return "强相关"


def main():
    print("数据相关性分析工具")
    print("=" * 30)

    analyzer = CorrelationAnalyzer()

    # 选择数据输入方式
    print("请选择数据输入方式:")
    print("1. 从文件加载数据 (CSV或Excel)")
    print("2. 手动输入数据")

    choice = input("请选择 (1/2): ")

    if choice == '1':
        if not analyzer.load_data(file_path='c _y_bmi.xlsx'):
            print("加载数据失败，程序退出")
            return
    elif choice == '2':
        if not analyzer.input_data_manually():
            print("输入数据失败，程序退出")
            return
    else:
        print("无效选择，程序退出")
        return

    # 选择要分析的列
    if not analyzer.select_columns():
        print("选择列失败，程序退出")
        return

    # 执行分析
    if not analyzer.analyze():
        print("分析失败，程序退出")
        return

    print("分析完成，结果已显示")


if __name__ == "__main__":
    main()
