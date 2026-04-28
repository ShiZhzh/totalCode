import pandas as pd
import numpy as np
from scipy.optimize import curve_fit
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D


def fitting_function(data, a, k1, c, b, k2, d, c0):
    """
    拟合函数: z = a*sin(k1*x + c) + b*exp(k2*y + d) + c0
    其中 b > 0
    """
    x, y = data
    return a * np.sin(k1 * x + c) + b * np.exp(k2 * y + d) + c0


def safe_convert_to_numeric(series):
    """
    安全地将数据转换为数值类型
    """
    # 尝试转换为数值类型，错误值设为NaN
    return pd.to_numeric(series, errors='coerce')


def read_and_process_data(csv_file):
    """
    读取CSV文件并处理数据
    """
    try:
        # 读取CSV文件
        df = pd.read_csv(csv_file, encoding='utf-8')
        print(f"成功读取数据：共 {len(df)} 行，{len(df.columns)} 列")

        # 检查列数是否足够
        if len(df.columns) < 22:
            print(f"警告：文件只有 {len(df.columns)} 列，需要至少22列")
            return None, None, None

        # 提取所需列并安全转换为数值类型
        print("正在提取和转换数据...")

        # 第10列：检测孕周 (索引9)
        x_data = safe_convert_to_numeric(df.iloc[:, 9])
        print(f"第10列数据样本: {x_data.head()}")

        # 第11列：BMI (索引10)
        y_data = safe_convert_to_numeric(df.iloc[:, 10])
        print(f"第11列数据样本: {y_data.head()}")

        # 第22列：Y染色体浓度 (索引21)
        z_data = safe_convert_to_numeric(df.iloc[:, 21])
        print(f"第22列数据样本: {z_data.head()}")

        # 第21列：Y染色体Z值（用于筛选，索引20）
        z_values = safe_convert_to_numeric(df.iloc[:, 20])
        print(f"第21列数据样本: {z_values.head()}")

        # 检查数据转换结果
        print(f"\n数据转换结果:")
        print(f"第10列有效数值: {x_data.notna().sum()}/{len(x_data)}")
        print(f"第11列有效数值: {y_data.notna().sum()}/{len(y_data)}")
        print(f"第21列有效数值: {z_values.notna().sum()}/{len(z_values)}")
        print(f"第22列有效数值: {z_data.notna().sum()}/{len(z_data)}")

        # 筛选：排除Z值>1的数据
        valid_z_idx = (z_values <= 1) & z_values.notna()
        print(f"Z值≤1且非空的数据点: {valid_z_idx.sum()}")

        if valid_z_idx.sum() == 0:
            print("警告：没有符合Z值条件的数据，使用全部数据")
            valid_z_idx = z_values.notna()

        x_filtered = x_data[valid_z_idx]
        y_filtered = y_data[valid_z_idx]
        z_filtered = z_data[valid_z_idx]

        # 移除包含NaN的数据点
        mask = x_filtered.notna() & y_filtered.notna() & z_filtered.notna()
        x_clean = x_filtered[mask].values
        y_clean = y_filtered[mask].values
        z_clean = z_filtered[mask].values

        print(f"最终清理后的有效数据点数量：{len(x_clean)}")

        if len(x_clean) < 10:
            print("警告：有效数据点太少，可能影响拟合效果")

        # 显示数据统计信息
        print(f"\n数据统计:")
        print(f"X (检测孕周) - 范围: [{np.min(x_clean):.2f}, {np.max(x_clean):.2f}], 平均: {np.mean(x_clean):.2f}")
        print(f"Y (BMI) - 范围: [{np.min(y_clean):.2f}, {np.max(y_clean):.2f}], 平均: {np.mean(y_clean):.2f}")
        print(f"Z (Y染色体浓度) - 范围: [{np.min(z_clean):.2f}, {np.max(z_clean):.2f}], 平均: {np.mean(z_clean):.2f}")

        return x_clean, y_clean, z_clean

    except FileNotFoundError:
        print(f"错误：找不到文件 '{csv_file}'，请检查文件路径")
        return None, None, None
    except Exception as e:
        print(f"读取数据时出错：{e}")
        print("请检查文件格式和编码")
        return None, None, None


