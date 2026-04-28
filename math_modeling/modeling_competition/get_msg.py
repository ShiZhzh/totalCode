import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
import warnings

warnings.filterwarnings('ignore')


class DataAnalyzer:
    def __init__(self, file_path):
        """
        初始化数据分析器

        参数:
        file_path: CSV文件路径
        """
        self.file_path = file_path
        self.df = None
        self.load_data()

    def load_data(self):
        """加载CSV数据"""
        try:
            self.df = pd.read_csv(self.file_path, encoding='utf-8')
            print(f"成功加载数据: {self.df.shape[0]} 行 x {self.df.shape[1]} 列")
            print("列名预览:")
            for i, col in enumerate(self.df.columns, 1):
                print(f"  第{i}列: {col}")
            print("-" * 50)
        except FileNotFoundError:
            print(f"错误: 找不到文件 {self.file_path}")
        except Exception as e:
            print(f"加载数据时出错: {e}")

    def get_column_info(self, col_index):
        """
        获取指定列的基本信息

        参数:
        col_index: 列索引（从1开始）

        返回:
        tuple: (列名, 数据系列, 数据类型)
        """
        if self.df is None:
            return None, None, None

        if col_index < 1 or col_index > len(self.df.columns):
            print(f"错误: 列索引超出范围。请输入1-{len(self.df.columns)}之间的数字")
            return None, None, None

        col_name = self.df.columns[col_index - 1]
        col_data = self.df.iloc[:, col_index - 1]

        return col_name, col_data, col_data.dtype

    def analyze_numeric_column(self, col_data, col_name):
        """分析数值型列的详细统计信息"""
        print(f"\n{'=' * 20} 数值型数据分析: {col_name} {'=' * 20}")

        # 基本统计信息
        print("【基本统计信息】")
        print(f"数据类型: {col_data.dtype}")
        print(f"总样本数: {len(col_data)}")
        print(f"有效值数量: {col_data.count()}")
        print(f"缺失值数量: {col_data.isnull().sum()}")
        print(f"缺失值比例: {col_data.isnull().sum() / len(col_data) * 100:.2f}%")

        # 去除缺失值进行分析
        valid_data = col_data.dropna()

        if len(valid_data) == 0:
            print("警告: 该列没有有效的数值数据")
            return

        # 描述性统计
        print(f"\n【描述性统计】")
        print(f"均值 (Mean): {valid_data.mean():.6f}")
        print(f"中位数 (Median): {valid_data.median():.6f}")
        print(f"众数 (Mode): {valid_data.mode().iloc[0] if not valid_data.mode().empty else 'N/A'}")
        print(f"标准差 (Std): {valid_data.std():.6f}")
        print(f"方差 (Variance): {valid_data.var():.6f}")
        print(f"变异系数 (CV): {valid_data.std() / valid_data.mean() * 100:.2f}%")

        # 分位数信息
        print(f"\n【分位数信息】")
        print(f"最小值 (Min): {valid_data.min():.6f}")
        print(f"第一四分位数 (Q1): {valid_data.quantile(0.25):.6f}")
        print(f"第二四分位数 (Q2/中位数): {valid_data.quantile(0.5):.6f}")
        print(f"第三四分位数 (Q3): {valid_data.quantile(0.75):.6f}")
        print(f"最大值 (Max): {valid_data.max():.6f}")
        print(f"四分位距 (IQR): {valid_data.quantile(0.75) - valid_data.quantile(0.25):.6f}")
        print(f"极差 (Range): {valid_data.max() - valid_data.min():.6f}")

        # 形状参数
        print(f"\n【分布形状】")
        print(f"偏度 (Skewness): {stats.skew(valid_data):.6f}")
        skew_interpretation = self.interpret_skewness(stats.skew(valid_data))
        print(f"偏度解释: {skew_interpretation}")

        print(f"峰度 (Kurtosis): {stats.kurtosis(valid_data):.6f}")
        kurt_interpretation = self.interpret_kurtosis(stats.kurtosis(valid_data))
        print(f"峰度解释: {kurt_interpretation}")

        # 异常值检测
        print(f"\n【异常值检测】")
        q1, q3 = valid_data.quantile(0.25), valid_data.quantile(0.75)
        iqr = q3 - q1
        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr

        outliers = valid_data[(valid_data < lower_bound) | (valid_data > upper_bound)]
        print(f"异常值数量: {len(outliers)}")
        print(f"异常值比例: {len(outliers) / len(valid_data) * 100:.2f}%")
        print(f"异常值范围: < {lower_bound:.6f} 或 > {upper_bound:.6f}")

        if len(outliers) > 0 and len(outliers) <= 10:
            print(f"异常值: {outliers.tolist()}")
        elif len(outliers) > 10:
            print(f"异常值示例 (前10个): {outliers.head(10).tolist()}")

        # 正态性检验
        print(f"\n【正态性检验】")
        if len(valid_data) >= 3:
            # Shapiro-Wilk检验 (适用于小样本)
            if len(valid_data) <= 5000:
                shapiro_stat, shapiro_p = stats.shapiro(valid_data)
                print(f"Shapiro-Wilk检验: 统计量={shapiro_stat:.6f}, p值={shapiro_p:.6f}")
                print(f"正态性结论: {'数据符合正态分布' if shapiro_p > 0.05 else '数据不符合正态分布'}")

            # Kolmogorov-Smirnov检验
            ks_stat, ks_p = stats.kstest(valid_data, 'norm', args=(valid_data.mean(), valid_data.std()))
            print(f"K-S检验: 统计量={ks_stat:.6f}, p值={ks_p:.6f}")

        # 置信区间
        print(f"\n【置信区间】")
        confidence_level = 0.95
        mean_val = valid_data.mean()
        std_val = valid_data.std()
        n = len(valid_data)

        # 均值的置信区间
        margin_error = stats.t.ppf((1 + confidence_level) / 2, n - 1) * (std_val / np.sqrt(n))
        ci_lower = mean_val - margin_error
        ci_upper = mean_val + margin_error
        print(f"均值的95%置信区间: [{ci_lower:.6f}, {ci_upper:.6f}]")

        return valid_data

    def analyze_categorical_column(self, col_data, col_name):
        """分析分类型列的详细统计信息"""
        print(f"\n{'=' * 20} 分类型数据分析: {col_name} {'=' * 20}")

        print("【基本信息】")
        print(f"数据类型: {col_data.dtype}")
        print(f"总样本数: {len(col_data)}")
        print(f"有效值数量: {col_data.count()}")
        print(f"缺失值数量: {col_data.isnull().sum()}")
        print(f"缺失值比例: {col_data.isnull().sum() / len(col_data) * 100:.2f}%")

        # 去除缺失值
        valid_data = col_data.dropna()

        if len(valid_data) == 0:
            print("警告: 该列没有有效数据")
            return

        # 唯一值统计
        print(f"\n【唯一值统计】")
        unique_count = valid_data.nunique()
        print(f"唯一值数量: {unique_count}")
        print(f"重复值数量: {len(valid_data) - unique_count}")

        # 频次统计
        print(f"\n【频次统计】")
        value_counts = valid_data.value_counts()
        print("值频次分布 (Top 10):")
        for i, (value, count) in enumerate(value_counts.head(10).items(), 1):
            percentage = count / len(valid_data) * 100
            print(f"  {i:2d}. '{value}': {count} 次 ({percentage:.2f}%)")

        if len(value_counts) > 10:
            print(f"  ... 还有 {len(value_counts) - 10} 个其他值")

        # 众数
        mode_values = valid_data.mode()
        if not mode_values.empty:
            print(f"\n【众数】")
            if len(mode_values) == 1:
                print(f"众数: '{mode_values.iloc[0]}'")
                print(f"众数频次: {value_counts[mode_values.iloc[0]]}")
                print(f"众数比例: {value_counts[mode_values.iloc[0]] / len(valid_data) * 100:.2f}%")
            else:
                print(f"多个众数: {mode_values.tolist()}")

        return valid_data

    def interpret_skewness(self, skew_value):
        """解释偏度值"""
        if abs(skew_value) < 0.5:
            return "近似对称分布"
        elif abs(skew_value) < 1:
            return "轻度偏斜"
        else:
            direction = "右偏" if skew_value > 0 else "左偏"
            return f"明显{direction}分布"

    def interpret_kurtosis(self, kurt_value):
        """解释峰度值"""
        if kurt_value > 0:
            return "尖峰分布 (比正态分布更尖)"
        elif kurt_value < 0:
            return "平峰分布 (比正态分布更平)"
        else:
            return "正态分布峰度"

    def plot_distribution(self, data, col_name, is_numeric=True):
        """绘制数据分布图"""
        try:
            plt.figure(figsize=(15, 10))
            plt.rcParams['font.sans-serif'] = ['SimHei']  # 中文字体
            plt.rcParams['axes.unicode_minus'] = False

            if is_numeric:
                # 数值型数据的可视化
                plt.subplot(2, 3, 1)
                plt.hist(data, bins=30, alpha=0.7, color='skyblue', edgecolor='black')
                plt.title(f'{col_name} - 直方图')
                plt.xlabel('值')
                plt.ylabel('频次')

                plt.subplot(2, 3, 2)
                plt.boxplot(data)
                plt.title(f'{col_name} - 箱线图')
                plt.ylabel('值')

                plt.subplot(2, 3, 3)
                stats.probplot(data, dist="norm", plot=plt)
                plt.title(f'{col_name} - Q-Q图')

                plt.subplot(2, 3, 4)
                kde_data = data.dropna()
                if len(kde_data) > 1:
                    sns.kdeplot(data=kde_data)
                    plt.title(f'{col_name} - 密度图')

                plt.subplot(2, 3, 5)
                plt.plot(sorted(data))
                plt.title(f'{col_name} - 序列图')
                plt.xlabel('索引')
                plt.ylabel('值')

            else:
                # 分类型数据的可视化
                value_counts = data.value_counts().head(10)

                plt.subplot(2, 2, 1)
                value_counts.plot(kind='bar')
                plt.title(f'{col_name} - 柱状图 (Top 10)')
                plt.xticks(rotation=45)

                plt.subplot(2, 2, 2)
                value_counts.plot(kind='pie', autopct='%1.1f%%')
                plt.title(f'{col_name} - 饼图 (Top 10)')

            plt.tight_layout()
            plt.show()

        except Exception as e:
            print(f"绘图时出错: {e}")

    def analyze_column(self, n, show_plot=True):
        """
        分析第n列的数据

        参数:
        n: 列号（从1开始）
        show_plot: 是否显示图表
        """
        col_name, col_data, col_type = self.get_column_info(n)

        if col_data is None:
            return

        print(f"\n开始分析第{n}列: {col_name}")
        print("=" * 60)

        # 尝试转换为数值型
        numeric_data = pd.to_numeric(col_data, errors='coerce')

        # 判断是否为数值型数据
        if numeric_data.notna().sum() > len(col_data) * 0.5:  # 如果超过50%能转换为数值
            print("检测到数值型数据")
            valid_numeric = self.analyze_numeric_column(numeric_data, col_name)
            if show_plot and valid_numeric is not None and len(valid_numeric) > 0:
                self.plot_distribution(valid_numeric, col_name, is_numeric=True)
        else:
            print("检测到分类型数据")
            valid_categorical = self.analyze_categorical_column(col_data, col_name)
            if show_plot and valid_categorical is not None and len(valid_categorical) > 0:
                self.plot_distribution(valid_categorical, col_name, is_numeric=False)


