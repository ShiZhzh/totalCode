import tkinter as tk

from video_tool.app import VideoProcessorUI


def main() -> None:
    root = tk.Tk()
    VideoProcessorUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
