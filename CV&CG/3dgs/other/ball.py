import matplotlib
import matplotlib.pyplot as plt
import torch
from tqdm import tqdm  # 新增：导入进度条库

# 设置中文字体（避免警告）
matplotlib.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei']  # 黑体或微软雅黑
matplotlib.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题

# -------------------------- 1. 配置全局参数（适配RTX3050） --------------------------
# 设备配置：自动检测CUDA（RTX3050），否则用CPU
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"使用设备：{device}")

# 图像参数
WIDTH = 4320  # 图像宽度
HEIGHT = 4320  # 图像高度
SAMPLES_PER_PIXEL = 1024  # 每个像素采样数（透明材质需要更多采样）
MAX_DEPTH = 1024  # 光线最大弹射深度（透明材质需要更深）
TILE_SIZE = 64  # 分块渲染大小（减小以应对更复杂计算）

# 相机参数
CAMERA_ORIGIN = torch.tensor([0.0, 2.0, 8.0], device=device)  # 相机位置（拉远以看到更多物体）
CAMERA_TARGET = torch.tensor([0.0, 0.5, 0.0], device=device)  # 相机朝向
CAMERA_UP = torch.tensor([0.0, 1.0, 0.0], device=device)  # 相机上方向
FOV = 50.0  # 视场角（垂直方向）
ASPECT_RATIO = WIDTH / HEIGHT  # 宽高比

# -------------------------- 2. 场景定义（手动构建，无Blender） --------------------------
class Sphere:
    """球体物体类（包含位置、半径、材质）"""
    def __init__(self, center, radius, albedo, material_type, ior=1.0, absorption=None):
        self.center = torch.tensor(center, device=device, dtype=torch.float32)
        self.radius = radius
        self.albedo = torch.tensor(albedo, device=device, dtype=torch.float32)  # 材质反射率（RGB）
        self.material_type = material_type  # "diffuse" / "specular" / "transparent" / "water"
        self.ior = ior  # 折射率（Index of Refraction）
        # 吸收系数（用于水和有色玻璃的体积吸收）
        if absorption is not None:
            self.absorption = torch.tensor(absorption, device=device, dtype=torch.float32)
        else:
            self.absorption = torch.zeros(3, device=device, dtype=torch.float32)

class Plane:
    """平面物体类（地面）"""
    def __init__(self, normal, distance, albedo, material_type):
        self.normal = torch.tensor(normal, device=device, dtype=torch.float32)
        self.distance = distance
        self.albedo = torch.tensor(albedo, device=device, dtype=torch.float32)
        self.material_type = material_type

# 构建场景：多个球体 + 1个地面平面
scene_objects = [
    # 1. 中心大玻璃球（作为视觉焦点，产生复杂折射）
    Sphere(center=[0.0, 1.0, 0.0], radius=1.0, albedo=[0.98, 0.98, 0.98], 
           material_type="specular"),

    # 2. 左后方镜面球（反射场景，增加深度感）
    Sphere(center=[-2.2, 0.8, -1.0], radius=0.8, albedo=[0.95, 0.95, 0.95], material_type="specular"),

    # 3. 右后方红色漫反射球（提供色彩对比和阴影承接）
    Sphere(center=[2.0, 0.8, -0.5], radius=0.8, albedo=[1.0, 0.1, 0.1], material_type="diffuse"),
    
    # 4. 左前方淡蓝玻璃球（前景遮挡，增加层次）
    Sphere(center=[-1.0, 0.5, 1.8], radius=0.5, albedo=[0.6, 0.95, 1.0], 
           material_type="transparent", ior=1.5, absorption=[0.05, 0.02, 0.01]),
    
    # 5. 右前方水球（不同折射率，产生扭曲）
    Sphere(center=[1.2, 0.6, 1.5], radius=0.6, albedo=[0.9, 0.95, 1.0], 
           material_type="specular"),
    
    # 6. 正前方微小绿球（细节点缀）
    Sphere(center=[0.2, 0.3, 2.2], radius=0.3, albedo=[0.6, 1.0, 0.7], 
           # material_type="transparent", ior=1.5, absorption=[0.02, 0.01, 0.05]
            material_type="specular"),
    Sphere(center=[0.8, 0.5, 3.0], radius=0.5, albedo=[1.0, 1.0, 1.0],
           material_type="transparent", ior=0.2, absorption=[0.0, 0.0, 0.0]),
    # 地面平面
    Plane(normal=[0.0, 1.0, 0.0], distance=-0.2, albedo=[0.2, 0.2, 0.2], material_type="diffuse")
]

