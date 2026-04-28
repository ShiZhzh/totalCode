import torch
# 查看PyTorch版本
print(torch.__version__)
# 验证GPU是否可用（GPU版需输出True，CPU版输出False）
print(torch.cuda.is_available())