# Ultralytics YOLO 🚀, AGPL-3.0 license
"""Transformer modules."""

import math

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.nn.init import constant_, xavier_uniform_

from .conv import Conv
from .utils import _get_clones, inverse_sigmoid, multi_scale_deformable_attn_pytorch
from .dynamic_tanh import DynamicTanh
from .bitnet import BitLinear_wonorm_bmm

__all__ = (
    "TransformerEncoderLayer",
    "TransformerLayer",
    "TransformerBlock",
    "MLPBlock",
    "LayerNorm2d",
    "AIFI",
    "DeformableTransformerDecoder",
    "DeformableTransformerDecoderLayer",
    "MSDeformAttn",
    "MLP",
)


class TransformerEncoderLayer(nn.Module):
    """Defines a single layer of the transformer encoder."""

    def __init__(self, c1, cm=2048, num_heads=8, dropout=0.0, act=nn.GELU(), normalize_before=False):
        """Initialize the TransformerEncoderLayer with specified parameters."""
        super().__init__()
        from ...utils.torch_utils import TORCH_1_9

        if not TORCH_1_9:
            raise ModuleNotFoundError(
                "TransformerEncoderLayer() requires torch>=1.9 to use nn.MultiheadAttention(batch_first=True)."
            )
        self.ma = nn.MultiheadAttention(c1, num_heads, dropout=dropout, batch_first=True)
        # Implementation of Feedforward model
        self.fc1 = nn.Linear(c1, cm)
        self.fc2 = nn.Linear(cm, c1)

        self.norm1 = nn.LayerNorm(c1)
        self.norm2 = nn.LayerNorm(c1)
        self.dropout = nn.Dropout(dropout)
        self.dropout1 = nn.Dropout(dropout)
        self.dropout2 = nn.Dropout(dropout)

        self.act = act
        self.normalize_before = normalize_before

    @staticmethod
    def with_pos_embed(tensor, pos=None):
        """Add position embeddings to the tensor if provided."""
        return tensor if pos is None else tensor + pos

    def forward_post(self, src, src_mask=None, src_key_padding_mask=None, pos=None):
        """Performs forward pass with post-normalization."""
        q = k = self.with_pos_embed(src, pos)
        src2 = self.ma(q, k, value=src, attn_mask=src_mask, key_padding_mask=src_key_padding_mask)[0]
        src = src + self.dropout1(src2)
        src = self.norm1(src)
        src2 = self.fc2(self.dropout(self.act(self.fc1(src))))
        src = src + self.dropout2(src2)
        return self.norm2(src)

    def forward_pre(self, src, src_mask=None, src_key_padding_mask=None, pos=None):
        """Performs forward pass with pre-normalization."""
        src2 = self.norm1(src)
        q = k = self.with_pos_embed(src2, pos)
        src2 = self.ma(q, k, value=src2, attn_mask=src_mask, key_padding_mask=src_key_padding_mask)[0]
        src = src + self.dropout1(src2)
        src2 = self.norm2(src)
        src2 = self.fc2(self.dropout(self.act(self.fc1(src2))))
        return src + self.dropout2(src2)

    def forward(self, src, src_mask=None, src_key_padding_mask=None, pos=None):
        """Forward propagates the input through the encoder module."""
        if self.normalize_before:
            return self.forward_pre(src, src_mask, src_key_padding_mask, pos)
        return self.forward_post(src, src_mask, src_key_padding_mask, pos)


class AIFI(TransformerEncoderLayer):
    """Defines the AIFI transformer layer."""

    def __init__(self, c1, cm=2048, num_heads=8, dropout=0, act=nn.GELU(), normalize_before=False):
        """Initialize the AIFI instance with specified parameters."""
        super().__init__(c1, cm, num_heads, dropout, act, normalize_before)

    def forward(self, x):
        """Forward pass for the AIFI transformer layer."""
        c, h, w = x.shape[1:]
        pos_embed = self.build_2d_sincos_position_embedding(w, h, c)
        # Flatten [B, C, H, W] to [B, HxW, C]
        x = super().forward(x.flatten(2).permute(0, 2, 1), pos=pos_embed.to(device=x.device, dtype=x.dtype))
        return x.permute(0, 2, 1).view([-1, c, h, w]).contiguous()

    @staticmethod
    def build_2d_sincos_position_embedding(w, h, embed_dim=256, temperature=10000.0):
        """Builds 2D sine-cosine position embedding."""
        assert embed_dim % 4 == 0, "Embed dimension must be divisible by 4 for 2D sin-cos position embedding"
        grid_w = torch.arange(w, dtype=torch.float32)
        grid_h = torch.arange(h, dtype=torch.float32)
        grid_w, grid_h = torch.meshgrid(grid_w, grid_h, indexing="ij")
        pos_dim = embed_dim // 4
        omega = torch.arange(pos_dim, dtype=torch.float32) / pos_dim
        omega = 1.0 / (temperature**omega)

        out_w = grid_w.flatten()[..., None] @ omega[None]
        out_h = grid_h.flatten()[..., None] @ omega[None]

        return torch.cat([torch.sin(out_w), torch.cos(out_w), torch.sin(out_h), torch.cos(out_h)], 1)[None]


class TransformerLayer(nn.Module):
    """Transformer layer https://arxiv.org/abs/2010.11929 (LayerNorm layers removed for better performance)."""

    def __init__(self, c, num_heads):
        """Initializes a self-attention mechanism using linear transformations and multi-head attention."""
        super().__init__()
        self.q = nn.Linear(c, c, bias=False)
        self.k = nn.Linear(c, c, bias=False)
        self.v = nn.Linear(c, c, bias=False)
        self.ma = nn.MultiheadAttention(embed_dim=c, num_heads=num_heads)
        self.fc1 = nn.Linear(c, c, bias=False)
        self.fc2 = nn.Linear(c, c, bias=False)

    def forward(self, x):
        """Apply a transformer block to the input x and return the output."""
        x = self.ma(self.q(x), self.k(x), self.v(x))[0] + x
        return self.fc2(self.fc1(x)) + x