def fit_data(x, y, z):
    """
    拟合数据到指定函数
    """
    # 准备数据
    data_points = np.vstack((x, y))

    # 设置初始参数猜测
    # z = a*sin(k1*x + c) + b*exp(k2*y + d) + c0
    z_mean = np.mean(z)
    z_std = np.std(z)

    # 更智能的初始猜测
    initial_guess = [
        z_std,  # a: 正弦项幅度
        0.1,  # k1: x的频率
        0.0,  # c: 相位
        z_std,  # b: 指数项系数 (>0)
        -0.1,  # k2: y的指数系数
        0.0,  # d: 指数项偏移
        z_mean  # c0: 常数项
    ]

    # 设置参数边界，确保 b > 0
    bounds = (
        [-10 * z_std, -1, -2 * np.pi, 0.001, -1, -10, z_mean - 5 * z_std],  # 下界
        [10 * z_std, 1, 2 * np.pi, 10 * z_std, 1, 10, z_mean + 5 * z_std]  # 上界
    )

    try:
        print("开始拟合，这可能需要一些时间...")

        # 执行拟合
        popt, pcov = curve_fit(
            fitting_function,
            data_points,
            z,
            p0=initial_guess,
            bounds=bounds,
            maxfev=20000,
            method='trf'  # 使用trust region reflective算法
        )

        # 计算拟合质量
        z_fitted = fitting_function(data_points, *popt)
        ss_res = np.sum((z - z_fitted) ** 2)
        ss_tot = np.sum((z - np.mean(z)) ** 2)
        r_squared = 1 - (ss_res / ss_tot)
        rmse = np.sqrt(np.mean((z - z_fitted) ** 2))
        mae = np.mean(np.abs(z - z_fitted))

        return popt, pcov, r_squared, rmse, mae, z_fitted

    except Exception as e:
        print(f"拟合过程中出错：{e}")
        print("尝试使用更简单的参数边界...")

        # 尝试更宽松的边界
        try:
            bounds_loose = (
                [-np.inf, -np.inf, -np.inf, 0.001, -np.inf, -np.inf, -np.inf],
                [np.inf, np.inf, np.inf, np.inf, np.inf, np.inf, np.inf]
            )

            popt, pcov = curve_fit(
                fitting_function,
                data_points,
                z,
                p0=initial_guess,
                bounds=bounds_loose,
                maxfev=10000
            )

            z_fitted = fitting_function(data_points, *popt)
            ss_res = np.sum((z - z_fitted) ** 2)
            ss_tot = np.sum((z - np.mean(z)) ** 2)
            r_squared = 1 - (ss_res / ss_tot)
            rmse = np.sqrt(np.mean((z - z_fitted) ** 2))
            mae = np.mean(np.abs(z - z_fitted))

            return popt, pcov, r_squared, rmse, mae, z_fitted

        except Exception as e2:
            print(f"第二次拟合也失败：{e2}")
            return None, None, None, None, None, None


def plot_results(x, y, z, z_fitted, popt):
    """
    绘制原始数据和拟合结果
    """
    fig = plt.figure(figsize=(18, 6))

    # 绘制原始散点图
    ax1 = fig.add_subplot(141, projection='3d')
    scatter = ax1.scatter(x, y, z, c=z, cmap='viridis', alpha=0.7, s=50)
    ax1.set_xlabel('检测孕周 (X)')
    ax1.set_ylabel('BMI (Y)')
    ax1.set_zlabel('Y染色体浓度 (Z)')
    ax1.set_title('原始数据散点图')
    plt.colorbar(scatter, ax=ax1, shrink=0.5)

    # 绘制拟合结果
    ax2 = fig.add_subplot(142, projection='3d')
    scatter2 = ax2.scatter(x, y, z_fitted, c=z_fitted, cmap='plasma', alpha=0.7, s=50)
    ax2.set_xlabel('检测孕周 (X)')
    ax2.set_ylabel('BMI (Y)')
    ax2.set_zlabel('拟合的Y染色体浓度 (Z)')
    ax2.set_title('拟合结果')
    plt.colorbar(scatter2, ax=ax2, shrink=0.5)

    # 绘制残差图
    ax3 = fig.add_subplot(143)
    residuals = z - z_fitted
    ax3.scatter(z_fitted, residuals, alpha=0.6)
    ax3.axhline(y=0, color='r', linestyle='--')
    ax3.set_xlabel('拟合值')
    ax3.set_ylabel('残差')
    ax3.set_title('残差图')
    ax3.grid(True)

    # 绘制实际值vs拟合值
    ax4 = fig.add_subplot(144)
    ax4.scatter(z, z_fitted, alpha=0.6)
    min_val = min(np.min(z), np.min(z_fitted))
    max_val = max(np.max(z), np.max(z_fitted))
    ax4.plot([min_val, max_val], [min_val, max_val], 'r--', label='理想拟合线')
    ax4.set_xlabel('实际值')
    ax4.set_ylabel('拟合值')
    ax4.set_title('实际值 vs 拟合值')
    ax4.legend()
    ax4.grid(True)

    plt.tight_layout()
    plt.show()


