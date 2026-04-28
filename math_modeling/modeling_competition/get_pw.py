import pandas as pd
import re


def convert_gestational_week(week_str):
    """
    将孕周字符串转换为数值

    参数:
    week_str: 字符串，如 "20w+1", "20W+1", "20w", "20W", "20" 等

    返回:
    float: 转换后的周数（保留小数）
    """
    if pd.isna(week_str) or week_str == '':
        return None

    # 转换为字符串并去除空格
    week_str = str(week_str).strip()

    # 使用正则表达式匹配不同格式
    # 匹配 "数字w+数字" 或 "数字W+数字" 或 "数字w" 或 "数字W" 或 纯数字
    pattern = r'(\d+)[wW]?\+?(\d+)?'
    match = re.match(pattern, week_str, re.IGNORECASE)

    if match:
        weeks = int(match.group(1))  # 主要周数
        days = int(match.group(2)) if match.group(2) else 0  # 额外天数

        # 将天数转换为周的小数部分（1周=7天）
        total_weeks = weeks + days / 7.0
        return round(total_weeks, 2)

    # 如果无法匹配，尝试直接转换为数字
    try:
        return float(week_str)
    except ValueError:
        print(f"无法解析的格式: {week_str}")
        return None


def process_csv_gestational_weeks(file_path, output_path=None):
    """
    处理CSV文件中第10列的孕周数据

    参数:
    file_path: 输入CSV文件路径
    output_path: 输出CSV文件路径（可选，默认为原文件名_processed.csv）

    返回:
    DataFrame: 处理后的数据框
    """
    try:
        # 读取CSV文件
        df = pd.read_csv(file_path, encoding='utf-8')

        # 检查是否有第10列
        if df.shape[1] < 10:
            print(f"警告: CSV文件只有{df.shape[1]}列，少于10列")
            return df

        # 获取第10列的列名（索引为9）
        col_name = df.columns[9]
        print(f"正在处理第10列: {col_name}")

        # 备份原始数据
        df[f'{col_name}_original'] = df.iloc[:, 9].copy()

        # 转换第10列数据
        df.iloc[:, 9] = df.iloc[:, 9].apply(convert_gestational_week)

        # 统计转换结果
        valid_count = df.iloc[:, 9].notna().sum()
        total_count = len(df)
        print(f"转换完成: {valid_count}/{total_count} 条记录成功转换")

        # 显示转换示例
        print("\n转换示例:")
        sample_data = df[[f'{col_name}_original', col_name]].head(10)
        for idx, row in sample_data.iterrows():
            if pd.notna(row[f'{col_name}_original']):
                print(f"  {row[f'{col_name}_original']} -> {row[col_name]}")

        # 保存处理后的文件
        if output_path is None:
            output_path = file_path.replace('.csv', '_processed.csv')

        df.to_csv(output_path, index=False, encoding='utf-8')
        print(f"\n处理后的文件已保存为: {output_path}")

        return df

    except FileNotFoundError:
        print(f"错误: 找不到文件 {file_path}")
        return None
    except Exception as e:
        print(f"处理过程中出现错误: {e}")
        return None


def analyze_gestational_weeks(df, col_index=9):
    """
    分析孕周数据的分布情况

    参数:
    df: 数据框
    col_index: 孕周列的索引（默认为9，即第10列）
    """
    if df is None or df.shape[1] <= col_index:
        print("数据无效或列数不足")
        return

    weeks_data = df.iloc[:, col_index].dropna()

    if len(weeks_data) == 0:
        print("没有有效的孕周数据")
        return

    print("\n=== 孕周数据分析 ===")
    print(f"有效数据数量: {len(weeks_data)}")
    print(f"最小值: {weeks_data.min():.2f} 周")
    print(f"最大值: {weeks_data.max():.2f} 周")
    print(f"平均值: {weeks_data.mean():.2f} 周")
    print(f"中位数: {weeks_data.median():.2f} 周")
    print(f"标准差: {weeks_data.std():.2f} 周")

    # 按风险等级分组统计
    early_risk = (weeks_data <= 12).sum()  # 早期发现（12周以内）
    medium_risk = ((weeks_data > 12) & (weeks_data <= 27)).sum()  # 中期发现（13-27周）
    late_risk = (weeks_data > 27).sum()  # 晚期发现（28周以后）

    print(f"\n=== 风险等级分布 ===")
    print(f"早期发现 (≤12周): {early_risk} 例 ({early_risk / len(weeks_data) * 100:.1f}%)")
    print(f"中期发现 (13-27周): {medium_risk} 例 ({medium_risk / len(weeks_data) * 100:.1f}%)")
    print(f"晚期发现 (>27周): {late_risk} 例 ({late_risk / len(weeks_data) * 100:.1f}%)")


# 使用示例
if __name__ == "__main__":
    # 处理wm.csv文件
    file_path = "girl.csv"  # 替换为您的文件路径

    print("开始处理孕周数据...")
    processed_df = process_csv_gestational_weeks(file_path)

    if processed_df is not None:
        # 分析处理后的数据
        analyze_gestational_weeks(processed_df)

        # 可以进一步处理数据，例如：
        # 筛选特定孕周范围的数据
        optimal_weeks = processed_df[(processed_df.iloc[:, 9] >= 10) &
                                     (processed_df.iloc[:, 9] <= 25)]
        print(f"\n10-25周范围内的数据: {len(optimal_weeks)} 条")


# 测试函数
def test_convert_function():
    """测试转换函数的各种输入格式"""
    test_cases = [
        "20w+1",  # 20.14周
        "20W+1",  # 20.14周
        "20w+3",  # 20.43周
        "15w",  # 15.0周
        "15W",  # 15.0周
        "12",  # 12.0周
        "24w+5",  # 24.71周
        "",  # None
        "invalid",  # None
        "30w+0"  # 30.0周
    ]

    print("=== 转换函数测试 ===")
    for test in test_cases:
        result = convert_gestational_week(test)
        print(f"'{test}' -> {result}")

# 运行测试
test_convert_function()