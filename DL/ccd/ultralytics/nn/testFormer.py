import torch
import torch.nn as nn
import math
import torch.nn.functional as F
# from ultralytics.nn.modules.effKAN import KAN
# from ultralytics.nn.modules.dynamic_tanh import DynamicTanh

class DynamicTanh(nn.Module):
    def __init__(self, normalized_shape, channels_last, alpha_init_value=0.5):
        super().__init__()
        self.normalized_shape = normalized_shape
        self.alpha_init_value = alpha_init_value
        self.channels_last = channels_last

        self.alpha = nn.Parameter(torch.ones(1) * alpha_init_value)
        self.weight = nn.Parameter(torch.ones(normalized_shape))
        self.bias = nn.Parameter(torch.zeros(normalized_shape))

    def forward(self, x):
        x = torch.tanh(self.alpha * x)
        if self.channels_last:
            x = x * self.weight + self.bias
        else:
            x = x * self.weight[:, None, None] + self.bias[:, None, None]
        return x

    def extra_repr(self):
        return f"normalized_shape={self.normalized_shape}, alpha_init_value={self.alpha_init_value}, channels_last={self.channels_last}"

class KANLinear(torch.nn.Module):
    def __init__(
            self,
            in_features,
            out_features,
            grid_size=5,
            spline_order=3,
            scale_noise=0.1,
            scale_base=1.0,
            scale_spline=1.0,
            enable_standalone_scale_spline=True,
            base_activation=torch.nn.SiLU,
            grid_eps=0.02,
            grid_range=[-1, 1],
    ):
        super(KANLinear, self).__init__()
        self.in_features = in_features
        self.out_features = out_features
        self.grid_size = grid_size
        self.spline_order = spline_order

        h = (grid_range[1] - grid_range[0]) / grid_size

        grid = (
            (
                    torch.arange(-spline_order, grid_size + spline_order + 1) * h
                    + grid_range[0]
            )
            .expand(in_features, -1)
            .contiguous()
        )

        self.register_buffer("grid", grid)

        self.base_weight = torch.nn.Parameter(torch.Tensor(out_features, in_features))

        self.spline_weight = torch.nn.Parameter(
            torch.Tensor(out_features, in_features, grid_size + spline_order)
        )

        if enable_standalone_scale_spline:
            self.spline_scaler = torch.nn.Parameter(
                torch.Tensor(out_features, in_features)
            )

        self.scale_noise = scale_noise
        self.scale_base = scale_base
        self.scale_spline = scale_spline
        self.enable_standalone_scale_spline = enable_standalone_scale_spline
        self.base_activation = base_activation()
        self.grid_eps = grid_eps

        self.reset_parameters()

    def reset_parameters(self):

        torch.nn.init.kaiming_uniform_(self.base_weight, a=math.sqrt(5) * self.scale_base)

        with torch.no_grad():

            noise = (
                    (
                            torch.rand(self.grid_size + 1, self.in_features, self.out_features)
                            - 1 / 2
                    )
                    * self.scale_noise
                    / self.grid_size
            )

            self.spline_weight.data.copy_(
                (self.scale_spline if not self.enable_standalone_scale_spline else 1.0)
                * self.curve2coeff(
                    self.grid.T[self.spline_order: -self.spline_order],
                    noise,
                )
            )

            if self.enable_standalone_scale_spline:
                torch.nn.init.kaiming_uniform_(self.spline_scaler, a=math.sqrt(5) * self.scale_spline)

    def b_splines(self, x: torch.Tensor):

        assert x.dim() == 2 and x.size(1) == self.in_features

        grid: torch.Tensor = self.grid
        x = x.unsqueeze(-1)

        bases = ((x >= grid[:, :-1]) & (x < grid[:, 1:])).to(x.dtype)

        for k in range(1, self.spline_order + 1):
            bases = (
                            (x - grid[:, : -(k + 1)])
                            / (grid[:, k:-1] - grid[:, : -(k + 1)])
                            * bases[:, :, :-1]
                    ) + (
                            (grid[:, k + 1:] - x)
                            / (grid[:, k + 1:] - grid[:, 1:(-k)])
                            * bases[:, :, 1:]
                    )

        assert bases.size() == (
            x.size(0),
            self.in_features,
            self.grid_size + self.spline_order,
        )
        return bases.contiguous()

    def curve2coeff(self, x: torch.Tensor, y: torch.Tensor):

        assert x.dim() == 2 and x.size(1) == self.in_features
        assert y.size() == (x.size(0), self.in_features, self.out_features)

        A = self.b_splines(x).transpose(0, 1)
        B = y.transpose(0, 1)

        solution = torch.linalg.lstsq(A, B).solution

        result = solution.permute(2, 0, 1)

        assert result.size() == (
            self.out_features,
            self.in_features,
            self.grid_size + self.spline_order,
        )
        return result.contiguous()

    @property
    def scaled_spline_weight(self):

        return self.spline_weight * (
            self.spline_scaler.unsqueeze(-1)
            if self.enable_standalone_scale_spline
            else 1.0
        )

    def forward(self, x: torch.Tensor):

        assert x.size(-1) == self.in_features
        original_shape = x.shape

        x = x.reshape(-1, self.in_features)

        x = x.to(dtype=self.base_weight.dtype, device=self.base_weight.device)

        base_output = F.linear(self.base_activation(x), self.base_weight)

        spline_output = F.linear(
            self.b_splines(x).view(x.size(0), -1),
            self.scaled_spline_weight.view(self.out_features, -1),
        )

        output = base_output + spline_output

        output = output.view(*original_shape[:-1], self.out_features)
        return output

    @torch.no_grad()
    def update_grid(self, x: torch.Tensor, margin=0.01):

        if x.dim() != 2:
            # 如果输入不是二维，将其重塑为二维
            original_shape = x.shape
            x = x.reshape(-1, self.in_features)

        assert x.size(1) == self.in_features, f"输入特征维度 {x.size(1)} 不匹配层的输入维度 {self.in_features}"
        batch = x.size(0)

        x = x.to(dtype=self.grid.dtype, device=self.grid.device)

        splines = self.b_splines(x)  # (batch, in, coeff)
        splines = splines.permute(1, 0, 2)  # (in, batch, coeff)
        orig_coeff = self.scaled_spline_weight  # (out, in, coeff)
        orig_coeff = orig_coeff.permute(1, 2, 0)  # (in, coeff, out)

        unreduced_spline_output = torch.bmm(splines, orig_coeff)  # (in, batch, out)
        unreduced_spline_output = unreduced_spline_output.permute(1, 0, 2)  # (batch, in, out)

        x_sorted = torch.sort(x, dim=0)[0]

        grid_adaptive = x_sorted[
            torch.linspace(
                0, batch - 1, self.grid_size + 1, dtype=torch.int64, device=x.device
            )
        ]

        uniform_step = (x_sorted[-1] - x_sorted[0] + 2 * margin) / self.grid_size
        grid_uniform = (
                torch.arange(
                    self.grid_size + 1, dtype=torch.float32, device=x.device
                ).unsqueeze(1)
                * uniform_step
                + x_sorted[0]
                - margin
        )

        grid = self.grid_eps * grid_uniform + (1 - self.grid_eps) * grid_adaptive

        grid = torch.concatenate(
            [
                grid[:1]
                - uniform_step
                * torch.arange(self.spline_order, 0, -1, device=x.device).unsqueeze(1),
                grid,
                grid[-1:]
                + uniform_step
                * torch.arange(1, self.spline_order + 1, device=x.device).unsqueeze(1),
            ],
            dim=0,
        )

        self.grid.copy_(grid.T)
        self.spline_weight.data.copy_(self.curve2coeff(x, unreduced_spline_output))

    def regularization_loss(self, regularize_activation=1.0, regularize_entropy=1.0):

        l1_fake = self.spline_weight.abs().mean(-1)
        regularization_loss_activation = l1_fake.sum()

        # 计算熵正则化
        p = l1_fake / regularization_loss_activation
        regularization_loss_entropy = -torch.sum(p * p.log())

        return (
                regularize_activation * regularization_loss_activation
                + regularize_entropy * regularization_loss_entropy
        )