def main():
    """
    主函数
    """
    # 读取数据文件
    csv_file = 'man.csv'  # 请确保文件路径正确

    print("开始读取和处理数据...")
    x, y, z = read_and_process_data(csv_file)

    if x is None:
        print("数据读取失败，请检查文件路径和格式")
        return

    if len(x) < 7:  # 至少需要7个数据点来拟合7个参数
        print(f"错误：数据点太少({len(x)}个)，至少需要7个数据点来拟合7个参数")
        return

    print("\n开始拟合数据...")
    result = fit_data(x, y, z)

    if result[0] is None:
        print("拟合失败")
        return

    popt, pcov, r_squared, rmse, mae, z_fitted = result

    # 输出拟合结果
    print("\n" + "=" * 50)
    print("拟合结果")
    print("=" * 50)
    print(f"拟合函数: z = a*sin(k1*x + c) + b*exp(k2*y + d) + c0")
    print(f"\n参数估计值:")
    print(f"  a  = {popt[0]:12.6f}")
    print(f"  k1 = {popt[1]:12.6f}")
    print(f"  c  = {popt[2]:12.6f}")
    print(f"  b  = {popt[3]:12.6f} (>0)")
    print(f"  k2 = {popt[4]:12.6f}")
    print(f"  d  = {popt[5]:12.6f}")
    print(f"  c0 = {popt[6]:12.6f}")

    print(f"\n拟合质量指标:")
    print(f"  R²   = {r_squared:8.6f}")
    print(f"  RMSE = {rmse:8.6f}")
    print(f"  MAE  = {mae:8.6f}")

    # 计算参数标准误差
    try:
        param_errors = np.sqrt(np.diag(pcov))
        print(f"\n参数标准误差:")
        param_names = ['a', 'k1', 'c', 'b', 'k2', 'd', 'c0']
        for i, (name, error) in enumerate(zip(param_names, param_errors)):
            print(f"  {name}:  ±{error:10.6f}")
    except:
        print("\n无法计算参数标准误差")

    # 绘制结果
    print("\n绘制拟合结果...")
    plot_results(x, y, z, z_fitted, popt)

    # 保存拟合参数到文件
    param_names = ['a', 'k1', 'c', 'b', 'k2', 'd', 'c0']
    result_dict = {
        'parameters': dict(zip(param_names, popt.tolist())),
        'r_squared': float(r_squared),
        'rmse': float(rmse),
        'mae': float(mae),
        'data_points': int(len(x)),
        'fitting_function': 'z = a*sin(k1*x + c) + b*exp(k2*y + d) + c0'
    }

    try:
        param_errors = np.sqrt(np.diag(pcov))
        result_dict['parameter_errors'] = dict(zip(param_names, param_errors.tolist()))
    except:
        pass

    import json
    with open('fitting_results.json', 'w', encoding='utf-8') as f:
        json.dump(result_dict, f, indent=2, ensure_ascii=False)

    print(f"\n拟合结果已保存到 'fitting_results.json'")

    # 生成拟合函数的Python代码
    print(f"\n生成的拟合函数:")
    print("```python")
    print("import numpy as np")
    print()
    print("def fitted_function(x, y):")
    print(f"    return ({popt[0]:12.6f} * np.sin({popt[1]:12.6f} * x + {popt[2]:12.6f}) + \\")
    print(f"            {popt[3]:12.6f} * np.exp({popt[4]:12.6f} * y + {popt[5]:12.6f}) + {popt[6]:12.6f})")
    print("```")


if __name__ == "__main__":
    main()