import pandas as pd
import numpy as np


def process_data(file_path):
    """
    处理孕妇检测数据，对于BMI和孕周相等的行进行合并
    """
    # 读取数据
    df = pd.read_csv(file_path, encoding='utf-8')

    # 定义数值列和非数值列
    # 根据数据结构，这些列是数值型的
    numeric_columns = [
        '序号', '年龄', '身高', '体重', '检测抽血次数', '原始读段数',
        '在参考基因组上比对的比例', '重复读段的比例', '唯一比对的读段数', 'GC含量',
        '13号染色体的Z值', '18号染色体的Z值', '21号染色体的Z值',
        'X染色体的Z值', 'Y染色体的Z值', 'Y染色体浓度', 'X染色体浓度',
        '13号染色体的GC含量', '18号染色体的GC含量', '21号染色体的GC含量',
        '被过滤掉读段数的比例', '怀孕次数', '生产次数'
    ]

    # 非数值列
    non_numeric_columns = [col for col in df.columns if col not in numeric_columns]

    # 创建分组键：孕妇代码 + BMI + 孕周
    df['group_key'] = df['孕妇代码'].astype(str) + '_' + df['孕妇BMI'].astype(str) + '_' + df['检测孕周'].astype(str)

    # 结果列表
    result_rows = []

    # 按分组键分组处理
    for group_key, group_df in df.groupby('group_key'):
        if len(group_df) == 1:
            # 只有一行，直接添加
            result_rows.append(group_df.iloc[0].drop('group_key'))
        else:
            # 多行需要合并
            merged_row = {}

            # 处理数值列：取平均值
            for col in numeric_columns:
                if col in df.columns:
                    # 转换为数值类型，处理可能的非数值
                    numeric_values = pd.to_numeric(group_df[col], errors='coerce')
                    merged_row[col] = numeric_values.mean()

            # 处理非数值列
            for col in non_numeric_columns:
                if col in df.columns and col != 'group_key':
                    unique_values = group_df[col].dropna().unique()
                    if len(unique_values) == 1:
                        # 所有值相同，取该值
                        merged_row[col] = unique_values[0]
                    elif len(unique_values) == 0:
                        # 所有值都是NaN
                        merged_row[col] = np.nan
                    else:
                        # 有不同值，取第一行的值
                        merged_row[col] = group_df[col].iloc[0]

            result_rows.append(pd.Series(merged_row))

    # 创建结果DataFrame
    result_df = pd.DataFrame(result_rows)

    # 重新排序列，保持原有顺序
    result_df = result_df[df.columns.drop('group_key')]

    # 重置索引
    result_df.reset_index(drop=True, inplace=True)

    # 重新分配序号
    result_df['序号'] = range(1, len(result_df) + 1)

    return result_df


def save_processed_data(df, output_path):
    """
    保存处理后的数据
    """
    df.to_csv(output_path, index=False, encoding='utf-8')
    print(f"处理后的数据已保存到: {output_path}")


# 使用示例
if __name__ == "__main__":
    # 输入文件路径
    input_file = "girl.csv"

    # 输出文件路径
    output_file = "processed_man.csv"

    try:
        print("开始处理数据...")

        # 处理数据
        processed_df = process_data(input_file)

        print(f"原始数据行数: {pd.read_csv(input_file).shape[0]}")
        print(f"处理后数据行数: {processed_df.shape[0]}")

        # 显示处理后的前几行
        print("\n处理后的前10行数据:")
        print(processed_df.head(10).to_string())

        # 保存处理后的数据
        save_processed_data(processed_df, output_file)

        # 显示一些统计信息
        print(f"\n数据处理完成!")
        print(f"合并前行数: {pd.read_csv(input_file).shape[0]}")
        print(f"合并后行数: {processed_df.shape[0]}")
        print(f"减少了 {pd.read_csv(input_file).shape[0] - processed_df.shape[0]} 行重复数据")

    except Exception as e:
        print(f"处理过程中出现错误: {e}")