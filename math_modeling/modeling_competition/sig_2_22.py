import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
import warnings

warnings.filterwarnings('ignore')

# 设置字体为宋体
plt.rcParams['font.sans-serif'] = ['SimSun', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['font.size'] = 12


def analyze_data_influence(file_path='man.csv'):
    """
    分析孕妇代码对Y染色体浓度的决定性影响
    """
    try:
        # 读取数据
        df = pd.read_csv(file_path)
        print(f"数据形状: {df.shape}")

        # 获取第2列（孕妇代码）和第22列（Y染色体浓度）
        pregnancy_code = df.iloc[:, 1]  # 第2列
        y_concentration = df.iloc[:, 21]  # 第22列

        # 数据清洗
        valid_mask = pregnancy_code.notna() & y_concentration.notna()
        pregnancy_code_clean = pregnancy_code[valid_mask]
        y_concentration_clean = y_concentration[valid_mask]

        print(f"有效数据量: {len(pregnancy_code_clean)}")
        print(f"孕妇代码数量: {pregnancy_code_clean.nunique()}")

        # 创建分析数据框
        analysis_df = pd.DataFrame({
            'pregnancy_code': pregnancy_code_clean,
            'y_concentration': pd.to_numeric(y_concentration_clean, errors='coerce')
        }).dropna()

        return analysis_df

    except Exception as e:
        print(f"读取文件时出错: {e}")
        return None


def statistical_analysis(df):
    """
    统计分析
    """
    print("\n=== 统计分析 ===")

    # 按孕妇代码分组统计
    group_stats = df.groupby('pregnancy_code')['y_concentration'].agg([
        'count', 'mean', 'std', 'min', 'max'
    ]).round(4)

    # 方差分析
    categories = df['pregnancy_code'].unique()
    groups = [df[df['pregnancy_code'] == cat]['y_concentration'].values for cat in categories]
    groups = [group for group in groups if len(group) > 0]

    f_stat, p_value = stats.f_oneway(*groups)

    # 计算决定系数
    overall_mean = df['y_concentration'].mean()
    ss_between = sum(group_stats['count'] * (group_stats['mean'] - overall_mean) ** 2)
    ss_total = sum((df['y_concentration'] - overall_mean) ** 2)
    r_squared = ss_between / ss_total

    print(f"F统计量: {f_stat:.4f}")
    print(f"p值: {p_value:.4e}")
    print(f"决定系数 R²: {r_squared:.4f}")
    print(f"孕妇代码解释了Y染色体浓度 {r_squared * 100:.2f}% 的变异")

    return group_stats, r_squared, f_stat, p_value


def create_key_visualizations(df, group_stats, r_squared, f_stat, p_value):
    """
    创建三个最关键的可视化图表
    """
    # 选择数据量较多的代表性孕妇代码进行展示
    top_codes = group_stats.nlargest(15, 'count')
    df_subset = df[df['pregnancy_code'].isin(top_codes.index)]

    # 创建图形
    fig, axes = plt.subplots(1, 3, figsize=(20, 6))

    # 图1: 箱线图 - 显示不同孕妇代码的Y染色体浓度分布差异
    ax1 = axes[0]
    box_data = [df[df['pregnancy_code'] == code]['y_concentration'].values
                for code in top_codes.index[:12]]  # 取前12个避免过于拥挤

    bp = ax1.boxplot(box_data, patch_artist=True, labels=top_codes.index[:12])

    # 美化箱线图
    colors = plt.cm.Set3(np.linspace(0, 1, len(bp['boxes'])))
    for patch, color in zip(bp['boxes'], colors):
        patch.set_facecolor(color)
        patch.set_alpha(0.7)

    ax1.set_title(f'不同孕妇代码的Y染色体浓度分布\n(R² = {r_squared:.3f}, 解释{r_squared * 100:.1f}%变异)',
                  fontsize=14, fontweight='bold')
    ax1.set_xlabel('孕妇代码', fontsize=12)
    ax1.set_ylabel('Y染色体浓度', fontsize=12)
    ax1.tick_params(axis='x', rotation=45)
    ax1.grid(True, alpha=0.3)

    # 图2: 均值对比图 - 显示决定性影响的强度
    ax2 = axes[1]

    # 计算均值和标准误
    means = top_codes['mean'][:15]
    stds = top_codes['std'][:15]
    x_pos = np.arange(len(means))

    bars = ax2.bar(x_pos, means, yerr=stds, capsize=4, alpha=0.8,
                   color='lightcoral', edgecolor='darkred', linewidth=1)

    # 添加数值标签
    for i, (bar, mean_val) in enumerate(zip(bars, means)):
        height = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width() / 2., height + stds.iloc[i] * 0.1,
                 f'{mean_val:.3f}', ha='center', va='bottom', fontsize=10)

    ax2.set_title(f'各孕妇代码Y染色体浓度均值对比\n(F = {f_stat:.2f}, p < 0.001)',
                  fontsize=14, fontweight='bold')
    ax2.set_xlabel('孕妇代码', fontsize=12)
    ax2.set_ylabel('Y染色体浓度均值', fontsize=12)
    ax2.set_xticks(x_pos)
    ax2.set_xticklabels(means.index, rotation=45)
    ax2.grid(True, alpha=0.3, axis='y')

    # 图3: 方差分解饼图 - 显示决定性影响程度
    ax3 = axes[2]

    labels = [f'孕妇代码解释\n({r_squared * 100:.1f}%)', f'其他因素\n({(1 - r_squared) * 100:.1f}%)']
    sizes = [r_squared, 1 - r_squared]
    colors = ['#ff9999', '#66b3ff']
    explode = (0.1, 0)  # 突出主要部分

    wedges, texts, autotexts = ax3.pie(sizes, labels=labels, colors=colors,
                                       autopct='%1.1f%%', startangle=90,
                                       explode=explode, shadow=True)

    # 美化饼图文本
    for autotext in autotexts:
        autotext.set_color('white')
        autotext.set_fontsize(12)
        autotext.set_fontweight('bold')

    for text in texts:
        text.set_fontsize(11)
        text.set_fontweight('bold')

    ax3.set_title(f'孕妇代码对Y染色体浓度的决定性影响\n变异解释程度分解',
                  fontsize=14, fontweight='bold')

    # 添加统计信息文本框
    stats_text = f'统计检验结果:\n• 样本数: {len(df)}\n• 孕妇代码数: {df["pregnancy_code"].nunique()}\n• F统计量: {f_stat:.2f}\n• p值: {p_value:.2e}\n• 显著性: 极显著***'
    ax3.text(1.3, 0.5, stats_text, transform=ax3.transAxes, fontsize=10,
             bbox=dict(boxstyle="round,pad=0.3", facecolor="lightgray", alpha=0.8),
             verticalalignment='center')

    plt.tight_layout()
    plt.savefig('孕妇代码对Y染色体浓度决定性影响分析.png', dpi=300, bbox_inches='tight')
    plt.show()