class KAN(torch.nn.Module):

    def __init__(
            self,
            layers_hidden,
            grid_size=5,
            spline_order=3,
            scale_noise=0.1,
            scale_base=1.0,
            scale_spline=1.0,
            base_activation=torch.nn.SiLU,
            grid_eps=0.02,
            grid_range=[-1, 1],
    ):
        super(KAN, self).__init__()
        self.grid_size = grid_size
        self.spline_order = spline_order

        # 创建多层KAN网络
        self.layers = torch.nn.ModuleList()
        for in_features, out_features in zip(layers_hidden, layers_hidden[1:]):
            self.layers.append(
                KANLinear(
                    in_features,
                    out_features,
                    grid_size=grid_size,
                    spline_order=spline_order,
                    scale_noise=scale_noise,
                    scale_base=scale_base,
                    scale_spline=scale_spline,
                    base_activation=base_activation,
                    grid_eps=grid_eps,
                    grid_range=grid_range,
                )
            )

    def forward(self, x: torch.Tensor, update_grid=False):

        for layer in self.layers:
            if update_grid:
                # 确保传递给update_grid的输入是二维的
                x_2d = x.reshape(-1, x.size(-1)) if x.dim() > 2 else x
                layer.update_grid(x_2d)
            x = layer(x)
        return x

    def regularization_loss(self, regularize_activation=1.0, regularize_entropy=1.0):

        return sum(
            layer.regularization_loss(regularize_activation, regularize_entropy)
            for layer in self.layers
        )

