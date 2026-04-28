import torch as th
import numpy as np

# 这是受Kolmogorov-Arnold Networks启发的实现，但使用1D傅里叶系数而不是样条系数
# 由于傅里叶函数比样条函数更密集（全局 vs 局部），应该更容易优化
# 一旦收敛，你可以用样条逼近替换1D函数以获得更快的评估速度，同时几乎得到相同的结果
# 使用傅里叶而不是样条的另一个优势是函数是周期性的，因此在数值上更有界
# 避免了超出网格的问题

class NaiveFourierKANLayer(th.nn.Module):
    """
    基于傅里叶变换的KAN层实现
    
    这个实现使用傅里叶系数来表示KAN中的一维函数，相比于B样条方法有以下优势：
    1. 傅里叶基函数是全局的，比局部的样条基函数更容易优化
    2. 傅里叶函数具有周期性，数值上更稳定，避免了超出网格范围的问题
    3. 可以通过调整网格大小来控制函数的复杂度
    
    Args:
        inputdim (int): 输入维度
        outdim (int): 输出维度
        gridsize (int): 傅里叶级数的项数，决定了函数的复杂度
        addbias (bool): 是否添加偏置项，默认为True
        smooth_initialization (bool): 是否使用平滑初始化，默认为False
                                    如果为True，高频系数会被衰减，使函数在初始化时更平滑
    """
    def __init__(self, inputdim, outdim, gridsize, addbias=True, smooth_initialization=False):
        super(NaiveFourierKANLayer, self).__init__()
        self.gridsize = gridsize  # 傅里叶级数的项数
        self.addbias = addbias   # 是否使用偏置
        self.inputdim = inputdim # 输入维度
        self.outdim = outdim     # 输出维度
        
        # 使用平滑初始化时，傅里叶系数会根据频率的平方进行衰减
        # 这使得KAN的标量函数在初始化时更加平滑
        # 不使用平滑初始化时，高网格大小会导致高频标量函数，
        # 具有高导数和相似输入之间的低相关性
        grid_norm_factor = (th.arange(gridsize) + 1)**2 if smooth_initialization else np.sqrt(gridsize)
        
        # 标准化选择使得如果给定输入的每个坐标都具有单位方差，
        # 那么输出的每个坐标也具有单位方差，
        # 这与各种尺寸无关
        # fouriercoeffs的形状：[2, outdim, inputdim, gridsize]
        # 第一个维度2表示cos和sin的系数
        self.fouriercoeffs = th.nn.Parameter(
            th.randn(2, outdim, inputdim, gridsize) / 
            (np.sqrt(inputdim) * grid_norm_factor)
        )
        
        # 可选的偏置项
        if self.addbias:
            self.bias = th.nn.Parameter(th.zeros(1, outdim))

    def forward(self, x):
        """
        前向传播
        
        计算每个输入坐标的傅里叶级数，然后对所有输入维度求和
        
        数学原理：
        对于每个输入坐标x_i，计算傅里叶级数：
        f_i(x_i) = Σ_k [a_{i,k} * cos(k * x_i) + b_{i,k} * sin(k * x_i)]
        
        最终输出是所有输入维度的函数值之和：
        output_j = Σ_i f_{j,i}(x_i) + bias_j
        
        Args:
            x (torch.Tensor): 输入张量，形状为 (..., inputdim)
            
        Returns:
            torch.Tensor: 输出张量，形状为 (..., outdim)
        """
        xshp = x.shape
        outshape = xshp[0:-1] + (self.outdim,)  # 保持除最后一维外的所有维度
        x = th.reshape(x, (-1, self.inputdim))   # 重塑为二维张量便于处理
        
        # 从1开始，因为常数项在偏置中处理
        # k的形状：[1, 1, 1, gridsize]，用于广播
        k = th.reshape(th.arange(1, self.gridsize + 1, device=x.device), (1, 1, 1, self.gridsize))
        
        # 重塑x以便与k进行广播运算
        # xrshp的形状：[batch_size, 1, inputdim, 1]
        xrshp = th.reshape(x, (x.shape[0], 1, x.shape[1], 1))
        
        # 这个部分应该被融合以避免占用过多内存
        # 计算cos和sin项
        # c和s的形状：[batch_size, 1, inputdim, gridsize]
        c = th.cos(k * xrshp)  # cos(k * x_i) 对所有频率k
        s = th.sin(k * xrshp)  # sin(k * x_i) 对所有频率k
        
        # 计算各个函数的插值，这些函数由每个输入坐标的傅里叶系数定义，然后求和
        # fouriercoeffs[0:1]是cos项的系数，形状：[1, outdim, inputdim, gridsize]
        # 沿着输入维度(-2)和频率维度(-1)求和
        y = th.sum(c * self.fouriercoeffs[0:1], (-2, -1))
        # fouriercoeffs[1:2]是sin项的系数
        y += th.sum(s * self.fouriercoeffs[1:2], (-2, -1))
        
        # 添加偏置项
        if self.addbias:
            y += self.bias
        # 融合结束
        
        '''
        # 你可以使用einsum来减少内存使用
        # 虽然仍然不如完全融合好，但应该有所帮助
        # 不过einsum通常更慢
        c = th.reshape(c, (1, x.shape[0], x.shape[1], self.gridsize))
        s = th.reshape(s, (1, x.shape[0], x.shape[1], self.gridsize))
        y2 = th.einsum("dbik,djik->bj", th.concat([c, s], axis=0), self.fouriercoeffs)
        if self.addbias:
            y2 += self.bias
        diff = th.sum((y2 - y)**2)
        print("diff")
        print(diff)  # 应该约等于0
        '''
        
        # 恢复原始形状
        y = th.reshape(y, outshape)
        return y