# 光源定义（区域光源，模拟柔和光照）
LIGHT_POSITION = torch.tensor([-4.0, 6.0, 3.0], device=device, dtype=torch.float32)
LIGHT_RADIUS = 0.7
LIGHT_INTENSITY = torch.tensor([40.0, 40.0, 40.0], device=device, dtype=torch.float32)  # 光源强度

# 环境光（天空光）
SKY_COLOR = torch.tensor([0.3, 0.3, 0.3], device=device, dtype=torch.float32)

# -------------------------- 3. 相机与光线生成 --------------------------
def create_camera_rays(tile_y, tile_x, tile_h, tile_w):
    """生成相机光线（针对指定瓦片区域）"""
    # 相机坐标系构建
    fov_rad = torch.deg2rad(torch.tensor(FOV, device=device, dtype=torch.float32))
    half_height = torch.tan(fov_rad / 2.0)
    half_width = ASPECT_RATIO * half_height

    # 相机轴系（修正：替换normalized()为手动归一化，并添加dim参数）
    camera_diff = CAMERA_ORIGIN - CAMERA_TARGET
    w = camera_diff / camera_diff.norm()  # 归一化得到w轴
    cross_uw = torch.cross(CAMERA_UP, w, dim=0)
    u = cross_uw / cross_uw.norm()  # 归一化得到u轴
    cross_wu = torch.cross(w, u, dim=0)
    v = cross_wu / cross_wu.norm()  # 归一化得到v轴

    # 视平面左下角
    lower_left_corner = CAMERA_ORIGIN - half_width * u - half_height * v - w
    # 视平面水平/垂直步长
    horizontal = 2 * half_width * u
    vertical = 2 * half_height * v

    # 生成像素坐标（仅针对当前瓦片）- 修复：移除flip避免图像颠倒
    i = torch.arange(tile_x, tile_x + tile_w, device=device).repeat(tile_h, 1)
    j = torch.arange(tile_y, tile_y + tile_h, device=device).repeat(tile_w, 1).transpose(0, 1)
    i = i.unsqueeze(-1).repeat(1, 1, SAMPLES_PER_PIXEL)
    j = j.unsqueeze(-1).repeat(1, 1, SAMPLES_PER_PIXEL)

    # 随机偏移（抗锯齿）
    rand_u = torch.rand_like(i, dtype=torch.float32)
    rand_v = torch.rand_like(j, dtype=torch.float32)

    # 光线方向 - 修复维度匹配问题（注意：使用HEIGHT-j实现Y轴翻转）
    s = ((i + rand_u) / WIDTH).unsqueeze(-1)  # [tile_h, tile_w, SAMPLES, 1]
    t = ((HEIGHT - j - rand_v) / HEIGHT).unsqueeze(-1)  # [tile_h, tile_w, SAMPLES, 1] - Y轴翻转
    
    # 广播计算光线方向
    ray_directions = (lower_left_corner.view(1, 1, 1, 3) + 
                     s * horizontal.view(1, 1, 1, 3) + 
                     t * vertical.view(1, 1, 1, 3) - 
                     CAMERA_ORIGIN.view(1, 1, 1, 3))
    # 修正：对光线方向归一化（指定维度，保持形状）
    ray_directions = ray_directions / ray_directions.norm(dim=-1, keepdim=True)

    # 光线原点（所有光线共享同一原点）
    ray_origins = CAMERA_ORIGIN.view(1, 1, 1, 3).repeat(tile_h, tile_w, SAMPLES_PER_PIXEL, 1)

    return ray_origins, ray_directions

# -------------------------- 4. 光线与物体相交检测 --------------------------
def ray_sphere_intersection(ray_origin, ray_dir, sphere):
    """光线与球体相交检测"""
    oc = ray_origin - sphere.center
    a = torch.sum(ray_dir * ray_dir, dim=-1)
    b = 2.0 * torch.sum(oc * ray_dir, dim=-1)
    c = torch.sum(oc * oc, dim=-1) - sphere.radius ** 2
    discriminant = b ** 2 - 4 * a * c

    t = torch.where(discriminant > 0,
                    (-b - torch.sqrt(discriminant)) / (2.0 * a),
                    torch.inf)
    t = torch.where(t > 1e-4, t, torch.inf)
    return t

