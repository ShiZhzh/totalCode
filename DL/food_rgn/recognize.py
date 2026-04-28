import sys
import cv2
from PyQt5.QtWidgets import QApplication, QMainWindow, QPushButton, QLabel, QFileDialog, QVBoxLayout, QWidget, QHBoxLayout
from PyQt5.QtGui import QPixmap, QImage
from PyQt5.QtCore import Qt, QTimer
from ultralytics import YOLO

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("YOLO Object Detection")
        self.setGeometry(100, 100, 800, 600)

        # 加载模型
        self.model = YOLO('yolo2.pt')
        self.image_path = None
        self.video_cap = None
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_video_frame)

        self.init_ui()

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        # 显示图片的标签
        self.lbl_display = QLabel("请选择一张图片")
        self.lbl_display.setAlignment(Qt.AlignCenter)
        self.lbl_display.setStyleSheet("border: 1px solid gray; background-color: #f0f0f0;")
        layout.addWidget(self.lbl_display)

        # 按钮区域
        btn_layout = QHBoxLayout()
        
        self.btn_load = QPushButton("选择图片")
        self.btn_load.clicked.connect(self.load_image)
        btn_layout.addWidget(self.btn_load)

        self.btn_video = QPushButton("打开视频")
        self.btn_video.clicked.connect(self.load_video)
        btn_layout.addWidget(self.btn_video)

        layout.addLayout(btn_layout)

    def load_image(self):
        self.stop_video() # 如果有视频在播放，先停止
        fname, _ = QFileDialog.getOpenFileName(self, '打开图片', '.', "Image files (*.jpg *.gif *.png *.jpeg)")
        if fname:
            self.image_path = fname
            self.detect_image() # 选择图片后直接开始检测

    def load_video(self):
        self.stop_video() # 如果有视频在播放，先停止
        fname, _ = QFileDialog.getOpenFileName(self, '打开视频', '.', "Video files (*.mp4 *.avi *.mkv)")
        if fname:
            self.video_cap = cv2.VideoCapture(fname)
            self.timer.start(30) # 30ms 刷新一次

    def stop_video(self):
        if self.timer.isActive():
            self.timer.stop()
        if self.video_cap:
            self.video_cap.release()
            self.video_cap = None

    def update_video_frame(self):
        if self.video_cap and self.video_cap.isOpened():
            ret, frame = self.video_cap.read()
            if ret:
                # 对视频帧进行检测
                results = self.model.predict(frame, verbose=False)
                res_plotted = results[0].plot()
                self.show_image(res_plotted)
            else:
                self.stop_video()

    def show_image(self, img_source):
        # 如果是路径字符串
        if isinstance(img_source, str):
            pixmap = QPixmap(img_source)
        # 如果是 numpy 数组 (OpenCV BGR)
        elif isinstance(img_source, (list, object)) and hasattr(img_source, 'shape'): # numpy array check safe
            height, width, channel = img_source.shape
            bytes_per_line = 3 * width
            # OpenCV 默认为 BGR，PyQt 需要 RGB
            q_img = QImage(cv2.cvtColor(img_source, cv2.COLOR_BGR2RGB).data,
                           width, height, bytes_per_line, QImage.Format_RGB888)
            pixmap = QPixmap.fromImage(q_img)
        else:
            return

        # 缩放图片适应窗口
        self.lbl_display.setPixmap(pixmap.scaled(self.lbl_display.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def detect_image(self):
        if not self.image_path:
            return
        
        # 进行预测
        results = self.model.predict(self.image_path)
        
        # 获取绘制了边框的结果图像 (numpy array BGR format)
        res_plotted = results[0].plot()
        
        # 显示结果
        self.show_image(res_plotted)

def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()