def demo():
    """
    演示函数，展示如何使用NaiveFourierKANLayer
    
    这个演示包括：
    1. 基本的前向传播
    2. 序列数据的处理
    3. 输出统计信息的验证
    """
    # 设置演示参数
    bs = 10          # 批大小
    L = 3            # 序列长度（用于展示额外维度的批处理，类似Linear层）
    inputdim = 50    # 输入维度
    hidden = 200     # 隐藏层维度
    outdim = 100     # 输出维度
    gridsize = 300   # 傅里叶级数项数

    device = "cpu"   # 设备选择，可以是"cuda"

    # 创建两层Fourier KAN网络
    fkan1 = NaiveFourierKANLayer(inputdim, hidden, gridsize).to(device)
    fkan2 = NaiveFourierKANLayer(hidden, outdim, gridsize).to(device)

    # 基本示例：处理二维输入
    print("=== 基本示例 ===")
    x0 = th.randn(bs, inputdim).to(device)

    h = fkan1(x0)  # 第一层前向传播
    y = fkan2(h)   # 第二层前向传播
    
    print("x0.shape:", x0.shape)
    print("h.shape:", h.shape)
    print("隐藏层均值:", th.mean(h))
    print("隐藏层方差的均值:", th.mean(th.var(h, -1)))

    print("y.shape:", y.shape)
    print("输出均值:", th.mean(y))
    print("输出方差的均值:", th.mean(th.var(y, -1)))

    print("\n" + "="*50)
    print("=== 序列示例 ===")
    
    # 序列示例：处理三维输入（批大小，序列长度，特征维度）
    xseq = th.randn(bs, L, inputdim).to(device)

    h = fkan1(xseq)  # KAN层可以处理任意维度的输入，只要最后一维是特征维度
    y = fkan2(h)
    
    print("xseq.shape:", xseq.shape)
    print("h.shape:", h.shape)
    print("隐藏层均值:", th.mean(h))
    print("隐藏层方差的均值:", th.mean(th.var(h, -1)))

    print("y.shape:", y.shape)
    print("输出均值:", th.mean(y))
    print("输出方差的均值:", th.mean(th.var(y, -1)))


if __name__ == "__main__":
    demo()
