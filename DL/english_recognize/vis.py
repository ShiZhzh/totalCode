import cv2
import pickle
import torch
import torch.nn as nn
import torchvision.transforms as T
import matplotlib.pyplot as plt
from PIL import Image
import os
from torchviz import make_dot
import numpy as np

# ===================== 核心配置 =====================
IMG_PATH = "3.png"
WEIGHT_PATH = "EMNIST_CNN.pkl"
IDX_PATH = "class_to_idx.pkl"
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
VIS_SAVE_DIR = "cnn_visualization"
os.makedirs(VIS_SAVE_DIR, exist_ok=True)


# ===================== 1. CNN模型（拆分层+返回所有中间层） =====================
class CNN(nn.Module):
    def __init__(self):
        super(CNN, self).__init__()
        self.Conv1 = nn.Sequential(
            nn.Conv2d(1, 16, 5, 1, 2),
            nn.BatchNorm2d(16),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2)
        )
        self.Conv2 = nn.Sequential(
            nn.Conv2d(16, 32, 5, 1, 2),
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2)
        )
        # 拆分全连接层（用于显示中间维度）
        self.Linear1 = nn.Sequential(
            nn.Linear(32 * 7 * 7, 800),
            nn.Dropout(p=0.5),
            nn.ReLU(inplace=True),
        )
        self.Linear2 = nn.Sequential(
            nn.Linear(800, 160),
            nn.Dropout(p=0.5),
            nn.ReLU(inplace=True),
        )
        self.Linear3 = nn.Linear(160, 26)  # 输出层

        self.feat_maps = {}
        self._register_hook()

    def _register_hook(self):
        def hook_fn(module, input, output):
            self.feat_maps[module.__class__.__name__ + "_" + str(id(module))[-4:]] = output.detach().cpu()

        self.Conv1.register_forward_hook(hook_fn)
        self.Conv2.register_forward_hook(hook_fn)

    def forward(self, input):
        # 显式返回所有中间层，用于追踪维度
        conv1_out = self.Conv1(input)  # (1,16,14,14)
        conv2_out = self.Conv2(conv1_out)  # (1,32,7,7)
        flatten_out = conv2_out.view(conv2_out.size(0), -1)  # (1,1568)
        fc1_out = self.Linear1(flatten_out)  # (1,800)
        fc2_out = self.Linear2(fc1_out)  # (1,160)
        final_out = self.Linear3(fc2_out)  # (1,26)
        return input, conv1_out, conv2_out, flatten_out, fc1_out, fc2_out, final_out


# ===================== 2. 加载标签映射 =====================
with open(IDX_PATH, "rb") as f:
    class_to_idx = pickle.load(f)
idx_to_class = {v: k for k, v in class_to_idx.items()}
print("标签反向映射（索引:文件夹名）：", idx_to_class)

# ===================== 3. 【核心修复】模型加载+权重键名映射（适配原有训练权重） =====================
cnn = CNN().to(DEVICE)
# 1. 加载原有训练权重（原始键名）
pretrained_weights = torch.load(WEIGHT_PATH, map_location=DEVICE)
# 2. 定义键名映射：原权重旧名 → 新拆分层的新名（一一对应，核心！）
key_mapping = {
    # 原Linear.0(32*7*7→800) → 新Linear1.0
    "Linear.0.weight": "Linear1.0.weight",
    "Linear.0.bias": "Linear1.0.bias",
    # 原Linear.3(800→160) → 新Linear2.0
    "Linear.3.weight": "Linear2.0.weight",
    "Linear.3.bias": "Linear2.0.bias",
    # 原Linear.6(160→26) → 新Linear3
    "Linear.6.weight": "Linear3.weight",
    "Linear.6.bias": "Linear3.bias"
}
# 3. 替换权重字典的键名（其余卷积层键名不变，无需映射）
new_weights = {}
for old_key, value in pretrained_weights.items():
    if old_key in key_mapping:
        new_key = key_mapping[old_key]
        new_weights[new_key] = value
    else:
        # 卷积层/BN层等键名不变，直接保留
        new_weights[old_key] = value
# 4. 加载映射后的新权重
cnn.load_state_dict(new_weights)
cnn.eval()
print("✅ 模型权重加载成功（键名映射适配）！")
print("模型加载成功，已进入推理模式！")

# ===================== 4. 预处理+图片处理 =====================
transform = T.Compose([
    T.Grayscale(num_output_channels=1),
    T.ToTensor(),
])


def invert_gray(img):
    return 1 - img if img.max() <= 1 else 255 - img


# 原始图片处理
img_ori = cv2.imread(IMG_PATH, cv2.IMREAD_GRAYSCALE)
img_ori_28 = cv2.resize(img_ori, (28, 28), interpolation=cv2.INTER_LINEAR)
cv2.imwrite(os.path.join(VIS_SAVE_DIR, "original_img_28x28.png"), img_ori_28)

# 模型输入预处理
img_pil = Image.fromarray(img_ori_28)
img_tensor = transform(img_pil).to(DEVICE)
img_tensor = torch.unsqueeze(img_tensor, dim=0)
img_tensor = invert_gray(img_tensor)
print("预处理后图片张量维度：", img_tensor.size())

# 保存预处理图
img_processed = img_tensor.squeeze().cpu().numpy()
plt.imsave(os.path.join(VIS_SAVE_DIR, "processed_img.png"), img_processed, cmap='gray')


