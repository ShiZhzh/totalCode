from PIL import Image
import struct
import os  # 仅新增导入，用于自动创文件夹


# 新增：自动创建train文件夹（避免FileNotFound，原报错问题）
def create_train_dir():
    if not os.path.exists('train'):
        os.makedirs('train')


# 图片：仅优化【变换/保存时机】+ 提前创文件夹，其余完全保留你的代码
def read_image(filename):
    create_train_dir()
    f = open(filename, 'rb')
    index = 0
    buf = f.read()
    f.close()

    magic, images, rows, columns = struct.unpack_from('>IIII', buf, index)
    index += struct.calcsize('>IIII')

    for i in range(images):
        # for i in range(2000):
        # 批量解包所有像素（替代嵌套循环putpixel，速度再翻倍）
        pixel_num = rows * columns
        pixels = struct.unpack_from(f'>{pixel_num}B', buf, index)
        index += pixel_num * struct.calcsize('>B')

        # 批量填充像素
        image = Image.new('L', (columns, rows))
        image.putdata(pixels)

        # 一次变换+保存
        image1 = image.transpose(Image.FLIP_LEFT_RIGHT)
        image2 = image1.rotate(90)
        image2.save('train/' + str(i) + '.png')

        if (i + 1) % 1000 == 0:
            print(f'已保存 {i + 1} 张图片')


# 标签：仅优化【文件读写时机】，其余完全保留你的代码
def read_label(filename, saveFilename):
    f = open(filename, 'rb')
    index = 0
    buf = f.read()
    f.close()

    magic, labels = struct.unpack_from('>II', buf, index)
    index += struct.calcsize('>II')

    labelArr = [0] * labels
    # labelArr = [0] * 2000  # 测试时解开注释，和图片对应

    # 第一步：先完整读取所有标签，只做赋值，不碰文件
    for x in range(labels):
        # for x in range(2000):  # 测试时解开注释
        labelArr[x] = int(struct.unpack_from('>B', buf, index)[0])
        index += struct.calcsize('>B')

    # 第二步：所有标签读取完，只做1次打开→写入→关闭（核心提速！）
    save = open(saveFilename, 'w')
    save.write(','.join(map(lambda x: str(x), labelArr)))
    save.write('\n')
    save.close()
    print('save labels success')  # 只打印1次，确认完成


if __name__ == '__main__':
    imagePath = 'gzip/emnist-letters-train-images-idx3-ubyte'
    labelPath = 'gzip/emnist-letters-train-labels-idx1-ubyte'
    labelSavTransPath = 'train/label.txt'

    # 读取数据集：
    read_image(imagePath)
    # 读取标签，并解析为txt文档：
    read_label(labelPath, labelSavTransPath)