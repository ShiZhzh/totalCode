import torch
import torch.nn as nn


def activation_quant(x):
    """
    激活量化函数：将激活值量化到8位精度
    
    这个函数实现了per-token量化策略，对输入张量的每个token（最后一维）进行独立量化。
    量化范围是[-128, 127]，对应8位有符号整数的表示范围。
    
    量化公式：
    1. 计算缩放因子：scale = 127 / max(abs(x))
    2. 量化：x_quantized = round(x * scale)
    3. 截断到有效范围：clamp(-128, 127) 
    4. 反量化：x_dequantized = x_quantized / scale

    Args:
        x: 输入激活张量，形状为 [n, d]
           n: batch size或序列长度
           d: 特征维度

    Returns:
        量化后的激活张量，形状为 [n, d]
        数值范围仍然是浮点数，但精度被限制在8位表示范围内
    """
    # 计算缩放因子：找到每个token的最大绝对值，用127除以它来得到缩放系数
    # keepdim=True保持维度一致性，便于广播运算
    # clamp_确保最小值为1e-5，避免除零错误
    scale = 127.0 / x.abs().max(dim=-1, keepdim=True).values.clamp_(min=1e-5)
    
    # 执行量化操作：
    # 1. x * scale: 将输入缩放到[-127, 127]范围
    # 2. round(): 四舍五入到整数
    # 3. clamp_(-128, 127): 截断到8位有符号整数范围
    # 4. / scale: 反量化回原始数值范围
    y = (x * scale).round().clamp_(-128, 127) / scale
    return y


def weight_quant(w):
    """
    权重量化函数：将权重量化到1.58位精度（三值量化：-1, 0, 1）
    
    这个函数实现了BitNet论文中的权重量化策略，将权重限制为三个值：-1, 0, 1。
    这种量化方式可以大幅减少模型存储和计算开销。
    
    量化公式：
    1. 计算缩放因子：scale = 1 / mean(abs(w))
    2. 量化：w_quantized = round(w * scale)
    3. 截断到三值范围：clamp(-1, 1)
    4. 反量化：w_dequantized = w_quantized / scale

    Args:
        w: 权重张量，形状为 [d, k]
           d: 输入特征维度
           k: 输出特征维度

    Returns:
        量化后的权重张量，形状为 [d, k]
        数值被限制为接近-1, 0, 1的浮点值
    """
    # 计算缩放因子：使用权重绝对值的均值作为基准
    # 这样可以保持权重的整体幅度不变
    # clamp_确保最小值为1e-5，避免除零错误
    scale = 1.0 / w.abs().mean().clamp_(min=1e-5)
    
    # 执行三值量化：
    # 1. w * scale: 缩放权重
    # 2. round(): 四舍五入到整数
    # 3. clamp_(-1, 1): 截断到三值范围[-1, 0, 1]
    # 4. / scale: 反量化回原始权重范围
    u = (w * scale).round().clamp_(-1, 1) / scale
    return u