def ray_plane_intersection(ray_origin, ray_dir, plane):
    """光线与平面相交检测"""
    denom = torch.sum(ray_dir * plane.normal, dim=-1)
    t = torch.where(torch.abs(denom) > 1e-4,
                    (plane.distance - torch.sum(ray_origin * plane.normal, dim=-1)) / denom,
                    torch.inf)
    t = torch.where(t > 1e-4, t, torch.inf)
    return t

def closest_intersection(ray_origin, ray_dir):
    """找到光线与场景中最近的物体交点"""
    min_t = torch.full(ray_origin.shape[:-1], torch.inf, device=device, dtype=torch.float32)
    hit_object = None
    hit_normal = None
    hit_albedo = None
    hit_material = None
    hit_ior = None
    hit_absorption = None

    # 遍历所有物体
    for obj in scene_objects:
        if isinstance(obj, Sphere):
            t = ray_sphere_intersection(ray_origin, ray_dir, obj)
        elif isinstance(obj, Plane):
            t = ray_plane_intersection(ray_origin, ray_dir, obj)
        else:
            continue

        # 更新最近交点
        mask = t < min_t
        min_t = torch.where(mask, t, min_t)

        # 计算交点法线
        if isinstance(obj, Sphere):
            hit_point = ray_origin + t.unsqueeze(-1) * ray_dir
            normal = (hit_point - obj.center)
            normal = normal / normal.norm(dim=-1, keepdim=True)  # 归一化法线
        else:  # Plane
            normal = obj.normal.unsqueeze(0).repeat(*t.shape, 1)

        # 材质类型编码：0=diffuse, 1=specular, 2=transparent, 3=water
        material_map = {"diffuse": 0, "specular": 1, "transparent": 2, "water": 3}
        material_idx = material_map.get(obj.material_type, 0)

        # 初始化/更新交点信息
        if hit_normal is None:
            hit_normal = normal
            hit_albedo = obj.albedo.repeat(*t.shape, 1)
            hit_material = torch.full(t.shape, material_idx, device=device, dtype=torch.long)
            hit_ior = torch.full(t.shape, getattr(obj, 'ior', 1.0), device=device, dtype=torch.float32)
            hit_absorption = getattr(obj, 'absorption', torch.zeros(3, device=device)).repeat(*t.shape, 1)
        else:
            hit_normal = torch.where(mask.unsqueeze(-1), normal, hit_normal)
            hit_albedo = torch.where(mask.unsqueeze(-1), obj.albedo, hit_albedo)
            hit_material = torch.where(mask, material_idx, hit_material)
            hit_ior = torch.where(mask, getattr(obj, 'ior', 1.0), hit_ior)
            hit_absorption = torch.where(mask.unsqueeze(-1), 
                                        getattr(obj, 'absorption', torch.zeros(3, device=device)), 
                                        hit_absorption)
        hit_object = obj

    return min_t, hit_normal, hit_albedo, hit_material, hit_ior, hit_absorption

# -------------------------- 5. 折射计算辅助函数 --------------------------
def refract(incident, normal, eta):
    """计算折射光线方向（斯涅尔定律）
    incident: 入射方向
    normal: 法线
    eta: 折射率比 (n1/n2)
    """
    cos_i = -torch.sum(incident * normal, dim=-1, keepdim=True)
    sin_t2 = eta * eta * (1.0 - cos_i * cos_i)
    
    # 全反射判断
    total_reflection = sin_t2 > 1.0
    
    cos_t = torch.sqrt(torch.clamp(1.0 - sin_t2, 0.0, 1.0))
    refracted = eta * incident + (eta * cos_i - cos_t) * normal
    refracted = refracted / (refracted.norm(dim=-1, keepdim=True) + 1e-8)
    
    return refracted, total_reflection

def schlick_fresnel(cos_theta, ior):
    """Schlick近似菲涅尔反射系数"""
    r0 = ((1.0 - ior) / (1.0 + ior)) ** 2
    return r0 + (1.0 - r0) * (1.0 - cos_theta) ** 5