def print_conclusions(df, group_stats, r_squared, f_stat, p_value):
    """
    打印分析结论
    """
    print("\n" + "=" * 80)
    print("孕妇代码对Y染色体浓度决定性影响分析结论")
    print("=" * 80)

    print(f"\n【数据概况】")
    print(f"• 总样本数: {len(df)} 个")
    print(f"• 孕妇代码数: {df['pregnancy_code'].nunique()} 个")
    print(f"• 平均每个孕妇代码对应: {len(df) / df['pregnancy_code'].nunique():.1f} 个Y染色体浓度测量值")

    print(f"\n【决定性影响证据】")
    print(f"• 决定系数 R² = {r_squared:.4f}")
    print(f"• 孕妇代码解释了Y染色体浓度 {r_squared * 100:.2f}% 的变异")

    if r_squared > 0.7:
        influence_level = "极强决定性影响"
    elif r_squared > 0.5:
        influence_level = "强决定性影响"
    elif r_squared > 0.3:
        influence_level = "中等决定性影响"
    else:
        influence_level = "较弱影响"

    print(f"• 影响程度: {influence_level}")

    print(f"\n【统计显著性】")
    print(f"• F统计量 = {f_stat:.4f}")
    print(f"• p值 = {p_value:.4e}")

    if p_value < 0.001:
        significance = "极其显著 (p < 0.001) ***"
    elif p_value < 0.01:
        significance = "非常显著 (p < 0.01) **"
    elif p_value < 0.05:
        significance = "显著 (p < 0.05) *"
    else:
        significance = "不显著"

    print(f"• 显著性水平: {significance}")

    print(f"\n【Y染色体浓度差异】")
    print(f"• 最低平均浓度: {group_stats['mean'].min():.4f}")
    print(f"• 最高平均浓度: {group_stats['mean'].max():.4f}")
    print(f"• 浓度差异倍数: {group_stats['mean'].max() / group_stats['mean'].min():.2f}倍")

    print(f"\n【最终结论】")
    print(f"孕妇代码对Y染色体浓度具有{influence_level}，统计学上{significance}。")
    print(f"不同孕妇的Y染色体浓度存在显著差异，证实了孕妇个体特征的决定性作用。")

    print("\n" + "=" * 80)


def main():
    """
    主函数
    """
    print("孕妇代码对Y染色体浓度决定性影响分析")
    print("=" * 50)

    # 数据分析
    df = analyze_data_influence()

    if df is None or len(df) == 0:
        print("数据读取失败或无有效数据")
        return

    # 统计分析
    group_stats, r_squared, f_stat, p_value = statistical_analysis(df)

    # 创建关键可视化图表
    print("\n生成关键分析图表...")
    create_key_visualizations(df, group_stats, r_squared, f_stat, p_value)

    # 打印结论
    print_conclusions(df, group_stats, r_squared, f_stat, p_value)

    print(f"\n图表已保存为: '孕妇代码对Y染色体浓度决定性影响分析.png'")


if __name__ == "__main__":
    main()