class TransformerBlock(nn.Module):
    """Vision Transformer https://arxiv.org/abs/2010.11929."""

    def __init__(self, c1, c2, num_heads, num_layers):
        """Initialize a Transformer module with position embedding and specified number of heads and layers."""
        super().__init__()
        self.conv = None
        if c1 != c2:
            self.conv = Conv(c1, c2)
        self.linear = nn.Linear(c2, c2)  # learnable position embedding
        self.tr = nn.Sequential(*(TransformerLayer(c2, num_heads) for _ in range(num_layers)))
        self.c2 = c2

    def forward(self, x):
        """Forward propagates the input through the bottleneck module."""
        if self.conv is not None:
            x = self.conv(x)
        b, _, w, h = x.shape
        p = x.flatten(2).permute(2, 0, 1)
        return self.tr(p + self.linear(p)).permute(1, 2, 0).reshape(b, self.c2, w, h)


class MLPBlock(nn.Module):
    """Implements a single block of a multi-layer perceptron."""

    def __init__(self, embedding_dim, mlp_dim, act=nn.GELU):
        """Initialize the MLPBlock with specified embedding dimension, MLP dimension, and activation function."""
        super().__init__()
        self.lin1 = nn.Linear(embedding_dim, mlp_dim)
        self.lin2 = nn.Linear(mlp_dim, embedding_dim)
        self.act = act()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Forward pass for the MLPBlock."""
        return self.lin2(self.act(self.lin1(x)))


class MLP(nn.Module):
    """Implements a simple multi-layer perceptron (also called FFN)."""

    def __init__(self, input_dim, hidden_dim, output_dim, num_layers, act=nn.ReLU, sigmoid=False):
        """Initialize the MLP with specified input, hidden, output dimensions and number of layers."""
        super().__init__()
        self.num_layers = num_layers
        h = [hidden_dim] * (num_layers - 1)
        self.layers = nn.ModuleList(nn.Linear(n, k) for n, k in zip([input_dim] + h, h + [output_dim]))
        self.sigmoid = sigmoid
        self.act = act()

    def forward(self, x):
        """Forward pass for the entire MLP."""
        for i, layer in enumerate(self.layers):
            x = getattr(self, "act", nn.ReLU())(layer(x)) if i < self.num_layers - 1 else layer(x)
        return x.sigmoid() if getattr(self, "sigmoid", False) else x


class LayerNorm2d(nn.Module):
    """
    2D Layer Normalization module inspired by Detectron2 and ConvNeXt implementations.

    Original implementations in
    https://github.com/facebookresearch/detectron2/blob/main/detectron2/layers/batch_norm.py
    and
    https://github.com/facebookresearch/ConvNeXt/blob/main/models/convnext.py.
    """

    def __init__(self, num_channels, eps=1e-6):
        """Initialize LayerNorm2d with the given parameters."""
        super().__init__()
        self.weight = nn.Parameter(torch.ones(num_channels))
        self.bias = nn.Parameter(torch.zeros(num_channels))
        self.eps = eps

    def forward(self, x):
        """Perform forward pass for 2D layer normalization."""
        u = x.mean(1, keepdim=True)
        s = (x - u).pow(2).mean(1, keepdim=True)
        x = (x - u) / torch.sqrt(s + self.eps)
        return self.weight[:, None, None] * x + self.bias[:, None, None]


class MSDeformAttn(nn.Module):
    """
    Multiscale Deformable Attention Module based on Deformable-DETR and PaddleDetection implementations.

    https://github.com/fundamentalvision/Deformable-DETR/blob/main/models/ops/modules/ms_deform_attn.py
    """

    def __init__(self, d_model=256, n_levels=4, n_heads=8, n_points=4):
        """Initialize MSDeformAttn with the given parameters."""
        super().__init__()
        if d_model % n_heads != 0:
            raise ValueError(f"d_model must be divisible by n_heads, but got {d_model} and {n_heads}")
        _d_per_head = d_model // n_heads
        # Better to set _d_per_head to a power of 2 which is more efficient in a CUDA implementation
        assert _d_per_head * n_heads == d_model, "`d_model` must be divisible by `n_heads`"

        self.im2col_step = 64

        self.d_model = d_model
        self.n_levels = n_levels
        self.n_heads = n_heads
        self.n_points = n_points

        self.sampling_offsets = nn.Linear(d_model, n_heads * n_levels * n_points * 2)
        self.attention_weights = nn.Linear(d_model, n_heads * n_levels * n_points)
        self.value_proj = nn.Linear(d_model, d_model)
        self.output_proj = nn.Linear(d_model, d_model)

        self._reset_parameters()

    def _reset_parameters(self):
        """Reset module parameters."""
        constant_(self.sampling_offsets.weight.data, 0.0)
        thetas = torch.arange(self.n_heads, dtype=torch.float32) * (2.0 * math.pi / self.n_heads)
        grid_init = torch.stack([thetas.cos(), thetas.sin()], -1)
        grid_init = (
            (grid_init / grid_init.abs().max(-1, keepdim=True)[0])
            .view(self.n_heads, 1, 1, 2)
            .repeat(1, self.n_levels, self.n_points, 1)
        )
        for i in range(self.n_points):
            grid_init[:, :, i, :] *= i + 1
        with torch.no_grad():
            self.sampling_offsets.bias = nn.Parameter(grid_init.view(-1))
        constant_(self.attention_weights.weight.data, 0.0)
        constant_(self.attention_weights.bias.data, 0.0)
        xavier_uniform_(self.value_proj.weight.data)
        constant_(self.value_proj.bias.data, 0.0)
        xavier_uniform_(self.output_proj.weight.data)
        constant_(self.output_proj.bias.data, 0.0)

    def forward(self, query, refer_bbox, value, value_shapes, value_mask=None):
        """
        Perform forward pass for multiscale deformable attention.

        https://github.com/PaddlePaddle/PaddleDetection/blob/develop/ppdet/modeling/transformers/deformable_transformer.py

        Args:
            query (torch.Tensor): [bs, query_length, C]
            refer_bbox (torch.Tensor): [bs, query_length, n_levels, 2], range in [0, 1], top-left (0,0),
                bottom-right (1, 1), including padding area
            value (torch.Tensor): [bs, value_length, C]
            value_shapes (List): [n_levels, 2], [(H_0, W_0), (H_1, W_1), ..., (H_{L-1}, W_{L-1})]
            value_mask (Tensor): [bs, value_length], True for non-padding elements, False for padding elements

        Returns:
            output (Tensor): [bs, Length_{query}, C]
        """
        bs, len_q = query.shape[:2]
        len_v = value.shape[1]
        assert sum(s[0] * s[1] for s in value_shapes) == len_v

        value = self.value_proj(value)
        if value_mask is not None:
            value = value.masked_fill(value_mask[..., None], float(0))
        value = value.view(bs, len_v, self.n_heads, self.d_model // self.n_heads)
        sampling_offsets = self.sampling_offsets(query).view(bs, len_q, self.n_heads, self.n_levels, self.n_points, 2)
        attention_weights = self.attention_weights(query).view(bs, len_q, self.n_heads, self.n_levels * self.n_points)
        attention_weights = F.softmax(attention_weights, -1).view(bs, len_q, self.n_heads, self.n_levels, self.n_points)
        # N, Len_q, n_heads, n_levels, n_points, 2
        num_points = refer_bbox.shape[-1]
        if num_points == 2:
            offset_normalizer = torch.as_tensor(value_shapes, dtype=query.dtype, device=query.device).flip(-1)
            add = sampling_offsets / offset_normalizer[None, None, None, :, None, :]
            sampling_locations = refer_bbox[:, :, None, :, None, :] + add
        elif num_points == 4:
            add = sampling_offsets / self.n_points * refer_bbox[:, :, None, :, None, 2:] * 0.5
            sampling_locations = refer_bbox[:, :, None, :, None, :2] + add
        else:
            raise ValueError(f"Last dim of reference_points must be 2 or 4, but got {num_points}.")
        output = multi_scale_deformable_attn_pytorch(value, value_shapes, sampling_locations, attention_weights)
        return self.output_proj(output)


class DeformableTransformerDecoderLayer(nn.Module):
    """
    Deformable Transformer Decoder Layer inspired by PaddleDetection and Deformable-DETR implementations.

    https://github.com/PaddlePaddle/PaddleDetection/blob/develop/ppdet/modeling/transformers/deformable_transformer.py
    https://github.com/fundamentalvision/Deformable-DETR/blob/main/models/deformable_transformer.py
    """

    def __init__(self, d_model=256, n_heads=8, d_ffn=1024, dropout=0.0, act=nn.ReLU(), n_levels=4, n_points=4):
        """Initialize the DeformableTransformerDecoderLayer with the given parameters."""
        super().__init__()

        # Self attention
        self.self_attn = nn.MultiheadAttention(d_model, n_heads, dropout=dropout)
        self.dropout1 = nn.Dropout(dropout)
        self.norm1 = nn.LayerNorm(d_model)

        # Cross attention
        self.cross_attn = MSDeformAttn(d_model, n_levels, n_heads, n_points)
        self.dropout2 = nn.Dropout(dropout)
        self.norm2 = nn.LayerNorm(d_model)

        # FFN
        self.linear1 = nn.Linear(d_model, d_ffn)
        self.act = act
        self.dropout3 = nn.Dropout(dropout)
        self.linear2 = nn.Linear(d_ffn, d_model)
        self.dropout4 = nn.Dropout(dropout)
        self.norm3 = nn.LayerNorm(d_model)

    @staticmethod
    def with_pos_embed(tensor, pos):
        """Add positional embeddings to the input tensor, if provided."""
        return tensor if pos is None else tensor + pos

    def forward_ffn(self, tgt):
        """Perform forward pass through the Feed-Forward Network part of the layer."""
        tgt2 = self.linear2(self.dropout3(self.act(self.linear1(tgt))))
        tgt = tgt + self.dropout4(tgt2)
        return self.norm3(tgt)

    def forward(self, embed, refer_bbox, feats, shapes, padding_mask=None, attn_mask=None, query_pos=None):
        """Perform the forward pass through the entire decoder layer."""
        # Self attention
        q = k = self.with_pos_embed(embed, query_pos)
        tgt = self.self_attn(q.transpose(0, 1), k.transpose(0, 1), embed.transpose(0, 1), attn_mask=attn_mask)[
            0
        ].transpose(0, 1)
        embed = embed + self.dropout1(tgt)
        embed = self.norm1(embed)

        # Cross attention
        tgt = self.cross_attn(
            self.with_pos_embed(embed, query_pos), refer_bbox.unsqueeze(2), feats, shapes, padding_mask
        )
        embed = embed + self.dropout2(tgt)
        embed = self.norm2(embed)

        # FFN
        return self.forward_ffn(embed)


class DeformableTransformerDecoder(nn.Module):
    """
    Implementation of Deformable Transformer Decoder based on PaddleDetection.

    https://github.com/PaddlePaddle/PaddleDetection/blob/develop/ppdet/modeling/transformers/deformable_transformer.py
    """

    def __init__(self, hidden_dim, decoder_layer, num_layers, eval_idx=-1):
        """Initialize the DeformableTransformerDecoder with the given parameters."""
        super().__init__()
        self.layers = _get_clones(decoder_layer, num_layers)
        self.num_layers = num_layers
        self.hidden_dim = hidden_dim
        self.eval_idx = eval_idx if eval_idx >= 0 else num_layers + eval_idx

    def forward(
        self,
        embed,  # decoder embeddings
        refer_bbox,  # anchor
        feats,  # image features
        shapes,  # feature shapes
        bbox_head,
        score_head,
        pos_mlp,
        attn_mask=None,
        padding_mask=None,
    ):
        """Perform the forward pass through the entire decoder."""
        output = embed
        dec_bboxes = []
        dec_cls = []
        last_refined_bbox = None
        refer_bbox = refer_bbox.sigmoid()
        for i, layer in enumerate(self.layers):
            output = layer(output, refer_bbox, feats, shapes, padding_mask, attn_mask, pos_mlp(refer_bbox))

            bbox = bbox_head[i](output)
            refined_bbox = torch.sigmoid(bbox + inverse_sigmoid(refer_bbox))

            if self.training:
                dec_cls.append(score_head[i](output))
                if i == 0:
                    dec_bboxes.append(refined_bbox)
                else:
                    dec_bboxes.append(torch.sigmoid(bbox + inverse_sigmoid(last_refined_bbox)))
            elif i == self.eval_idx:
                dec_cls.append(score_head[i](output))
                dec_bboxes.append(refined_bbox)
                break

            last_refined_bbox = refined_bbox
            refer_bbox = refined_bbox.detach() if self.training else refined_bbox

        return torch.stack(dec_bboxes), torch.stack(dec_cls)


from .effKAN import *


class LSTM(nn.Module):
    """
    长短期记忆网络(LSTM)实现
    
    LSTM是一种特殊的RNN，通过门控机制解决了传统RNN的梯度消失问题，
    能够学习长期依赖关系，适用于时序数据建模。
    
    Args:
        input_dim (int): 输入特征维度
        hidden_dim (int): 隐藏层维度
        num_layers (int): LSTM层数
        output_dim (int): 输出维度
    """
    def __init__(self, input_dim, hidden_dim, num_layers, output_dim):
        super(LSTM, self).__init__()
        self.hidden_dim = hidden_dim  # 隐藏层维度
        self.num_layers = num_layers  # LSTM层的数量

        # LSTM网络层：batch_first=True表示输入格式为(batch, seq, feature)
        self.lstm = nn.LSTM(input_dim, hidden_dim, num_layers, batch_first=True)
        # 全连接层，用于将LSTM的输出转换为最终的输出维度
        self.fc = nn.Linear(hidden_dim, output_dim)

    def forward(self, x):
        """
        前向传播
        
        Args:
            x (torch.Tensor): 输入序列，形状为(batch_size, seq_len, input_dim)
            
        Returns:
            torch.Tensor: 输出张量，形状为(batch_size, output_dim)
        """
        # 初始化隐藏状态和细胞状态为零
        # h0: (num_layers, batch, hidden_dim) - 隐藏状态
        # c0: (num_layers, batch, hidden_dim) - 细胞状态
        h0 = torch.zeros(self.num_layers, x.size(0), self.hidden_dim).requires_grad_()
        c0 = torch.zeros(self.num_layers, x.size(0), self.hidden_dim).requires_grad_()
        
        # 前向传播LSTM，返回输出和最新的隐藏状态与细胞状态
        # out: (batch, seq_len, hidden_dim) - 每个时间步的输出
        out, (hn, cn) = self.lstm(x, (h0.detach(), c0.detach()))
        
        # 将LSTM的最后一个时间步的输出通过全连接层
        # 取out[:, -1, :]即最后一个时间步的输出
        out = self.fc(out[:, -1, :])
        return out


class LSTM_ekan(nn.Module):
    """
    结合KAN的LSTM网络
    
    使用KAN替换传统的全连接层，提供更强的非线性表达能力。
    KAN通过B样条函数学习复杂的激活模式。
    
    Args:
        input_dim (int): 输入特征维度
        hidden_dim (int): 隐藏层维度  
        num_layers (int): LSTM层数
        output_dim (int): 输出维度
    """
    def __init__(self, input_dim, hidden_dim, num_layers, output_dim):
        super(LSTM_ekan, self).__init__()
        self.hidden_dim = hidden_dim  # 隐藏层维度
        self.num_layers = num_layers  # LSTM层的数量

        # LSTM网络层
        self.lstm = nn.LSTM(input_dim, hidden_dim, num_layers, batch_first=True)
        # 使用KAN替换传统全连接层，提供更强的非线性建模能力
        self.e_kan = KAN([hidden_dim, output_dim])

    def forward(self, x):
        """
        前向传播
        
        Args:
            x (torch.Tensor): 输入序列，形状为(batch_size, seq_len, input_dim)
            
        Returns:
            torch.Tensor: 输出张量，形状为(batch_size, output_dim)
        """
        # 初始化隐藏状态和细胞状态
        h0 = torch.zeros(self.num_layers, x.size(0), self.hidden_dim).requires_grad_()
        c0 = torch.zeros(self.num_layers, x.size(0), self.hidden_dim).requires_grad_()
        
        # 前向传播LSTM，返回输出和最新的隐藏状态与细胞状态
        out, (hn, cn) = self.lstm(x, (h0.detach(), c0.detach()))
        
        # 将LSTM的最后一个时间步的输出通过KAN层
        out = self.e_kan(out[:, -1, :])
        return out


class GRU(nn.Module):
    """
    门控循环单元(GRU)实现
    
    GRU是LSTM的简化版本，使用更少的参数但保持相似的性能。
    它将遗忘门和输入门合并为更新门，简化了网络结构。
    
    Args:
        input_dim (int): 输入特征维度
        hidden_dim (int): 隐藏层维度
        num_layers (int): GRU层数
        output_dim (int): 输出维度
    """
    def __init__(self, input_dim, hidden_dim, num_layers, output_dim):
        super(GRU, self).__init__()
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers

        # GRU网络层：相比LSTM，GRU只需要一个隐藏状态
        self.gru = nn.GRU(input_dim, hidden_dim, num_layers, batch_first=True)
        # 全连接层，与LSTM相同
        self.fc = nn.Linear(hidden_dim, output_dim)

    def forward(self, x):
        """
        前向传播
        
        Args:
            x (torch.Tensor): 输入序列，形状为(batch_size, seq_len, input_dim)
            
        Returns:
            torch.Tensor: 输出张量，形状为(batch_size, output_dim)
        """
        # 初始化隐藏状态（GRU不需要细胞状态）
        h0 = torch.zeros(self.num_layers, x.size(0), self.hidden_dim).requires_grad_()
        
        # 前向传播GRU
        # out: (batch, seq_len, hidden_dim), hn: (num_layers, batch, hidden_dim)
        out, hn = self.gru(x, h0.detach())
        
        # 将GRU的最后一个时间步的输出通过全连接层
        out = self.fc(out[:, -1, :])
        return out


class GRU_ekan(nn.Module):
    """
    结合KAN的GRU网络
    
    使用KAN替换传统的全连接层，在GRU基础上提供更强的非线性表达能力。
    包含一个中间隐藏层以增加网络的表达能力。
    
    Args:
        input_dim (int): 输入特征维度
        hidden_dim (int): 隐藏层维度
        num_layers (int): GRU层数  
        output_dim (int): 输出维度
    """
    def __init__(self, input_dim, hidden_dim, num_layers, output_dim):
        super(GRU_ekan, self).__init__()
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers

        # GRU网络层
        self.gru = nn.GRU(input_dim, hidden_dim, num_layers, batch_first=True)
        # 使用多层KAN：hidden_dim -> 10 -> output_dim，增加网络深度
        self.e_kan = KAN([hidden_dim, 10, output_dim])

    def forward(self, x):
        """
        前向传播
        
        Args:
            x (torch.Tensor): 输入序列，形状为(batch_size, seq_len, input_dim)
            
        Returns:
            torch.Tensor: 输出张量，形状为(batch_size, output_dim)
        """
        # 初始化隐藏状态
        h0 = torch.zeros(self.num_layers, x.size(0), self.hidden_dim).requires_grad_()
        
        # 前向传播GRU
        out, hn = self.gru(x, h0.detach())
        
        # 将GRU的最后一个时间步的输出通过KAN层
        out = self.e_kan(out[:, -1, :])
        return out


class BiLSTM(nn.Module):
    """
    双向长短期记忆网络(BiLSTM)实现
    
    BiLSTM同时使用前向和后向LSTM处理序列，能够捕获更丰富的上下文信息。
    输出维度是单向LSTM的两倍，因为包含了前向和后向的信息。
    
    Args:
        input_dim (int): 输入特征维度
        hidden_dim (int): 单向隐藏层维度
        num_layers (int): BiLSTM层数
        output_dim (int): 输出维度
    """
    def __init__(self, input_dim, hidden_dim, num_layers, output_dim):
        super(BiLSTM, self).__init__()
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers

        # 双向LSTM网络层：bidirectional=True启用双向处理
        self.lstm = nn.LSTM(input_dim, hidden_dim, num_layers, batch_first=True, bidirectional=True)
        # 注意：因为是双向，所以全连接层的输入是 hidden_dim * 2
        # 前向和后向的隐藏状态会被拼接
        self.fc = nn.Linear(hidden_dim * 2, output_dim)

    def forward(self, x):
        """
        前向传播
        
        Args:
            x (torch.Tensor): 输入序列，形状为(batch_size, seq_len, input_dim)
            
        Returns:
            torch.Tensor: 输出张量，形状为(batch_size, output_dim)
        """
        # 初始化隐藏状态和细胞状态
        # 双向LSTM需要 num_layers * 2 的状态（前向+后向）
        h0 = torch.zeros(self.num_layers * 2, x.size(0), self.hidden_dim).requires_grad_()
        c0 = torch.zeros(self.num_layers * 2, x.size(0), self.hidden_dim).requires_grad_()
        
        # 前向传播双向LSTM
        # out的最后一个维度是hidden_dim * 2（前向+后向拼接）
        out, (hn, cn) = self.lstm(x, (h0.detach(), c0.detach()))
        
        # 取双向的最后一个时间步的输出
        out = self.fc(out[:, -1, :])
        return out


class BiLSTM_ekan(nn.Module):
    """
    结合KAN的双向LSTM网络
    
    在BiLSTM基础上使用KAN替换全连接层，结合了双向信息处理和
    KAN的强大非线性建模能力。
    
    Args:
        input_dim (int): 输入特征维度
        hidden_dim (int): 单向隐藏层维度
        num_layers (int): BiLSTM层数
        output_dim (int): 输出维度
    """
    def __init__(self, input_dim, hidden_dim, num_layers, output_dim):
        super(BiLSTM_ekan, self).__init__()
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers

        # 双向LSTM网络层
        self.lstm = nn.LSTM(input_dim, hidden_dim, num_layers, batch_first=True, bidirectional=True)
        # 注意：因为是双向，所以KAN的输入是 hidden_dim * 2
        # 使用多层KAN增加表达能力
        self.e_kan = KAN([hidden_dim * 2, 10, output_dim])

    def forward(self, x):
        """
        前向传播
        
        Args:
            x (torch.Tensor): 输入序列，形状为(batch_size, seq_len, input_dim)
            
        Returns:
            torch.Tensor: 输出张量，形状为(batch_size, output_dim)
        """
        # 初始化隐藏状态和细胞状态
        h0 = torch.zeros(self.num_layers * 2, x.size(0), self.hidden_dim).requires_grad_()
        c0 = torch.zeros(self.num_layers * 2, x.size(0), self.hidden_dim).requires_grad_()
        
        # 前向传播双向LSTM
        out, (hn, cn) = self.lstm(x, (h0.detach(), c0.detach()))
        
        # 取双向的最后一个时间步的输出，通过KAN处理
        out = self.e_kan(out[:, -1, :])
        return out


class TemporalConvNet(nn.Module):
    """
    时序卷积网络(TCN)实现
    
    TCN使用因果卷积和膨胀卷积来处理时序数据，相比RNN具有并行计算的优势。
    通过膨胀卷积可以在保持参数效率的同时扩大感受野。
    
    Args:
        num_inputs (int): 输入特征数
        num_outputs (int): 输出特征数
        num_channels (list): 每层的通道数列表，例如[25, 25, 25]
        kernel_size (int): 卷积核大小，默认为2
        dropout (float): dropout概率，默认为0.2
        use_kan (bool): 保留参数，当前未使用
    """
    def __init__(self, num_inputs, num_outputs, num_channels, kernel_size=2, dropout=0.2, use_kan=True):
        super(TemporalConvNet, self).__init__()
        layers = []
        num_levels = len(num_channels)
        
        # 构建多层时序卷积块
        for i in range(num_levels):
            # 膨胀系数按2的幂次增长，扩大感受野
            dilation_size = 2 ** i
            in_channels = num_inputs if i == 0 else num_channels[i - 1]
            out_channels = num_channels[i]
            
            # 添加时序卷积块
            layers += [TemporalBlock(in_channels, out_channels, kernel_size, stride=1, dilation=dilation_size,
                                     padding=(kernel_size - 1) * dilation_size, dropout=dropout)]

        self.network = nn.Sequential(*layers)
        # 最终全连接层，将最后一层的输出映射到目标维度
        self.fc = nn.Linear(num_channels[-1], num_outputs)

    def forward(self, x):
        """
        前向传播
        
        Args:
            x (torch.Tensor): 输入序列，形状为(batch_size, seq_len, num_features)
            
        Returns:
            torch.Tensor: 输出张量，形状为(batch_size, num_outputs)
        """
        # 将输入从(batch_size, seq_len, num_features)转换为(batch_size, num_features, seq_len)
        # 这是因为1D卷积期望通道维度在序列维度之前
        x = x.transpose(1, 2)
        
        # 通过时序卷积网络
        x = self.network(x)
        
        # 选择每个序列的最后一个输出（时序预测通常只需要最后的状态）
        x = x[:, :, -1]
        
        # 通过全连接层得到最终输出
        x = self.fc(x)
        return x


class TemporalConvNet_ekan(nn.Module):
    """
    结合KAN的时序卷积网络
    
    在TCN基础上使用KAN替换最后的全连接层，提供更强的非线性建模能力。
    适用于复杂的时序预测任务。
    
    Args:
        num_inputs (int): 输入特征数
        num_outputs (int): 输出特征数  
        num_channels (list): 每层的通道数列表
        kernel_size (int): 卷积核大小，默认为2
        dropout (float): dropout概率，默认为0.2
        use_kan (bool): 保留参数，当前未使用
    """
    def __init__(self, num_inputs, num_outputs, num_channels, kernel_size=2, dropout=0.2, use_kan=True):
        super(TemporalConvNet_ekan, self).__init__()
        layers = []
        num_levels = len(num_channels)
        
        # 构建多层时序卷积块（与TCN相同）
        for i in range(num_levels):
            dilation_size = 2 ** i
            in_channels = num_inputs if i == 0 else num_channels[i - 1]
            out_channels = num_channels[i]
            layers += [TemporalBlock(in_channels, out_channels, kernel_size, stride=1, dilation=dilation_size,
                                     padding=(kernel_size - 1) * dilation_size, dropout=dropout)]

        self.network = nn.Sequential(*layers)
        # 使用KAN替换传统全连接层，包含中间层以增加表达能力
        self.e_kan = KAN([num_channels[-1], 10, num_outputs])

    def forward(self, x):
        """
        前向传播
        
        Args:
            x (torch.Tensor): 输入序列，形状为(batch_size, seq_len, num_features)
            
        Returns:
            torch.Tensor: 输出张量，形状为(batch_size, num_outputs)
        """
        # 维度转换：(batch_size, seq_len, num_features) -> (batch_size, num_features, seq_len)
        x = x.transpose(1, 2)
        
        # 通过时序卷积网络
        x = self.network(x)
        
        # 选择每个序列的最后一个输出
        x = x[:, :, -1]
        
        # 通过KAN层得到最终输出
        x = self.e_kan(x)
        return x


class TemporalBlock(nn.Module):
    """
    时序卷积块
    
    TCN的基本构建单元，包含两个膨胀卷积层和残差连接。
    使用因果卷积保证不会看到未来信息。
    
    Args:
        n_inputs (int): 输入通道数
        n_outputs (int): 输出通道数
        kernel_size (int): 卷积核大小
        stride (int): 步长
        dilation (int): 膨胀系数
        padding (int): 填充大小
        dropout (float): dropout概率
    """
    def __init__(self, n_inputs, n_outputs, kernel_size, stride, dilation, padding, dropout=0.2):
        super(TemporalBlock, self).__init__()
        
        # 第一个卷积层
        self.conv1 = nn.Conv1d(n_inputs, n_outputs, kernel_size, stride=stride, padding=padding, dilation=dilation)
        self.chomp1 = Chomp1d(padding)  # 裁剪填充，保证因果性
        self.relu1 = nn.ReLU()
        self.dropout1 = nn.Dropout(dropout)

        # 第二个卷积层
        self.conv2 = nn.Conv1d(n_outputs, n_outputs, kernel_size, stride=stride, padding=padding, dilation=dilation)
        self.chomp2 = Chomp1d(padding)
        self.relu2 = nn.ReLU()
        self.dropout2 = nn.Dropout(dropout)

        # 组合所有层
        self.net = nn.Sequential(self.conv1, self.chomp1, self.relu1, self.dropout1, 
                                self.conv2, self.chomp2, self.relu2, self.dropout2)
        
        # 残差连接的维度匹配层（如果输入输出维度不同）
        self.downsample = nn.Conv1d(n_inputs, n_outputs, 1) if n_inputs != n_outputs else None
        self.relu = nn.ReLU()

    def forward(self, x):
        """
        前向传播
        
        Args:
            x (torch.Tensor): 输入张量，形状为(batch_size, n_inputs, seq_len)
            
        Returns:
            torch.Tensor: 输出张量，形状为(batch_size, n_outputs, seq_len)
        """
        # 主分支：通过卷积网络
        out = self.net(x)
        
        # 残差分支：如果需要维度匹配则通过downsample，否则直接使用输入
        res = x if self.downsample is None else self.downsample(x)
        
        # 残差连接 + 激活
        return self.relu(out + res)


class Chomp1d(nn.Module):
    """
    一维裁剪层
    
    用于裁剪卷积输出的末尾部分，确保因果卷积不会看到未来信息。
    这是实现因果性的关键组件。
    
    Args:
        padding (int): 需要裁剪的长度
    """
    def __init__(self, padding):
        super(Chomp1d, self).__init__()
        self.padding = padding

    def forward(self, x):
        """
        前向传播 - 裁剪输入张量的末尾
        
        Args:
            x (torch.Tensor): 输入张量，形状为(batch_size, channels, seq_len)
            
        Returns:
            torch.Tensor: 裁剪后的张量，形状为(batch_size, channels, seq_len - padding)
        """
        # Chomp1d是一个简单的自定义层，用于剪切掉因为填充(padding)导致的多余的输出，
        # 这是保证因果卷积不看到未来信息的关键
        return x[:, :, :-self.padding]


class TimeSeriesTransformer(nn.Module):
    """
    时序Transformer网络
    
    基于标准Transformer Encoder的时序数据处理网络。
    相比RNN，Transformer可以并行处理序列，并且能够捕获长距离依赖关系。
    
    Args:
        input_dim (int): 输入特征维度
        num_heads (int): 多头注意力的头数
        num_layers (int): Transformer层数
        num_outputs (int): 输出维度
        hidden_space (int): Transformer的隐藏维度
        dropout_rate (float): dropout概率，默认为0.1
    """
    def __init__(self, input_dim, num_heads, num_layers, num_outputs, hidden_space, dropout_rate=0.1):
        super(TimeSeriesTransformer, self).__init__()
        self.input_dim = input_dim
        self.num_heads = num_heads
        self.num_layers = num_layers
        self.num_outputs = num_outputs
        self.hidden_space = hidden_space

        # Transformer的Encoder部分
        transformer_layer = nn.TransformerEncoderLayer(
            d_model=hidden_space,  # 模型维度（隐藏维度）
            nhead=num_heads,       # 多头注意力机制的头数
            dropout=dropout_rate   # dropout概率
        )
        self.transformer_encoder = nn.TransformerEncoder(transformer_layer, num_layers=num_layers)

        # 输出层：将Transformer的输出转换为目标维度
        self.output_layer = nn.Linear(hidden_space, num_outputs)
        # 输入变换层：将输入维度转换为Transformer所需的隐藏维度
        self.transform_layer = nn.Linear(input_dim, hidden_space)

    def forward(self, x):
        """
        前向传播
        
        Args:
            x (torch.Tensor): 输入序列，形状为(batch_size, seq_len, input_dim)
            
        Returns:
            torch.Tensor: 输出张量，形状为(batch_size, num_outputs)
        """
        # 转换输入数据维度以符合Transformer的要求：(seq_len, batch_size, feature_dim)
        # PyTorch的Transformer期望序列维度在最前面
        x = x.permute(1, 0, 2)
        
        # 将输入特征维度转换为Transformer的隐藏维度
        x = self.transform_layer(x)
        
        # 通过Transformer编码器
        x = self.transformer_encoder(x)

        # 取最后一个时间步的输出（对于序列到向量的任务）
        x = x[-1, :, :]

        # 通过全连接层生成最终输出
        x = self.output_layer(x)
        return x


class TimeSeriesTransformer_ekan(nn.Module):
    """
    结合KAN的时序Transformer网络
    
    在TimeSeriesTransformer基础上使用KAN替换最后的全连接层，
    结合Transformer的长距离建模能力和KAN的强大非线性表达能力。
    
    Args:
        input_dim (int): 输入特征维度
        num_heads (int): 多头注意力的头数
        num_layers (int): Transformer层数
        num_outputs (int): 输出维度
        hidden_space (int): Transformer的隐藏维度
        dropout_rate (float): dropout概率，默认为0.1
    """
    def __init__(self, input_dim, num_heads, num_layers, num_outputs, hidden_space, dropout_rate=0.1):
        super(TimeSeriesTransformer_ekan, self).__init__()
        self.input_dim = input_dim
        self.num_heads = num_heads
        self.num_layers = num_layers
        self.num_outputs = num_outputs
        self.hidden_space = hidden_space

        # Transformer的Encoder部分（与标准版本相同）
        transformer_layer = nn.TransformerEncoderLayer(
            d_model=hidden_space,  # 输入特征维度
            nhead=num_heads,       # 多头注意力机制的头数
            dropout=dropout_rate
        )
        self.transformer_encoder = nn.TransformerEncoder(transformer_layer, num_layers=num_layers)

        # 使用KAN替换传统全连接层，包含中间层增加表达能力
        self.e_kan = KAN([hidden_space, 10, num_outputs])
        # 输入维度转换层
        self.transform_layer = nn.Linear(input_dim, hidden_space)

    def forward(self, x):
        """
        前向传播
        
        Args:
            x (torch.Tensor): 输入序列，形状为(batch_size, seq_len, input_dim)
            
        Returns:
            torch.Tensor: 输出张量，形状为(batch_size, num_outputs)
        """
        # 转换输入数据维度以符合Transformer的要求：(seq_len, batch_size, feature_dim)
        x = x.permute(1, 0, 2)
        
        # 输入维度转换
        x = self.transform_layer(x)
        
        # Transformer编码器
        x = self.transformer_encoder(x)

        # 取最后一个时间步的输出
        x = x[-1, :, :]

        # 通过KAN层生成最终输出
        x = self.e_kan(x)
        return x

class ConvolutionAttention1D(nn.Module):
    """
    1D Convolution Attention module from Transformer++ paper
    Designed for sequence data (B, N, C) format
    """
    def __init__(self, embed_dim, kernel_size=3, dilation=1):
        super(ConvolutionAttention1D, self).__init__()
        self.embed_dim = embed_dim
        self.kernel_size = kernel_size
        self.dilation = dilation
        
        # Adaptive Sequence Module - Dilated Depthwise Separable Convolution
        # 1D depthwise convolution
        self.depthwise_conv = nn.Conv1d(
            embed_dim, 
            embed_dim, 
            kernel_size=kernel_size,
            stride=1,
            padding=dilation * (kernel_size - 1) // 2,
            dilation=dilation,
            groups=embed_dim,  # Depthwise
            bias=False
        )
        
        # Learnable weights for local context
        self.local_weight = nn.Parameter(
            torch.randn(embed_dim, kernel_size)
        )
        
        # Adaptive Query Module
        self.query_proj = nn.Linear(embed_dim, embed_dim)
        self.key_proj = nn.Linear(embed_dim, embed_dim)
        
        # Output projection
        self.output_proj = nn.Linear(embed_dim, embed_dim)
        
    def forward(self, x):
        """
        Args:
            x: Input tensor of shape (B, N, C)
        Returns:
            Output tensor of shape (B, N, C)
        """
        B, N, C = x.shape
        
        # Transpose for Conv1d: (B, N, C) -> (B, C, N)
        x_conv = x.transpose(1, 2)
        
        # 1. Adaptive Sequence Module - Local Context
        # Apply softmax to weights
        local_weights_norm = F.softmax(self.local_weight, dim=1)
        
        # Depthwise convolution
        local_context = self.depthwise_conv(x_conv)  # (B, C, N)
        local_context = local_context.transpose(1, 2)  # (B, N, C)
        
        # 2. Adaptive Query Module - Global Context
        query = self.query_proj(x)  # (B, N, C)
        key = self.key_proj(x)  # (B, N, C)
        
        # Compute attention scores
        attn_scores = torch.matmul(query, key.transpose(-2, -1)) / (C ** 0.5)
        attn_weights = F.softmax(attn_scores, dim=-1)  # (B, N, N)
        
        # Apply attention to local context
        attended = torch.matmul(attn_weights, local_context)  # (B, N, C)
        
        # 3. Output projection
        output = self.output_proj(attended)
        
        return output

class LKTransformerLayer(nn.Module):

    def __init__(self, c, num_heads):
        """Initializes a self-attention mechanism using linear transformations and multi-head attention."""
        super().__init__()
        # self.q = nn.Linear(c, c, bias=False)
        # self.k = nn.Linear(c, c, bias=False)
        # self.v = nn.Linear(c, c, bias=False)
        # self.ma = nn.MultiheadAttention(embed_dim=c, num_heads=num_heads)
        # 注意：这里不考虑多头，ConvolutionAttention1D 会处理整个嵌入维度
        self.ma = ConvolutionAttention1D(
            embed_dim=c, 
            kernel_size=3,  # 可以调整
            dilation=2      # 可以调整膨胀率
        )
        self.kan_ffn = KAN([c, c, c])
        
        # 添加 DynamicTanh 归一化层替换传统的 LayerNorm
        self.dyt_norm1 = DynamicTanh(c, channels_last=True)  # 注意力后的归一化
        self.dyt_norm2 = DynamicTanh(c, channels_last=True)  # FFN后的归一化

    def forward(self, x):
        """Apply a transformer block to the input x and return the output."""
        # 自注意力 + 残差连接 + DynamicTanh归一化
        # attn_out = self.ma(self.q(x), self.k(x), self.v(x))[0]
        attn_out = self.ma(x)  # ConvolutionAttention1D 直接返回输出，不是tuple
        x = x + attn_out
        x = self.dyt_norm1(x)
        
        # FFN + 残差连接 + DynamicTanh归一化  
        ffn_out = self.kan_ffn(x)
        x = x + ffn_out
        x = self.dyt_norm2(x)
        
        return x

class LKTransformerBlock(nn.Module):

    def __init__(self, c1, c2, num_heads, num_layers):
        """Initialize a Transformer module with position embedding and specified number of heads and layers."""
        super().__init__()
        self.conv = None
        if c1 != c2:
            self.conv = Conv(c1, c2)
        self.kan_pos = KAN([c2, c2])
        self.tr = nn.Sequential(*(LKTransformerLayer(c2, num_heads) for _ in range(num_layers)))
        self.c2 = c2
        # print(f"c1:{c1}, c2:{c2}")

    def forward(self, x):
        """Forward propagates the input through the bottleneck module."""
        if self.conv is not None:
            x = self.conv(x)
        b, _, w, h = x.shape
        p = x.flatten(2).permute(2, 0, 1)
        return self.tr(p + self.kan_pos(p)).permute(1, 2, 0).reshape(b, self.c2, w, h)