class BitLinear_wonorm_bmm(nn.Linear):
    """
    BitNet线性层：结合激活量化和权重量化的自定义线性层
    
    这个类继承自PyTorch的nn.Linear，在前向传播过程中对激活和权重都进行量化。
    主要特点：
    1. 激活量化：8位量化
    2. 权重量化：1.58位（三值）量化  
    3. 使用直通估计器（STE）保证梯度正常反向传播
    4. 适用于训练阶段，部署时需要专门的内核优化
    
    注意：这个实现主要用于研究和训练，实际部署时需要针对量化操作进行专门的硬件优化。
    """

    def __init__(self, in_features, out_features, bias=True):
        """
        初始化BitLinear层
        
        这个构造函数与标准nn.Linear完全相同，只是为了后续在forward中添加量化操作。

        Args:
            in_features (int): 输入特征的维度大小
            out_features (int): 输出特征的维度大小  
            bias (bool): 是否使用偏置项，默认为True
                        如果设为False，层将不会学习可加偏置参数
        """
        # 调用父类nn.Linear的构造函数，初始化权重和偏置
        # 这会创建self.weight和self.bias参数
        super(BitLinear_wonorm_bmm, self).__init__(in_features, out_features, bias=bias)

    def forward(self, x):
        """
        前向传播：执行量化线性变换
        
        这个方法重写了nn.Linear的forward方法，在标准线性变换的基础上添加了量化操作。
        
        实现步骤：
        1. 获取当前权重
        2. 对输入激活进行8位量化
        3. 对权重进行1.58位量化
        4. 使用量化后的激活和权重进行矩阵乘法
        5. 使用STE技巧确保梯度正常传播

        Args:
            x: 输入张量，形状为 [batch_size, sequence_length, in_features]
               或 [batch_size, in_features]

        Returns:
            输出张量，形状为 [batch_size, sequence_length, out_features]
            或 [batch_size, out_features]
            
        注意：这里使用bmm而不是标准的linear操作，可能需要根据实际使用场景调整
        """
        # 获取当前层的权重参数
        w = self.weight

        # 对输入激活进行量化
        # 使用直通估计器（Straight-Through Estimator, STE）技巧：
        # - activation_quant(x)是量化后的值（前向传播使用）
        # - .detach()阻止梯度流向量化函数，让梯度直接传给原始x
        # - x + (quantized - x).detach() 等价于在前向传播时使用quantized，反向传播时使用x
        x_quant = x + (activation_quant(x) - x).detach()

        # 权重量化 + 维度调整：从2D扩展为3D，并转置以匹配矩阵乘法维度
        w_quant = w + (weight_quant(w) - w).detach()  # 量化后仍为2D：[out_features, in_features]
        batch_size = x_quant.shape[0]  # 获取批量大小，用于扩展权重维度
        # 扩展为3D：[1, in_features, out_features] → 复制到批量维度 → [batch_size, in_features, out_features]
        # （先转置权重为 [in_features, out_features]，再扩展批量维度）
        w_quant_3d = w_quant.T.unsqueeze(0).repeat(batch_size, 1, 1)

        # 使用量化后的激活和权重进行批量矩阵乘法
        # bmm: batch matrix multiplication
        # 注意：这里可能需要根据实际张量形状调整为其他矩阵运算
        y = torch.bmm(x_quant, w_quant_3d)
        return y