# -------------------------- 6. 路径追踪核心算法 --------------------------
def path_trace(ray_origins, ray_dirs):
    """路径追踪主函数（支持折射和透明材质）"""
    # 初始化辐射度（光线携带的颜色）
    radiance = torch.zeros_like(ray_origins, device=device, dtype=torch.float32)
    # 初始化光线权重（衰减系数）
    weight = torch.ones_like(ray_origins, device=device, dtype=torch.float32)
    # 初始化光线是否还在传播
    alive = torch.ones(ray_origins.shape[:-1], device=device, dtype=torch.bool)
    
    # 记录当前介质折射率（默认空气=1.0）
    current_ior = torch.ones(ray_origins.shape[:-1], device=device, dtype=torch.float32)

    # 迭代追踪光线弹射
    for depth in range(MAX_DEPTH):
        if not alive.any():
            break  # 无活跃光线，提前终止

        # 找到最近交点
        t, normal, albedo, material, obj_ior, absorption = closest_intersection(
            ray_origins[alive], ray_dirs[alive]
        )

        # 过滤未命中场景的光线
        hit_mask = t < torch.inf
        if not hit_mask.any():
            # 未命中场景，添加天空光
            alive_flat = alive.view(-1)
            sky_indices = alive_flat.nonzero(as_tuple=True)[0]
            radiance.view(-1, 3)[sky_indices] += weight.view(-1, 3)[sky_indices] * SKY_COLOR
            break

        # 提取命中光线的信息
        hit_indices = alive.nonzero(as_tuple=True)
        hit_normals = normal[hit_mask]
        hit_albedos = albedo[hit_mask]
        hit_materials = material[hit_mask]
        hit_ior_vals = obj_ior[hit_mask]
        hit_absorption_vals = absorption[hit_mask]
        hit_t = t[hit_mask].unsqueeze(-1)

        # 计算交点位置
        hit_ray_origins = ray_origins[alive][hit_mask]
        hit_ray_dirs = ray_dirs[alive][hit_mask]
        hit_points = hit_ray_origins + hit_t * hit_ray_dirs
        
        # 提取当前介质折射率
        current_ior_vals = current_ior[alive][hit_mask]

        # -------------------------- 直接光照 --------------------------
        # 只对漫反射和镜面反射计算直接光照（透明材质跳过）
        opaque_mask = (hit_materials == 0) | (hit_materials == 1)
        if opaque_mask.any():
            opaque_points = hit_points[opaque_mask]
            opaque_normals = hit_normals[opaque_mask]
            opaque_albedos = hit_albedos[opaque_mask]
            
            rand_theta = 2 * torch.pi * torch.rand(opaque_points.shape[0], 1, device=device)
            rand_r = LIGHT_RADIUS * torch.sqrt(torch.rand(opaque_points.shape[0], 1, device=device))
            rand_x = rand_r * torch.cos(rand_theta)
            rand_z = rand_r * torch.sin(rand_theta)
            light_sample_offset = torch.cat([rand_x, torch.zeros_like(rand_x), rand_z], dim=-1)
            light_sample_pos = LIGHT_POSITION + light_sample_offset
            light_sample_dir = light_sample_pos - opaque_points
            light_sample_dist = torch.norm(light_sample_dir, dim=-1, keepdim=True)
            light_sample_dir = light_sample_dir / light_sample_dist

            shadow_ray_origins = opaque_points + 1e-4 * opaque_normals
            shadow_ray_dirs = light_sample_dir
            shadow_t, _, _, _, _, _ = closest_intersection(shadow_ray_origins, shadow_ray_dirs)
            shadow_mask = shadow_t.unsqueeze(-1) > light_sample_dist - 1e-4

            n_dot_l = torch.clamp(torch.sum(opaque_normals * light_sample_dir, dim=-1, keepdim=True), 0.0, 1.0)
            light_contrib = torch.where(
                shadow_mask,
                (LIGHT_INTENSITY * n_dot_l) / (light_sample_dist ** 2),
                torch.zeros_like(opaque_albedos)
            )

            alive_flat = alive.view(-1)
            hit_flat_indices = alive_flat.nonzero(as_tuple=True)[0][hit_mask][opaque_mask]
            radiance.view(-1, 3)[hit_flat_indices] += weight.view(-1, 3)[hit_flat_indices] * opaque_albedos * light_contrib

        # -------------------------- 光线弹射 --------------------------
        alive_flat = alive.view(-1)
        hit_flat_indices = alive_flat.nonzero(as_tuple=True)[0][hit_mask]
        
        # 漫反射材质 (material_idx == 0)
        diffuse_mask = hit_materials == 0
        if diffuse_mask.any():
            rand1 = torch.rand(hit_normals.shape[0], 1, device=device)
            rand2 = torch.rand(hit_normals.shape[0], 1, device=device)
            phi = 2 * torch.pi * rand1
            r = torch.sqrt(rand2)
            x = r * torch.cos(phi)
            z = r * torch.sin(phi)
            y = torch.sqrt(1 - rand2)

            up = torch.where(torch.abs(hit_normals[..., 1:2]) > 0.9,
                             torch.tensor([0.0, 0.0, 1.0], device=device, dtype=torch.float32),
                             torch.tensor([0.0, 1.0, 0.0], device=device, dtype=torch.float32))
            u = torch.cross(up.expand_as(hit_normals), hit_normals, dim=-1)
            u = u / u.norm(dim=-1, keepdim=True)  # 归一化
            v = torch.cross(hit_normals, u, dim=-1)
            v = v / v.norm(dim=-1, keepdim=True)  # 归一化

            new_dir = x * u + y * hit_normals + z * v
            new_dir = new_dir / new_dir.norm(dim=-1, keepdim=True)  # 归一化

            diffuse_indices = hit_flat_indices[diffuse_mask]
            ray_origins.view(-1, 3)[diffuse_indices] = hit_points[diffuse_mask] + 1e-4 * hit_normals[diffuse_mask]
            ray_dirs.view(-1, 3)[diffuse_indices] = new_dir[diffuse_mask]
            weight.view(-1, 3)[diffuse_indices] *= hit_albedos[diffuse_mask]

        # 镜面反射材质 (material_idx == 1)
        specular_mask = hit_materials == 1
        if specular_mask.any():
            new_dir = hit_ray_dirs - 2 * torch.sum(hit_ray_dirs * hit_normals, dim=-1, keepdim=True) * hit_normals
            new_dir = new_dir / new_dir.norm(dim=-1, keepdim=True)  # 归一化

            specular_indices = hit_flat_indices[specular_mask]
            ray_origins.view(-1, 3)[specular_indices] = hit_points[specular_mask] + 1e-4 * hit_normals[specular_mask]
            ray_dirs.view(-1, 3)[specular_indices] = new_dir[specular_mask]
            weight.view(-1, 3)[specular_indices] *= hit_albedos[specular_mask]

        # 透明材质 (material_idx == 2 or 3)
        transparent_mask = (hit_materials == 2) | (hit_materials == 3)
        if transparent_mask.any():
            trans_ray_dirs = hit_ray_dirs[transparent_mask]
            trans_normals = hit_normals[transparent_mask]
            trans_hit_ior = hit_ior_vals[transparent_mask]
            trans_current_ior = current_ior_vals[transparent_mask]
            trans_albedos = hit_albedos[transparent_mask]
            trans_absorption = hit_absorption_vals[transparent_mask]
            trans_t = hit_t[transparent_mask]
            
            # 判断是否从内部射出
            cos_theta = torch.sum(trans_ray_dirs * trans_normals, dim=-1, keepdim=True)
            from_inside = cos_theta > 0  # shape: [N, 1]
            
            # 调整法线方向
            adjusted_normals = torch.where(from_inside, -trans_normals, trans_normals)
            
            # 计算折射率比 - 保持 [N, 1] 形状
            eta_ratio = torch.where(from_inside.squeeze(-1), 
                                   trans_hit_ior / trans_current_ior, 
                                   trans_current_ior / trans_hit_ior)
            eta = eta_ratio.unsqueeze(-1)  # shape: [N, 1]
            
            # 计算折射方向
            refracted_dir, total_reflection = refract(trans_ray_dirs, adjusted_normals, eta)
            
            # 计算菲涅尔反射系数
            cos_theta_abs = torch.abs(torch.sum(trans_ray_dirs * adjusted_normals, dim=-1, keepdim=True))
            fresnel = schlick_fresnel(cos_theta_abs, eta_ratio.unsqueeze(-1))  # 保持维度一致
            
            # 随机决定反射或折射
            rand_choice = torch.rand(trans_ray_dirs.shape[0], 1, device=device)
            use_reflection = ((rand_choice < fresnel) | total_reflection)  # shape: [N, 1]
            
            # 反射方向
            reflected_dir = trans_ray_dirs - 2 * torch.sum(trans_ray_dirs * adjusted_normals, dim=-1, keepdim=True) * adjusted_normals
            reflected_dir = reflected_dir / reflected_dir.norm(dim=-1, keepdim=True)
            
            # 选择最终方向 - PyTorch会自动广播 [N, 1] -> [N, 3]
            final_dir = torch.where(use_reflection, reflected_dir, refracted_dir)
            
            # 体积吸收（比尔-朗伯定律）
            distance_traveled = torch.where(from_inside, trans_t, torch.zeros_like(trans_t))
            absorption_factor = torch.exp(-trans_absorption * distance_traveled)
            
            trans_indices = hit_flat_indices[transparent_mask]
            ray_origins.view(-1, 3)[trans_indices] = hit_points[transparent_mask] + 1e-4 * final_dir
            ray_dirs.view(-1, 3)[trans_indices] = final_dir
            weight.view(-1, 3)[trans_indices] *= trans_albedos * absorption_factor
            
            # 更新当前介质折射率
            new_ior = torch.where(from_inside.squeeze(-1), 1.0, trans_hit_ior)
            current_ior.view(-1)[trans_indices] = new_ior

        # 俄罗斯轮盘赌（提前终止低权重光线）- 修复版本
        # 获取当前所有活跃光线的权重最大值
        alive_indices = alive.view(-1).nonzero(as_tuple=True)[0]
        max_weight = torch.max(weight.view(-1, 3)[alive_indices], dim=-1)[0]
        survival_prob = torch.clamp(max_weight, 0.1, 1.0)
        rand_rr = torch.rand_like(survival_prob)
        
        # 创建存活掩码（只针对当前活跃的光线）
        survive_mask = rand_rr < survival_prob
        
        # 更新活跃状态
        new_alive = alive.view(-1).clone()
        new_alive[alive_indices] = survive_mask
        alive = new_alive.view(alive.shape)
        
        # 权重补偿（只对存活的光线）
        survive_indices = alive_indices[survive_mask]
        weight.view(-1, 3)[survive_indices] /= survival_prob[survive_mask].unsqueeze(-1).clamp(min=0.1)

    return radiance