def main():
    """主函数 - 交互式数据分析"""
    # 初始化分析器
    analyzer = DataAnalyzer("man.csv")

    if analyzer.df is None:
        return

    print(f"\n数据文件 'man.csv' 包含 {len(analyzer.df.columns)} 列")
    print("输入要分析的列号，输入0退出程序")

    while True:
        try:
            user_input = input(f"\n请输入列号 (1-{len(analyzer.df.columns)}) 或 0 退出: ").strip()

            if user_input == '0':
                print("程序结束")
                break

            n = int(user_input)

            if n < 1 or n > len(analyzer.df.columns):
                print(f"请输入有效的列号 (1-{len(analyzer.df.columns)})")
                continue

            # 分析指定列
            analyzer.analyze_column(n, show_plot=True)

            # 询问是否继续
            continue_choice = input("\n是否继续分析其他列? (y/n): ").strip().lower()
            if continue_choice not in ['y', 'yes', '是']:
                print("分析结束")
                break

        except ValueError:
            print("请输入有效的数字")
        except KeyboardInterrupt:
            print("\n程序被用户中断")
            break
        except Exception as e:
            print(f"发生错误: {e}")


# 单独分析函数
def analyze_single_column(file_path, column_number):
    """
    分析单个列的便捷函数

    参数:
    file_path: CSV文件路径
    column_number: 列号（从1开始）
    """
    analyzer = DataAnalyzer(file_path)
    if analyzer.df is not None:
        analyzer.analyze_column(column_number, show_plot=True)


if __name__ == "__main__":
    # main()

    # 或者直接分析特定列，例如:
    analyze_single_column("man.csv", 22)  # 分析第3列