class PatchEmbedding(nn.Module):
    def __init__(self, input_dim, hidden_dim):
        super().__init__()
        self.proj = nn.Linear(input_dim, hidden_dim)

    def forward(self, x):
        # x: (B, N, input_dim)
        return self.proj(x)  # (B, N, hidden_dim)

class MultiHeadAttention(nn.Module):
    def __init__(self, dim, num_heads=4, dropout=0.1):
        super().__init__()
        self.num_heads = num_heads
        self.head_dim = dim // num_heads
        assert dim % num_heads == 0, "dim must be divisible by num_heads"

        self.qkv = nn.Linear(dim, dim * 3)
        self.out_proj = nn.Linear(dim, dim)
        self.dropout = nn.Dropout(dropout)

    def forward(self, x):
        B, N, C = x.shape
        qkv = self.qkv(x).reshape(B, N, 3, self.num_heads, self.head_dim)
        q, k, v = qkv.permute(2, 0, 3, 1, 4)  # (3, B, num_heads, N, head_dim)

        attn = (q @ k.transpose(-2, -1)) / (self.head_dim ** 0.5)
        attn = attn.softmax(dim=-1)
        attn = self.dropout(attn)

        out = (attn @ v).transpose(1, 2).reshape(B, N, C)
        out = self.out_proj(out)
        return out

class MatMulFree(nn.Module):
    def __init__(self, dim):
        super().__init__()
        # self.fc1 = nn.Conv1d(dim, dim, kernel_size=1, groups=dim)  # depthwise conv
        # self.fc2 = nn.Conv1d(dim, dim, kernel_size=1)
        # self.act = nn.GELU()

    def forward(self, x):
        # x: (B, N, C)
        # x = x.transpose(1, 2)  # (B, C, N)
        # x = self.fc1(x)
        # x = self.act(x)
        # x = self.fc2(x)
        # x = x.transpose(1, 2)  # back to (B, N, C)
        return x

class TransformerBlock(nn.Module):
    def __init__(self, dim, num_heads, mlp_hidden_dim):
        super().__init__()
        self.norm1 = nn.LayerNorm(dim)
        self.dyt1 = DynamicTanh(dim, channels_last=True)
        self.attn = MultiHeadAttention(dim, num_heads=num_heads)

        self.norm2 = nn.LayerNorm(dim)
        self.dyt2 = DynamicTanh(dim, channels_last=True)
        self.kan = KAN([dim, mlp_hidden_dim, dim])  # KAN 替代 MLP
        self.matmul_free = MatMulFree(dim)

    def forward(self, x):
        # ---- Attention Block ----
        h = self.dyt1(self.norm1(x))
        x = x + self.attn(h)  # 残差

        # ---- Feed Forward Block ----
        h = self.dyt2(self.norm2(x))
        h = self.kan(h)       # KAN
        h = self.matmul_free(h)  # MatMul-Free
        x = x + h             # 残差
        return x

