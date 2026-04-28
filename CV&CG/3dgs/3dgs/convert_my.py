import os
import logging
from argparse import ArgumentParser
import shutil

parser = ArgumentParser("Colmap converter")
parser.add_argument("--no_gpu", action='store_true')
parser.add_argument("--source_path", "-s", required=True, type=str)
parser.add_argument("--colmap_executable", default="", type=str)
parser.add_argument("--resize", action="store_true")
args = parser.parse_args()

colmap_command = args.colmap_executable if len(args.colmap_executable) > 0 else "colmap"
IMAGE_DIR = os.path.join(args.source_path, "train")

# 1. 特征提取（极简参数，仅保留必要项）
feat_cmd = f'"{colmap_command}" feature_extractor --database_path "{args.source_path}/distorted/database.db" --image_path "{IMAGE_DIR}"'
print(f"Executing: {feat_cmd}")
if os.system(feat_cmd) != 0:
    logging.error("Feature extraction failed.")
    exit(1)

# 2. 特征匹配
match_cmd = f'"{colmap_command}" exhaustive_matcher --database_path "{args.source_path}/distorted/database.db"'
print(f"Executing: {match_cmd}")
if os.system(match_cmd) != 0:
    logging.error("Feature matching failed.")
    exit(1)

# 3. 重建
recon_cmd = f'"{colmap_command}" mapper --database_path "{args.source_path}/distorted/database.db" --image_path "{IMAGE_DIR}" --output_path "{args.source_path}/distorted/sparse"'
print(f"Executing: {recon_cmd}")
if os.system(recon_cmd) != 0:
    logging.error("Reconstruction failed.")
    exit(1)

# 4. 图像去畸变
undist_cmd = f'"{colmap_command}" image_undistorter --image_path "{IMAGE_DIR}" --input_path "{args.source_path}/distorted/sparse/0" --output_path "{args.source_path}" --output_type COLMAP'
print(f"Executing: {undist_cmd}")
if os.system(undist_cmd) != 0:
    logging.error("Undistortion failed.")
    exit(1)

# 移动sparse文件
sparse_dir = os.path.join(args.source_path, "sparse")
os.makedirs(os.path.join(sparse_dir, "0"), exist_ok=True)
for file in os.listdir(sparse_dir):
    if file != '0':
        shutil.move(os.path.join(sparse_dir, file), os.path.join(sparse_dir, "0", file))

print("Done.")