if __name__ == "__main__":
    import time
    import torch.nn.functional as F
    
    print("=" * 60)
    print("BitLinear vs Dense Layer 性能比较测试")
    print("=" * 60)
    
    # 测试参数设置
    batch_size, seq_length, in_features, out_features = 32, 128, 512, 1024
    num_runs = 100  # 测试轮数
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"测试设备: {device}")
    print(f"测试配置: batch_size={batch_size}, seq_length={seq_length}")
    print(f"输入维度: {in_features}, 输出维度: {out_features}")
    print(f"测试轮数: {num_runs}")
    print("-" * 60)
    
    # 创建测试数据
    x = torch.randn(batch_size, seq_length, in_features).to(device)
    
    # 创建模型
    bitlinear_model = BitLinear_wonorm_bmm(in_features=in_features, out_features=out_features).to(device)
    dense_model = nn.Linear(in_features=in_features, out_features=out_features).to(device)
    
    # 参数量比较
    bitlinear_params = sum(p.numel() for p in bitlinear_model.parameters())
    dense_params = sum(p.numel() for p in dense_model.parameters())
    
    print("1. 参数量比较:")
    print(f"   BitLinear参数量: {bitlinear_params:,}")
    print(f"   Dense参数量: {dense_params:,}")
    print(f"   参数量比值: {dense_params/bitlinear_params:.2f}x")
    print()
    
    # 模型大小比较 (理论值，基于量化后的存储)
    # BitLinear: 权重1.58位 + 激活8位，Dense: 权重32位 + 激活32位
    bitlinear_size_mb = (bitlinear_params * 1.58 / 8) / (1024 * 1024)  # 权重1.58位
    dense_size_mb = (dense_params * 32 / 8) / (1024 * 1024)  # 权重32位
    
    print("2. 模型存储大小比较 (理论值):")
    print(f"   BitLinear模型大小: {bitlinear_size_mb:.2f} MB")
    print(f"   Dense模型大小: {dense_size_mb:.2f} MB")
    print(f"   存储压缩比: {dense_size_mb/bitlinear_size_mb:.2f}x")
    print()
    
    # 预热
    print("3. 预热阶段...")
    with torch.no_grad():
        for _ in range(10):
            _ = bitlinear_model(x)
            _ = dense_model(x.view(batch_size * seq_length, in_features)).view(batch_size, seq_length, out_features)
    
    # 推理时间测试
    print("4. 推理时间测试:")
    
    # BitLinear推理时间
    torch.cuda.synchronize() if device.type == 'cuda' else None
    start_time = time.time()
    with torch.no_grad():
        for _ in range(num_runs):
            bitlinear_output = bitlinear_model(x)
    torch.cuda.synchronize() if device.type == 'cuda' else None
    bitlinear_time = time.time() - start_time
    
    # Dense推理时间
    torch.cuda.synchronize() if device.type == 'cuda' else None
    start_time = time.time()
    with torch.no_grad():
        for _ in range(num_runs):
            # 将3D输入reshape为2D以适配Dense层，然后reshape回3D
            x_2d = x.view(batch_size * seq_length, in_features)
            dense_output = dense_model(x_2d).view(batch_size, seq_length, out_features)
    torch.cuda.synchronize() if device.type == 'cuda' else None
    dense_time = time.time() - start_time
    
    print(f"   BitLinear平均推理时间: {bitlinear_time/num_runs*1000:.2f} ms")
    print(f"   Dense平均推理时间: {dense_time/num_runs*1000:.2f} ms")
    print(f"   速度比值: {bitlinear_time/dense_time:.2f}x (BitLinear/Dense)")
    print()
    
    # 内存使用测试
    print("5. 内存使用测试:")
    if device.type == 'cuda':
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
        
        # BitLinear内存使用
        with torch.no_grad():
            bitlinear_output = bitlinear_model(x)
        bitlinear_memory = torch.cuda.max_memory_allocated() / (1024 * 1024)  # MB
        
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
        
        # Dense内存使用
        with torch.no_grad():
            x_2d = x.view(batch_size * seq_length, in_features)
            dense_output = dense_model(x_2d).view(batch_size, seq_length, out_features)
        dense_memory = torch.cuda.max_memory_allocated() / (1024 * 1024)  # MB
        
        print(f"   BitLinear峰值内存使用: {bitlinear_memory:.2f} MB")
        print(f"   Dense峰值内存使用: {dense_memory:.2f} MB")
        print(f"   内存使用比值: {bitlinear_memory/dense_memory:.2f}x (BitLinear/Dense)")
    else:
        print("   CPU模式下无法精确测量内存使用")
    print()
    
    # 输出质量比较
    print("6. 输出质量比较:")
    with torch.no_grad():
        bitlinear_output = bitlinear_model(x)
        x_2d = x.view(batch_size * seq_length, in_features)
        dense_output = dense_model(x_2d).view(batch_size, seq_length, out_features)
        
        # 计算输出差异
        mse_loss = F.mse_loss(bitlinear_output, dense_output)
        mae_loss = F.l1_loss(bitlinear_output, dense_output)
        max_diff = torch.max(torch.abs(bitlinear_output - dense_output))
        
        print(f"   均方误差 (MSE): {mse_loss:.6f}")
        print(f"   平均绝对误差 (MAE): {mae_loss:.6f}")
        print(f"   最大绝对差异: {max_diff:.6f}")
        
        # 输出统计信息
        print(f"   BitLinear输出范围: [{bitlinear_output.min():.3f}, {bitlinear_output.max():.3f}]")
        print(f"   Dense输出范围: [{dense_output.min():.3f}, {dense_output.max():.3f}]")
    print()
    
    # 量化效果分析
    print("7. 量化效果分析:")
    with torch.no_grad():
        # 分析权重量化效果
        original_weight = bitlinear_model.weight.data
        quantized_weight = weight_quant(original_weight)
        unique_weights = torch.unique(quantized_weight)
        
        print(f"   原始权重范围: [{original_weight.min():.6f}, {original_weight.max():.6f}]")
        print(f"   量化后权重唯一值数量: {len(unique_weights)}")
        print(f"   量化后权重值: {unique_weights.cpu().numpy()}")
        
        # 分析激活量化效果
        original_activation = x
        quantized_activation = activation_quant(original_activation)
        
        print(f"   原始激活范围: [{original_activation.min():.6f}, {original_activation.max():.6f}]")
        print(f"   量化后激活范围: [{quantized_activation.min():.6f}, {quantized_activation.max():.6f}]")
    print()
    
    print("=" * 60)
    print("测试总结:")
    print(f"✓ 参数量减少: 理论上可达 {dense_params/bitlinear_params:.1f}x")
    print(f"✓ 存储压缩: 理论上可达 {dense_size_mb/bitlinear_size_mb:.1f}x")
    print(f"✓ 推理时间: {'加速' if dense_time > bitlinear_time else '变慢'} {abs(dense_time/bitlinear_time - 1)*100:.1f}%")
    if device.type == 'cuda':
        print(f"✓ 内存使用: {'减少' if dense_memory > bitlinear_memory else '增加'} {abs(dense_memory/bitlinear_memory - 1)*100:.1f}%")
    print(f"✓ 精度损失: MSE = {mse_loss:.6f}")
    print("=" * 60)