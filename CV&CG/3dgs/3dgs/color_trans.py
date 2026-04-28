import sys
import numpy as np
from plyfile import PlyData, PlyElement

def decode_dc_to_rgb(dc0, dc1, dc2):
    # 3D Gaussian Splatting color = sigmoid(dc)
    def sigmoid(x):
        return 1 / (1 + np.exp(-x))

    rgb = np.stack([
        sigmoid(dc0),
        sigmoid(dc1),
        sigmoid(dc2)
    ], axis=1)

    return (rgb * 255).clip(0, 255).astype(np.uint8)

def convert_vertex_ply(in_path, out_path):
    ply = PlyData.read(in_path)

    if "vertex" not in ply:
        print("错误：此 PLY 不包含 element vertex。")
        return

    v = ply["vertex"].data
    names = v.dtype.names

    # 必须字段
    for f in ["x", "y", "z", "f_dc_0", "f_dc_1", "f_dc_2"]:
        if f not in names:
            raise RuntimeError(f"缺少字段：{f}")

    xyz = np.vstack([v["x"], v["y"], v["z"]]).T.astype(np.float32)
    rgb = decode_dc_to_rgb(v["f_dc_0"], v["f_dc_1"], v["f_dc_2"])

    # 构建 MeshLab 标准点云格式
    new_dtype = [
        ("x", "f4"),
        ("y", "f4"),
        ("z", "f4"),
        ("red", "u1"),
        ("green", "u1"),
        ("blue", "u1"),
    ]

    arr = np.empty(len(v), dtype=new_dtype)
    arr["x"] = xyz[:, 0]
    arr["y"] = xyz[:, 1]
    arr["z"] = xyz[:, 2]
    arr["red"] = rgb[:, 0]
    arr["green"] = rgb[:, 1]
    arr["blue"] = rgb[:, 2]

    PlyData([PlyElement.describe(arr, "vertex")], text=True).write(out_path)

    print("转换完成！输出：", out_path)
    print("说明：颜色来自 f_dc_0/1/2 的 sigmoid 解码，符合 Gaussian Splatting 标准。")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("用法：python gs_vertex_ply_to_meshlab.py input.ply output.ply")
        sys.exit(1)

    convert_vertex_ply(sys.argv[1], sys.argv[2])


    '''
    python convert_ply.py  ./output/tree/point_cloud/iteration_50000/point_cloud.ply  ./output/tree/point_cloud/iteration_50000/converted.ply
    '''