# ===================== 可视化函数（保留所有中间层维度显示） =====================
def visualize_model_structure(model, input_tensor, save_path):
    model.eval()
    with torch.no_grad():
        inp, c1, c2, flat, fc1, fc2, out = model(input_tensor)
    # 绘制完整计算图，显示所有张量维度
    dot = make_dot(
        (inp, c1, c2, flat, fc1, fc2, out),
        params=dict(model.named_parameters()),
        show_attrs=True,  # 显示维度核心参数
        show_saved=True
    )
    dot.attr(rankdir="LR", size="40,25")  # 从左到右布局，放大画布防重叠
    dot.render(save_path, format="pdf")
    dot.render(save_path, format="png")
    print(f"✅ 完整模型结构（含所有中间层维度）已保存：{save_path}.pdf/{save_path}.png")


def visualize_feat_maps(feat_maps, save_dir, img_name):
    for layer_name, feat in feat_maps.items():
        feat = feat.squeeze(0)
        C, H, W = feat.shape
        show_num = min(C, 32)
        row = int(np.ceil(np.sqrt(show_num)))
        col = int(np.ceil(show_num / row))

        fig, axes = plt.subplots(row, col, figsize=(col * 2, row * 2))
        axes = axes.flatten()
        fig.suptitle(f"Feature Maps - {layer_name} (C={C}, H={H}, W={W})", fontsize=16)

        for i in range(show_num):
            ax = axes[i]
            img = feat[i].numpy()
            img = (img - img.min()) / (img.max() - img.min() + 1e-8)
            ax.imshow(img, cmap='viridis')
            ax.set_title(f"Channel {i + 1}", fontsize=8)
            ax.axis('off')
        for i in range(show_num, row * col):
            axes[i].axis('off')

        save_path = os.path.join(save_dir, f"{img_name}_{layer_name}_feat_maps.png")
        plt.tight_layout()
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        plt.close()
        print(f"✅ 卷积层特征图可视化已保存：{save_path}")


def grad_cam_visualize(model, input_tensor, pred_idx, img_ori, save_path):
    model.train()
    # 前向传播取卷积2输出和最终输出
    *_, conv2_out, _, _, _, final_out = model(input_tensor)
    conv2_out.retain_grad()  # 保留卷积层梯度
    # 反向传播
    model.zero_grad()
    class_loss = final_out[0, pred_idx]
    class_loss.backward()
    # 计算Grad-CAM
    conv_grads = conv2_out.grad
    conv_feat = conv2_out
    weights = torch.mean(conv_grads, dim=(2, 3), keepdim=True).squeeze()
    cam = torch.sum(weights.unsqueeze(1).unsqueeze(2) * conv_feat.squeeze(), dim=0)
    cam = nn.functional.relu(cam)
    cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)
    # 插值+脱离计算图（修复梯度报错）
    cam = nn.functional.interpolate(
        cam.unsqueeze(0).unsqueeze(0),
        size=(28, 28),
        mode='bilinear',
        align_corners=False
    ).squeeze().detach().cpu().numpy()
    # 绘制热力图
    fig, ax = plt.subplots(1, 3, figsize=(12, 4))
    ax[0].imshow(img_ori, cmap='gray')
    ax[0].set_title("Processed Image (28x28)", fontsize=12)
    ax[0].axis('off')
    im = ax[1].imshow(cam, cmap='jet')
    ax[1].set_title("Grad-CAM Heatmap", fontsize=12)
    ax[1].axis('off')
    fig.colorbar(im, ax=ax[1], shrink=0.8)
    ax[2].imshow(img_ori, cmap='gray', alpha=0.6)
    ax[2].imshow(cam, cmap='jet', alpha=0.4)
    ax[2].set_title(f"Pred: {idx_to_class[pred_idx]} (Grad-CAM Overlay)", fontsize=12)
    ax[2].axis('off')
    # 保存
    plt.tight_layout()
    plt.savefig(save_path, dpi=200, bbox_inches='tight')
    plt.close()
    model.eval()
    print(f"✅ Grad-CAM热力图可视化已保存：{save_path}")


# ===================== 推理逻辑（不变） =====================
with torch.no_grad():
    *_, final_out = cnn(img_tensor)  # 取最终输出做预测
    pred_idx = torch.max(final_out, 1)[1].item()
    pred_class = idx_to_class[pred_idx]
    pred_char = pred_class

# ===================== 预测结果可视化 =====================
plt.figure(figsize=(3, 3))
plt.title(f"Predict: {pred_char} (class: {pred_class})", fontsize=14)
plt.imshow(img_tensor.squeeze().cpu().numpy(), cmap='gray')
plt.axis('off')
plt.savefig(os.path.join(VIS_SAVE_DIR, "predict_result.png"), dpi=150, bbox_inches='tight')
plt.show()

print(f"预测结果：索引→{pred_idx} → 字母→{pred_char}")

# ===================== 调用所有可视化 =====================
if __name__ == "__main__":
    visualize_model_structure(
        model=cnn,
        input_tensor=img_tensor,
        save_path=os.path.join(VIS_SAVE_DIR, "cnn_model_structure_full_with_dims")
    )
    visualize_feat_maps(
        feat_maps=cnn.feat_maps,
        save_dir=VIS_SAVE_DIR,
        img_name="letter"
    )
    grad_cam_visualize(
        model=cnn,
        input_tensor=img_tensor,
        pred_idx=pred_idx,
        img_ori=img_processed,
        save_path=os.path.join(VIS_SAVE_DIR, "grad_cam_overlay.png")
    )

print(f"\n🎉 所有可视化结果已完整保存至：{os.path.abspath(VIS_SAVE_DIR)}")