# -------------------------- 7. 图像渲染与后处理 --------------------------
def render_image():
    """渲染主函数（分块渲染避免显存溢出）"""
    # 初始化完整图像缓冲区
    final_image = torch.zeros(HEIGHT, WIDTH, 3, device=device, dtype=torch.float32)

    # 计算瓦片数量
    num_tiles_y = (HEIGHT + TILE_SIZE - 1) // TILE_SIZE
    num_tiles_x = (WIDTH + TILE_SIZE - 1) // TILE_SIZE
    total_tiles = num_tiles_y * num_tiles_x

    print(f"开始分块渲染（{num_tiles_y}x{num_tiles_x}={total_tiles}块）...")

    # 使用tqdm显示进度条
    with tqdm(total=total_tiles, desc="渲染中", unit="tile") as pbar:
        # 逐块渲染
        for tile_idx_y in range(num_tiles_y):
            for tile_idx_x in range(num_tiles_x):
                # 计算当前瓦片范围
                tile_y = tile_idx_y * TILE_SIZE
                tile_x = tile_idx_x * TILE_SIZE
                tile_h = min(TILE_SIZE, HEIGHT - tile_y)
                tile_w = min(TILE_SIZE, WIDTH - tile_x)

                # 生成当前瓦片的光线
                ray_origins, ray_dirs = create_camera_rays(tile_y, tile_x, tile_h, tile_w)

                # 路径追踪
                radiance = path_trace(ray_origins, ray_dirs)

                # 像素平均（多个采样数合并）
                radiance = radiance.mean(dim=-2)  # 对SAMPLES_PER_PIXEL维度求平均

                # 存入完整图像
                final_image[tile_y:tile_y+tile_h, tile_x:tile_x+tile_w] = radiance

                # 清理缓存
                torch.cuda.empty_cache()
                
                # 更新进度条
                pbar.update(1)

    print("\n图像后处理...")
    # 伽马校正（解决曝光问题，真实感更强）
    gamma = 1.0 / 2.2
    final_image = torch.clamp(final_image, 0.0, 1.0)  # 限制范围
    final_image = final_image ** gamma

    # 转换为numpy格式（用于显示/保存）
    image = final_image.cpu().numpy()

    # 显示图像
    plt.figure(figsize=(WIDTH/100, HEIGHT/100), dpi=100)
    plt.imshow(image)
    plt.axis("off")
    #plt.title("路径追踪 - 透明球体与水效果", fontsize=16)
    plt.tight_layout(pad=0)

    # 保存图像
    save_path = "path_tracing_transparent_render.png"
    plt.savefig(save_path, dpi=400, bbox_inches="tight")
    print(f"图像已保存至：{save_path}")

    plt.show()

# -------------------------- 8. 运行渲染 --------------------------
if __name__ == "__main__":
    render_image()