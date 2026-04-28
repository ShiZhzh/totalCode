import pandas as pd


def filter_csv_by_code_count(input_file, output_file=None, min_count=5):
    """
    处理CSV文件，只保留代码列（第二列）相同且行数大于指定数量的数据行

    参数:
    input_file: 输入CSV文件路径
    output_file: 输出CSV文件路径（可选，默认为None则覆盖原文件）
    min_count: 最小行数要求（默认为3）
    """
    try:
        # 读取CSV文件
        df = pd.read_csv(input_file, encoding='utf-8')

        # 检查是否有至少2列
        if df.shape[1] < 2:
            print("错误：CSV文件列数不足2列")
            return

        # 获取第二列的列名（孕妇代码列）
        code_column = df.columns[1]

        print(f"原始数据行数: {len(df)}")
        print(f"唯一孕妇代码数量: {df[code_column].nunique()}")

        # 统计每个代码的出现次数
        code_counts = df[code_column].value_counts()
        print(f"\n各代码出现次数:")
        print(code_counts.sort_index())

        # 找出出现次数大于min_count的代码
        valid_codes = code_counts[code_counts > min_count].index
        print(f"\n出现次数大于{min_count}次的代码: {list(valid_codes)}")

        # 筛选数据
        filtered_df = df[df[code_column].isin(valid_codes)].copy()

        # 按代码排序，方便查看
        filtered_df = filtered_df.sort_values(by=[code_column, df.columns[0]])

        print(f"\n筛选后数据行数: {len(filtered_df)}")
        print(f"保留的唯一孕妇代码数量: {filtered_df[code_column].nunique()}")

        # 显示筛选后各代码的数量
        filtered_counts = filtered_df[code_column].value_counts()
        print(f"\n筛选后各代码行数:")
        print(filtered_counts.sort_index())

        # 保存结果
        if output_file is None:
            output_file = input_file  # 覆盖原文件

        filtered_df.to_csv(output_file, index=False, encoding='utf-8')
        print(f"\n结果已保存到: {output_file}")

        return filtered_df

    except Exception as e:
        print(f"处理文件时出错: {e}")
        return None


def analyze_code_distribution(input_file):
    """
    分析孕妇代码的分布情况
    """
    try:
        df = pd.read_csv(input_file, encoding='utf-8')
        code_column = df.columns[1]

        # 统计分析
        code_counts = df[code_column].value_counts()

        print("=== 孕妇代码分布分析 ===")
        print(f"总行数: {len(df)}")
        print(f"唯一代码数: {len(code_counts)}")
        print(f"平均每个代码的行数: {code_counts.mean():.2f}")
        print(f"中位数: {code_counts.median():.2f}")

        # 按行数分组统计
        count_distribution = code_counts.value_counts().sort_index()
        print(f"\n行数分布:")
        for count, num_codes in count_distribution.items():
            print(f"  {count}行: {num_codes}个代码")

        # 找出行数>3的代码
        codes_gt3 = code_counts[code_counts > 3]
        print(f"\n行数>3的代码 ({len(codes_gt3)}个):")
        for code, count in codes_gt3.sort_index().items():
            print(f"  {code}: {count}行")

        return code_counts

    except Exception as e:
        print(f"分析文件时出错: {e}")
        return None


if __name__ == "__main__":
    # 文件路径
    input_file = "man_nr.csv"
    output_file = "man_nr_3.csv"  # 可以设置为None来覆盖原文件

    # 先分析数据分布
    print("正在分析数据分布...")
    analyze_code_distribution(input_file)

    print("\n" + "=" * 50 + "\n")

    # 处理数据，保留代码行数>3的数据
    print("正在筛选数据...")
    filtered_data = filter_csv_by_code_count(input_file, output_file, min_count=3)

    if filtered_data is not None:
        print("\n数据处理完成！")

        # 显示前几行结果作为示例
        print("\n筛选后数据示例（前10行）:")
        print(filtered_data.head(10))