class LKTR(nn.Module):
    def __init__(self, input_dim, hidden_dim, num_layers, seq_len, num_heads=4, output_dim=3):
        super().__init__()
        self.embed = PatchEmbedding(input_dim, hidden_dim)

        # 可学习的位置编码
        self.pos_embedding = nn.Parameter(torch.randn(1, seq_len, hidden_dim))

        self.layers = nn.ModuleList([
            TransformerBlock(hidden_dim, num_heads, mlp_hidden_dim=hidden_dim*2)
            for _ in range(num_layers)
        ])

        self.norm = nn.LayerNorm(hidden_dim)
        self.fc_out = nn.Linear(hidden_dim, output_dim)  # 分类头

    def forward(self, x):
        # x: (B, N, input_dim)
        x = self.embed(x)  # (B, N, hidden_dim)

        # 加上位置编码
        x = x + self.pos_embedding

        for blk in self.layers:
            x = blk(x)

        x = self.norm(x)

        # mean pooling
        x = x.mean(dim=1)  # (B, hidden_dim)
        out = self.fc_out(x)  # (B, output_dim)
        return out

def test_model_layers(model, model_name, input_data):
    """测试模型并输出每层的数据形状和部分数值"""
    print(f"\n{'=' * 50}")
    print(f"测试模型: {model_name}")
    print(f"{'=' * 50}")

    model.eval()  # 设置为评估模式

    # 注册钩子函数来捕获中间层输出
    layer_outputs = []
    hooks = []

    def hook_fn(module, input,output):
        if hasattr(output, 'shape'):
            layer_outputs.append({
                'layer_name': str(module.__class__.__name__),
                'output_shape': output.shape,
                'output_sample': output.detach()[:1, :min(5, output.shape[-1])] if len(
                    output.shape) > 1 else output.detach()[:5]
            })
        elif isinstance(output, tuple):
            # 处理LSTM/GRU返回的元组输出
            for i, out in enumerate(output):
                if hasattr(out, 'shape'):
                    layer_outputs.append({
                        'layer_name': f"{str(module.__class__.__name__)}_output_{i}",
                        'output_shape': out.shape,
                        'output_sample': out.detach()[:1, :min(5, out.shape[-1])] if len(
                            out.shape) > 1 else out.detach()[:5]
                    })

    # 为所有子模块注册钩子
    for name, module in model.named_modules():
        if len(list(module.children())) == 0:  # 只为叶子节点注册钩子
            hook = module.register_forward_hook(hook_fn)
            hooks.append(hook)

    # 前向传播
    with torch.no_grad():
        output = model(input_data)

    # 输出结果
    print(f"输入形状: {input_data.shape}")
    print(f"输入样本: {input_data[0, :2, :].flatten()}")

    print(f"\n各层输出信息:")
    for i, layer_info in enumerate(layer_outputs):
        print(f"第{i + 1}层 - {layer_info['layer_name']}:")
        print(f"  输出形状: {layer_info['output_shape']}")
        print(f"  输出样本: {layer_info['output_sample'].flatten()[:10]}")  # 只显示前10个值

    print(f"\n最终输出:")
    print(f"  形状: {output.shape}")
    print(f"  数值: {output.flatten()}")

    # 清理钩子
    for hook in hooks:
        hook.remove()

    return output

if __name__ == "__main__":

    torch.manual_seed(42)
    batch_size = 2
    sequence_length = 10
    input_dim = 5
    hidden_dim = 16
    num_layers = 2
    output_dim = 3
    input_data = torch.randn(batch_size, sequence_length, input_dim)
    print(f"输入参数: batch_size={batch_size}, sequence_length={sequence_length}, input_dim={input_dim}")
    print(f"模型参数: hidden_dim={hidden_dim}, num_layers={num_layers}, output_dim={output_dim}")

    model=LKTR(input_dim, num_heads=4, hidden_dim=16 ,num_layers=2, seq_len=sequence_length,output_dim=output_dim)

    output = test_model_layers(model, "LKTR", input_data)
    print(f"{'LKTR':20}: {output.shape} - {output.flatten()}")
    total_params = sum(p.numel() for p in model.parameters())
    trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"{'LKTR':20}: 总参数={total_params:6d}, 可训练参数={trainable_params:6d}")