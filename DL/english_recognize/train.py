import cv2
import pickle
import matplotlib.pyplot as plt
import torch
import torch.nn as nn
import torchvision.transforms as T
from tensorboardX import SummaryWriter
from torchvision.datasets import ImageFolder

SumWriter = SummaryWriter(log_dir = "./EMNIST_log")
EPOCH = 5
BATCH_SIZE = 256
LR = 1e-4

# 预处理（和训练一致，无修改）
transform = T.Compose([
    T.Grayscale(num_output_channels=1),
    T.ToTensor(),
])

# 加载数据集
train_data = ImageFolder(root="./Train_png", transform=transform)
train_loader = torch.utils.data.DataLoader(dataset = train_data, batch_size=BATCH_SIZE, shuffle=True)
test_data = ImageFolder(root="./Test_png", transform=transform)
test_loader = torch.utils.data.DataLoader(dataset = test_data, batch_size=test_data.__len__())
label_num = len(train_data.class_to_idx)

# ===================== 新增1：打印实际的class_to_idx，确认标签映射 =====================
print("训练集标签映射：", train_data.class_to_idx)
# 保存class_to_idx到本地，推理时加载
with open("class_to_idx.pkl", "wb") as f:
    pickle.dump(train_data.class_to_idx, f)
print("标签映射已保存为class_to_idx.pkl")

# 数据可视化（不变）
to_img = T.ToPILImage()
a=to_img(test_data[0][0])
plt.imshow(a)
plt.axis('off')
plt.show()

# CNN模型（不变）
class CNN(nn.Module):
    def __init__(self):
        super(CNN, self).__init__()
        self.Conv1 = nn.Sequential(
            nn.Conv2d(1, 16, 5, 1, 2),
            nn.BatchNorm2d(16),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size = 2)
        )
        self.Conv2 = nn.Sequential(
            nn.Conv2d(16, 32, 5, 1, 2),
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size = 2)
        )
        self.Linear = nn.Sequential(
            nn.Linear(32*7*7,800),
            nn.Dropout(p = 0.5),
            nn.ReLU(inplace=True),
            nn.Linear(800,160),
            nn.Dropout(p = 0.5),
            nn.ReLU(inplace=True),
            nn.Linear(160,label_num),
         )
    def forward(self, input):
        input = self.Conv1(input)
        input = self.Conv2(input)
        input = input.view(input.size(0), -1)
        output = self.Linear(input)
        return output

# 模型初始化+训练（不变）
cnn = CNN()
# 若继续训练预训练模型，加载权重；若从头训练，注释掉下面一行
cnn.load_state_dict(torch.load('EMNIST_CNN.pkl'))
cnn.train()
print(cnn)
optimizer = torch.optim.Adam(cnn.parameters(), lr = LR)
loss_func = nn.CrossEntropyLoss()

for epoch in range(EPOCH):
    for step, (x, y) in enumerate(train_loader):
        output = cnn(x)
        loss = loss_func(output, y)
        loss.backward()
        optimizer.step()
        optimizer.zero_grad()
        if step % 100 == 0:
            for (test_x, test_y) in test_loader:
                test_output = cnn(test_x)
                pred_y = torch.max(test_output,1)[1].squeeze()
                accuracy = sum(pred_y == test_y) / test_data.__len__()
                print('Eopch:', epoch, ' | train loss: %.6f' % loss.item(), ' | test accracy:%.5f' % accuracy,  ' | step: %d' % step)

# 保存训练好的权重（不变）
torch.save(cnn.state_dict(), 'EMNIST_CNN.pkl')
print("模型权重已保存为EMNIST_CNN.pkl")
SumWriter.close()