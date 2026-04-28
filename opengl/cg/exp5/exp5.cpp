#include <bits/stdc++.h>
#include <glad/glad.h>
#include <GLFW/glfw3.h>
#include <glm/glm.hpp>
#include <glm/gtc/matrix_transform.hpp>
#include <glm/gtc/type_ptr.hpp>
#include <glm/gtc/matrix_inverse.hpp>
#include <utility>

using namespace std;
// ------------------- OBJ 解析 -------------------
struct Vec3 { double x,y,z; };
struct Vec2 { double u,v; };

struct Triangle { int v[3]; };

struct Mesh {
    vector<Vec3> vert;
    vector<Vec3> normals;
    vector<Vec2> uvs;
    vector<Triangle> faces;
};

bool load_obj(const string &path, Mesh &m) {
    m.vert.clear(); m.normals.clear(); m.uvs.clear(); m.faces.clear();
    ifstream in(path);
    if(!in.is_open()) return false;
    string line;
    while(getline(in,line)){
        if(line.empty()) continue;
        stringstream ss(line);
        string tok; ss>>tok;
        if(tok=="v"){
            Vec3 v{}; ss>>v.x>>v.y>>v.z; m.vert.push_back(v);
        } else if(tok=="vn"){
            Vec3 n{}; ss>>n.x>>n.y>>n.z; m.normals.push_back(n);
        } else if(tok=="vt"){
            Vec2 t{}; ss>>t.u>>t.v; m.uvs.push_back(t);
        } else if(tok=="f"){
            vector<string> ids;
            string s;
            while(ss>>s) ids.push_back(s);
            if(ids.size()<3) continue;
            for(size_t i=1;i+1<ids.size();++i){
                auto parse_idx=[&](const string &fidX){
                    //  v//vn
                    int vi=0; const string& t=fidX;
                    if(const size_t p=t.find('/'); p==string::npos) vi=stoi(t);
                    else { vi=stoi(t.substr(0,p)); }
                    if(vi<0) vi = static_cast<int>(m.vert.size())+1+vi; // negative index
                    return vi-1; // to 0-based
                };
                Triangle tri{};
                tri.v[0]=parse_idx(ids[0]);
                tri.v[1]=parse_idx(ids[i]);
                tri.v[2]=parse_idx(ids[i+1]);
                m.faces.push_back(tri);
            }
        }
    }
    return !m.vert.empty() && !m.faces.empty();
}

// ------------------- QEM 简化 -------------------
// 该实现为常见的 Garland-Heckbert QEM 的简化版：
//  - 为每个面计算平面二次矩阵 Q = [a b c d]^T [a b c d]
//  - 每个顶点的 Q 为相邻面的 Q 之和
//  - 对每条边计算合并代价（求解最优位置），使用优先队列
//  - 合并边直到目标顶点数
struct Matrix {
    // 4x4 对称矩阵，按上三角存储简化
    double m[10]{};
    Matrix(){ memset(m,0,sizeof(m)); }
    explicit Matrix(const double a){ for(double & i : m) i=a; }
    Matrix& operator+=(const Matrix &o){ for(int i=0;i<10;++i) m[i]+=o.m[i]; return *this; }
};
Matrix make_quadric_from_plane(const double a, const double b, const double c, const double d){
    Matrix Q;
    Q.m[0]=a*a; Q.m[1]=a*b; Q.m[2]=a*c; Q.m[3]=a*d;
    Q.m[4]=b*b; Q.m[5]=b*c; Q.m[6]=b*d;
    Q.m[7]=c*c; Q.m[8]=c*d;
    Q.m[9]=d*d;
    return Q;
}
// 用于存储3D模型简化过程中所需的网格数据、误差矩阵、边信息等关键数据
class QEMState {
public:
    Mesh mesh;
    vector<Matrix> vQ;          // 每个顶点对应的4x4二次误差矩阵（QEM算法核心，记录顶点删除的误差代价）
    // 边结构体：描述网格中连接两个顶点的边及简化相关属性
    struct Edge {
        int a;                  // 边的第一个顶点索引（对应mesh中的顶点）
        int b;                  // 边的第二个顶点索引
        double cost;            // 合并该边的误差代价（由vQ计算得出）
        Vec3 pos;               // 合并a、b顶点后的最优位置
        bool valid;             // 边的有效性标记（顶点已合并则边失效）
        int id;                 // 边的唯一标识ID
    };
    vector<Edge> edges;         // 存储网格中所有边的列表
    unordered_map<long long, int> edge_map;  // 快速查找边
    vector<int> vert_map;       // 顶点到其"代表顶点"的映射（合并后，原顶点指向新的合并顶点）
    vector<vector<int>> v2e;    // 顶点关联的边索引列表（v2e[i]存储所有与第i个顶点相连的边的索引）
    explicit QEMState(Mesh m) : mesh(std::move(m)) {}
};
// 生成无向边的唯一标识键
// 无向边的两个顶点a、b无顺序之分，通过交换使a<=b，确保(a,b)和(b,a)生成同一键
long long edge_key(int a,int b) {
    if(a>b) swap(a,b);
    // 将a（32位）存到64位整数的高32位，b存到低32位，生成唯一键
    return static_cast<unsigned long long>(a)<<32 | static_cast<unsigned long long>(b);
}
// 求解使二次误差最小的最优顶点位置
// 输入：4x4二次误差矩阵Q（每个顶点的vQ，或合并边时a、b顶点vQ的和）
// 求导数Ax=-b
Vec3 solve_optimal(const Matrix &Q){
    // 提取Q矩阵的3x3子矩阵A（对应x、y、z的二次项和交叉项）
    // Q矩阵结构定义：[ m0 m1 m2 m3;
    //               m1 m4 m5 m6;
    //               m2 m5 m7 m8;
    //               m3 m6 m8 m9 ]
    double A[3][3];
    A[0][0]=Q.m[0]; A[0][1]=Q.m[1]; A[0][2]=Q.m[2];
    A[1][0]=Q.m[1]; A[1][1]=Q.m[4]; A[1][2]=Q.m[5];
    A[2][0]=Q.m[2]; A[2][1]=Q.m[5]; A[2][2]=Q.m[7];
    // 计算3x3矩阵A的行列式（判断A是否可逆）
    const double det = A[0][0]*(A[1][1]*A[2][2]-A[1][2]*A[2][1])
                        - A[0][1]*(A[1][0]*A[2][2]-A[1][2]*A[2][0])
                        + A[0][2]*(A[1][0]*A[2][1]-A[1][1]*A[2][0]);
    Vec3 res{0,0,0};// 初始化最优位置为原点（若A不可逆则返回此默认值）
    // 若行列式绝对值大于阈值（1e-12），说明A可逆，可通过解方程求解最优位置
    if (fabs(det) > 1e-12) {
        // 提取常数项向量b（对应Q矩阵的m3、m6、m8，即x、y、z的一次项系数）
        const double b[3] = { Q.m[3], Q.m[6], Q.m[8] };
        // 误差最小化的条件等价于解线性方程组 A * x = -b（x为最优位置的(x,y,z)）
        double inv[3][3];  // 存储A矩阵的逆矩阵
        const double invdet = 1.0 / det;  // 行列式的倒数
        // 用克拉默法则（伴随矩阵法）计算3x3矩阵A的逆矩阵
        inv[0][0] = (A[1][1] * A[2][2] - A[1][2] * A[2][1]) * invdet;
        inv[0][1] = (A[0][2] * A[2][1] - A[0][1] * A[2][2]) * invdet;
        inv[0][2] = (A[0][1] * A[1][2] - A[0][2] * A[1][1]) * invdet;
        inv[1][0] = (A[1][2] * A[2][0] - A[1][0] * A[2][2]) * invdet;
        inv[1][1] = (A[0][0] * A[2][2] - A[0][2] * A[2][0]) * invdet;
        inv[1][2] = (A[0][2] * A[1][0] - A[0][0] * A[1][2]) * invdet;
        inv[2][0] = (A[1][0] * A[2][1] - A[1][1] * A[2][0]) * invdet;
        inv[2][1] = (A[0][1] * A[2][0] - A[0][0] * A[2][1]) * invdet;
        inv[2][2] = (A[0][0] * A[1][1] - A[0][1] * A[1][0]) * invdet;
        // 计算最优位置x = inv(A) * (-b)
        double x[3];
        for (int i = 0; i < 3; ++i) {
            x[i] = 0;
            for (int j = 0; j < 3; ++j) {
                x[i] += inv[i][j] * (-b[j]);  // 代入-b计算
            }
        }
        // 将求解结果赋值给返回向量
        res.x = x[0];
        res.y = x[1];
        res.z = x[2];
    }
    // 若A不可逆（行列式接近0），直接返回默认原点（后续可优化为返回两顶点中点）
    return res;
}
// 构建QEM（二次误差度量）：计算顶点二次误差矩阵、生成边列表并初始化边的合并代价与最优位置
void build_qem(QEMState &S) {
    const size_t n = S.mesh.vert.size();
    S.vQ.assign(n, Matrix());  // 初始化每个顶点的二次误差矩阵（初始为零矩阵）
    // 第一步：计算每个面的平面方程，生成对应的二次型矩阵并累加到顶点的vQ中
    for (const auto &[v] : S.mesh.faces) {  // 遍历网格的每个面（假设面由三个顶点索引v[0],v[1],v[2]组成）
        // 提取面的三个顶点坐标
        const auto [x0, y0, z0] = S.mesh.vert[v[0]];
        const auto [x1, y1, z1] = S.mesh.vert[v[1]];
        const auto [x2, y2, z2] = S.mesh.vert[v[2]];
        // 计算面的两个边向量e1、e2，通过叉乘求面的法向量nrm
        const Vec3 e1{x1 - x0, y1 - y0, z1 - z0};
        const Vec3 e2{x2 - x0, y2 - y0, z2 - z0};
        Vec3 nrm{ e1.y*e2.z - e1.z*e2.y, e1.z*e2.x - e1.x*e2.z, e1.x*e2.y - e1.y*e2.x };
        // 法向量归一化（确保是单位向量）
        const double norm = sqrt(nrm.x*nrm.x + nrm.y*nrm.y + nrm.z*nrm.z);
        if (norm == 0) continue;  // 法向量长度为0，跳过（退化面）
        nrm.x /= norm; nrm.y /= norm; nrm.z /= norm;
        // 平面方程为 ax + by + cz + d = 0，其中(a,b,c)是法向量，d由顶点坐标计算
        const double a = nrm.x;
        const double b = nrm.y;
        const double c = nrm.z;
        const double d = -(a*x0 + b*y0 + c*z0);
        // 由平面方程生成对应的二次型矩阵Q（quadric矩阵）
        const Matrix Q = make_quadric_from_plane(a, b, c, d);
        // 将该平面的二次型矩阵累加到面的三个顶点的vQ中
        S.vQ[v[0]] += Q;
        S.vQ[v[1]] += Q;
        S.vQ[v[2]] += Q;
    }
    // 第二步：构建边列表（遍历所有面的边，避免重复添加）
    S.edge_map.clear();
    S.edges.clear();
    int fid = 0;  // 面ID（此处未实际使用，可忽略）
    for (const auto &[v] : S.mesh.faces) {  // 遍历每个面
        for (int k = 0; k < 3; ++k) {  // 遍历面的三条边
            const int a = v[k];
            const int b = v[(k + 1) % 3];  // 边的两个顶点（无向边，a和b顺序会被edge_key统一）
            // 生成边的唯一键，确保(a,b)和(b,a)对应同一个键
            if (const long long key = edge_key(a, b); !S.edge_map.contains(key)) {  // 若该边未被添加过
                QEMState::Edge e{};
                e.a = a;
                e.b = b;
                e.valid = true;  // 标记边为有效
                e.id = static_cast<int>(S.edges.size());  // 边的唯一ID（等于在edges中的索引）
                S.edge_map[key] = e.id;  // 记录键到边索引的映射
                S.edges.push_back(e);    // 将边加入列表
            }
        }
        ++fid;
    }
    // 第三步：计算每条边的初始合并代价和最优合并位置
    for (auto &e : S.edges) {  // 遍历所有边
        // 合并边的两个顶点a和b，其总二次误差矩阵为两者vQ的和
        Matrix Q = S.vQ[e.a];
        Q += S.vQ[e.b];
        // 求解使总二次误差最小的最优顶点位置
        const Vec3 opt = solve_optimal(Q);
        e.pos = opt;  // 记录该边的最优合并位置
        // 计算该最优位置的二次误差（即合并代价）
        const double x = opt.x;
        const double y = opt.y;
        const double z = opt.z;
        const double v4[4] = {x, y, z, 1.0};  // 齐次坐标[ x, y, z, 1 ]
        double cost = 0;
        // 展开二次型计算：v^T * Q * v（遍历4x4矩阵的所有元素）
        const double mat[4][4] = {
            {Q.m[0], Q.m[1], Q.m[2], Q.m[3]},
            {Q.m[1], Q.m[4], Q.m[5], Q.m[6]},
            {Q.m[2], Q.m[5], Q.m[7], Q.m[8]},
            {Q.m[3], Q.m[6], Q.m[8], Q.m[9]}
        };
        for (int i = 0; i < 4; ++i) {
            for (int j = 0; j < 4; ++j) {
                cost += v4[i] * mat[i][j] * v4[j];
            }
        }
        e.cost = cost;  // 记录该边的合并代价
    }
}

struct EdgeCmp { bool operator()(const QEMState::Edge* a, const QEMState::Edge* b) const { return a->cost > b->cost; } };

// 基于QEM（二次误差度量）算法的网格简化函数
// 输入：要简化的网格mesh，保留顶点的比例keep_ratio（0-100之间，如50表示保留50%的顶点）
void qem_simplify(Mesh &mesh, const double keep_ratio) {
    // 校验保留比例的有效性，无效则直接返回
    if (keep_ratio <= 0 || keep_ratio > 100) return;

    // 初始化QEM状态，传入待简化的网格
    QEMState S(mesh);
    // 构建QEM所需的核心数据：顶点二次误差矩阵、边列表及边的代价和最优位置
    build_qem(S);

    // 计算目标顶点数：至少保留4个顶点，且为原顶点数的keep_ratio%
    const int target = max(4, static_cast<int>(round(S.mesh.vert.size() * (keep_ratio / 100.0))));
    int currV = static_cast<int>(S.mesh.vert.size());  // 记录当前顶点数

    // 标记顶点是否"存活"（未被合并）
    vector alive(currV, true);
    // 记录每个顶点关联的面索引（用于后续面的更新）
    vector<vector<int>> vFaces(currV);
    for (int i = 0; i < static_cast<int>(S.mesh.faces.size()); ++i) {
        for (auto &f = S.mesh.faces[i]; const int k : f.v)
            vFaces[k].push_back(i);
    }

    // 构建优先队列：按边的合并代价从小到大排序（EdgeCmp为自定义比较器）
    priority_queue<QEMState::Edge*, vector<QEMState::Edge*>, EdgeCmp> pq;
    for (auto &e : S.edges) pq.push(&e);

    // 网格简化主循环：持续合并代价最小的边，直到顶点数达到目标
    int iter = 0;
    while (currV > target && !pq.empty()) {
        const auto e = pq.top(); pq.pop();  // 取出代价最小的边

        // 检查边是否有效，以及两个顶点是否仍存活
        if (!e->valid) continue;
        const int a = e->a;
        const int b = e->b;
        if (!alive[a] || !alive[b]) continue;

        // 合并顶点b到顶点a，新位置为边的最优合并位置
        const Vec3 new_pos = e->pos;
        S.mesh.vert[a] = new_pos;  // 更新顶点a的位置
        alive[b] = false;          // 标记顶点b为不存活
        --currV;                   // 当前顶点数减一

        // 更新面：将面中所有b的引用替换为a，并过滤退化面（顶点重复的面）
        vector<Triangle> new_faces;
        new_faces.reserve(S.mesh.faces.size());
        for (const auto &f : S.mesh.faces) {
            Triangle nf = f;
            for (int &k : nf.v) {
                if (k == b) k = a;  // 替换顶点b为a
            }
            // 检查是否为退化面（三个顶点存在重复），若是则跳过
            if (nf.v[0] == nf.v[1] || nf.v[1] == nf.v[2] || nf.v[2] == nf.v[0]) {
                continue;
            }
            new_faces.push_back(nf);
        }
        S.mesh.faces.swap(new_faces);  // 替换为新的面列表

        // 重新构建QEM状态（因网格结构变化，需更新误差矩阵和边信息）
        build_qem(S);

        // 重建优先队列（原有队列已失效，需重新加载有效边）
        while (!pq.empty()) pq.pop();
        for (auto &ee : S.edges) {
            if (ee.valid) pq.push(&ee);
        }
        // 防止循环次数过多
        if (++iter > 1000000) break;
    }
    // 压缩顶点列表：只保留存活的顶点，并重新映射索引
    vector remap(S.mesh.vert.size(), -1);
    vector<Vec3> new_vert;
    new_vert.reserve(currV);
    for (size_t i = 0; i < S.mesh.vert.size(); ++i) {
        if (alive[i]) {  // 仅保留存活的顶点
            remap[i] = static_cast<int>(new_vert.size());
            new_vert.push_back(S.mesh.vert[i]);
        }
    }
    // 更新面的顶点索引为压缩后的新索引
    for (auto &[v] : S.mesh.faces) {
        for (int k = 0; k < 3; ++k) {
            v[k] = remap[v[k]];
        }
    }
    // 将简化后的网格赋值给输入的mesh
    mesh.vert.swap(new_vert);
    mesh.faces.swap(S.mesh.faces);
}

// ------------------- Loop 细分 -------------------
// Loop细分算法实现：对三角形网格进行指定次数的细分，提高网格分辨率并保持平滑性
// 参数：mesh - 待细分的网格引用；times - 细分次数
void loop_subdivide(Mesh &mesh, int times) {
    // 执行times次细分迭代
    for (int t = 0; t < times; ++t) {
        // 获取当前网格的顶点数量
        size_t n = mesh.vert.size();
        // 构建边与面的映射关系及顶点邻接表
        unordered_map<long long, vector<int>> edge2faces; // 键为边的唯一标识（由两个顶点ID组合），值为共享该边的面索引列表
        vector<vector<int>> neighbors(n);// 存储每个顶点的相邻顶点ID列表
        // 遍历所有三角形面，构建边面映射和顶点邻接关系
        for (int i = 0; i < static_cast<int>(mesh.faces.size()); ++i) {
            // 取出当前面的三个顶点（假设每个面是三角形，v为顶点ID数组）
            auto &[v] = mesh.faces[i];
            // 处理面的三条边（a->b, b->c, c->a）
            for (int k = 0; k < 3; ++k) {
                int a = v[k];                  // 边的起点
                int b = v[(k + 1) % 3];        // 边的终点（循环取 next 顶点）
                long long key = edge_key(a, b); // 生成边的唯一标识（自定义函数）
                edge2faces[key].push_back(i);   // 记录当前面与该边的关联
                // 更新顶点邻接关系（a的邻居加入b，b的邻居加入a）
                neighbors[a].push_back(b);
                neighbors[b].push_back(a);
            }
        }
        // 对每个顶点的邻接列表去重并排序（确保邻居不重复且顺序一致）
        for (auto &v_neighbors : neighbors) {
            ranges::sort(v_neighbors);
            // 移除重复的邻居顶点
            v_neighbors.erase(ranges::unique(v_neighbors).begin(), v_neighbors.end());
        }
        // 计算新的边顶点（细分后每条边会新增一个顶点）
        unordered_map<long long, int> edge_new_v;// 存储边到新顶点ID的映射
        vector<Vec3> new_vert = mesh.vert; // 先保留旧顶点，后续添加新边顶点
        // 遍历所有边，计算新边顶点的位置
        for (auto &[edge_key, face_indices] : edge2faces) {
            // 从边的唯一标识中解析出两个顶点ID（假设高位存a，低位存b）
            int a = static_cast<int>(edge_key >> 32);
            int b = static_cast<int>(edge_key & 0xffffffff);
            auto [x1, y1, z1] = mesh.vert[a];  // 顶点a的坐标
            auto [x2, y2, z2] = mesh.vert[b];  // 顶点b的坐标
            Vec3 newp{};             // 新边顶点的坐标
            if (face_indices.size() == 2) {
                // 内部边（被两个面共享）：使用Loop细分公式计算新顶点
                // 取出共享该边的两个面
                auto &[v1] = mesh.faces[face_indices[0]];
                auto &[v2] = mesh.faces[face_indices[1]];
                // 找到两个面中与当前边（a,b）相对的顶点（非a和b的顶点）
                int opp1 = -1, opp2 = -1;
                for (int k = 0; k < 3; ++k) {
                    if (v1[k] != a && v1[k] != b) opp1 = v1[k];
                }
                for (int k = 0; k < 3; ++k) {
                    if (v2[k] != a && v2[k] != b) opp2 = v2[k];
                }
                // 相对顶点的坐标
                auto [xp1, yp1, zp1] = mesh.vert[opp1];
                auto [xp2, yp2, zp2] = mesh.vert[opp2];
                // Loop内部边顶点公式：3/8*(a+b) + 1/8*(opp1+opp2)
                newp.x = 3.0 / 8.0 * (x1 + x2) + 1.0 / 8.0 * (xp1 + xp2);
                newp.y = 3.0 / 8.0 * (y1 + y2) + 1.0 / 8.0 * (yp1 + yp2);
                newp.z = 3.0 / 8.0 * (z1 + z2) + 1.0 / 8.0 * (zp1 + zp2);
            } else {
                // 边界边（只属于一个面）：新顶点为边的中点
                newp.x = 0.5 * (x1 + x2);
                newp.y = 0.5 * (y1 + y2);
                newp.z = 0.5 * (z1 + z2);
            }
            // 记录新边顶点的ID并添加到顶点列表
            int new_vid = static_cast<int>(new_vert.size());
            new_vert.push_back(newp);
            edge_new_v[edge_key] = new_vid;
        }

        // 计算旧顶点的新位置（细分后旧顶点会移动，保持平滑）
        vector<Vec3> updated_old(n);
        for (int i = 0; i < n; ++i) {
            int k = static_cast<int>(neighbors[i].size());  // 顶点i的邻居数量
            if (k < 3) {
                // 边界顶点或孤立顶点：位置不变（边界顶点特殊处理）
                updated_old[i] = mesh.vert[i];
                continue;
            }
            // 计算Loop细分中旧顶点的权重系数beta
            // 若为3个邻居（三角形顶点），beta=3/16；否则beta=3/(8*k)
            double beta = (k == 3) ? 3.0 / 16.0 : 3.0 / (8.0 * k);
            // 计算所有邻居顶点的坐标和
            Vec3 sum{0, 0, 0};
            for (int nb : neighbors[i]) {
                sum.x += mesh.vert[nb].x;
                sum.y += mesh.vert[nb].y;
                sum.z += mesh.vert[nb].z;
            }
            // 旧顶点新位置公式：(1 - k*beta)*原位置 + beta*邻居和
            updated_old[i].x = (1 - k * beta) * mesh.vert[i].x + beta * sum.x;
            updated_old[i].y = (1 - k * beta) * mesh.vert[i].y + beta * sum.y;
            updated_old[i].z = (1 - k * beta) * mesh.vert[i].z + beta * sum.z;
        }

        // 构建新的三角形面：每个旧三角形会细分为4个新三角形
        vector<Triangle> new_faces;
        new_faces.reserve(mesh.faces.size() * 4);  // 预分配空间

        // 遍历所有旧面，生成新面
        for (auto &[v] : mesh.faces) {
            int a = v[0], b = v[1], c = v[2];  // 旧三角形的三个顶点
            // 获取三条边对应的新边顶点ID
            long long abk = edge_key(a, b);
            long long bck = edge_key(b, c);
            long long cak = edge_key(c, a);
            int vab = edge_new_v[abk];  // 边a-b的新顶点
            int vbc = edge_new_v[bck];  // 边b-c的新顶点
            int vca = edge_new_v[cak];  // 边c-a的新顶点
            // 生成4个新三角形：
            // 1. 原顶点a + 边a-b新顶点 + 边c-a新顶点
            Triangle t1{};
            t1.v[0] = a;
            t1.v[1] = vab;
            t1.v[2] = vca;
            new_faces.push_back(t1);
            // 2. 原顶点b + 边b-c新顶点 + 边a-b新顶点
            Triangle t2{};
            t2.v[0] = b;
            t2.v[1] = vbc;
            t2.v[2] = vab;
            new_faces.push_back(t2);
            // 3. 原顶点c + 边c-a新顶点 + 边b-c新顶点
            Triangle t3{};
            t3.v[0] = c;
            t3.v[1] = vca;
            t3.v[2] = vbc;
            new_faces.push_back(t3);
            // 4. 三条边的新顶点组成的三角形
            Triangle t4{};
            t4.v[0] = vab;
            t4.v[1] = vbc;
            t4.v[2] = vca;
            new_faces.push_back(t4);
        }
        // 更新网格数据：替换顶点和面
        mesh.vert = new_vert;                  // 新顶点列表（旧顶点+新边顶点）
        for (int i = 0; i < n; ++i) {
            mesh.vert[i] = updated_old[i];     // 更新旧顶点的位置
        }
        mesh.faces.swap(new_faces);             // 替换为新的面列表
    }
}
// ------------------- OBJ 输出 -------------------

bool save_obj(const string &path, const Mesh &m){
    ofstream out(path);
    if(!out.is_open()) return false;
    for(const auto &[x, y, z]: m.vert) out<<"v "<<x<<" "<<y<<" "<<z<<"\n";
    for(const auto &[v]: m.faces) out<<"f "<<v[0]+1<<" "<<v[1]+1<<" "<<v[2]+1<<"\n";
    return true;
}

// ------------------- 可视化 -------------------
static auto vertex_shader_src = R"glsl(
    #version 330 core
    layout(location=0) in vec3 aPos;
    layout(location=1) in vec3 aNormal;

    uniform mat4 MVP;
    uniform mat4 M;
    uniform mat3 N;

    out vec3 vWorldPos;
    out vec3 vNormal; // smooth normal in world-space

    void main(){
        vec4 wp = M * vec4(aPos,1.0);
        vWorldPos = wp.xyz;
        vNormal = normalize(N * aNormal);
        gl_Position = MVP * vec4(aPos,1.0);
    }
)glsl";
static auto frag_shader_src = R"glsl(
    #version 330 core
    in vec3 vWorldPos;
    in vec3 vNormal;

    out vec4 FragColor;

    uniform vec3 uLightDir; // world-space direction, normalized
    uniform vec3 uViewPos;  // world-space camera pos
    uniform vec3 uColor;    // base color
    uniform int  uShading;  // 0: smooth, 1: flat
    uniform vec3 uLightColor;
    uniform float uAmbient;

    void main(){
        // 平滑或平面法线
        vec3 n = (uShading==0)
            ? normalize(vNormal)
            : normalize(cross(dFdx(vWorldPos), dFdy(vWorldPos)));

        // 双面光照：若背面则翻转法线
        if(dot(n, -uLightDir) < 0.0) n = -n;

        float ndl = max(dot(n, -uLightDir), 0.0);
        vec3 ambient = uAmbient * uColor;

        float lambert = 0.2 + 0.8 * ndl;
        vec3 diffuse = lambert * uLightColor * uColor;

        vec3 V = normalize(uViewPos - vWorldPos);
        vec3 H = normalize(-uLightDir + V);
        float spec = pow(max(dot(n, H), 0.0), 32.0);
        vec3 specular = 0.25 * spec * uLightColor;

        FragColor = vec4(ambient + diffuse + specular, 1.0);
    }
)glsl";
GLuint compile_shader(const GLenum type, const char *src){
    const GLuint s=glCreateShader(type); glShaderSource(s,1,&src,nullptr);
    glCompileShader(s); int ok; glGetShaderiv(s,GL_COMPILE_STATUS,&ok);
    if(!ok) {
        char buf[1024]; glGetShaderInfoLog(s,1024,nullptr,buf); cerr<<"Shader compile error:"<<buf<<"\n";
    }
    return s;
}
struct GLMesh { GLuint vao=0, vbo=0, ebo=0; int elem=0; GLuint nbo=0; };
// 计算平滑法线（顶点相邻三角面法线累加后归一化）
static vector<Vec3> compute_vertex_normals(const Mesh& m){
    vector<Vec3> n(m.vert.size(), {0,0,0});
    for(const auto &[v] : m.faces){
        const auto [x, y, z]=m.vert[v[0]];
        const auto [x1, y1, z1]=m.vert[v[1]];
        const auto [x2, y2, z2]=m.vert[v[2]];
        const Vec3 e1{x1-x, y1-y, z1-z};
        const Vec3 e2{x2-x, y2-y, z2-z};
        const Vec3 fn{ e1.y*e2.z - e1.z*e2.y, e1.z*e2.x - e1.x*e2.z, e1.x*e2.y - e1.y*e2.x };
        // 累加未归一面法线，等价于按面积加权
        for(int k=0;k<3;++k){
            const int vi=v[k];
            n[vi].x += fn.x; n[vi].y += fn.y; n[vi].z += fn.z;
        }
    }
    for(auto &v : n){
        if(const double len = sqrt(v.x*v.x+v.y*v.y+v.z*v.z); len>1e-12) {
            v.x/=len; v.y/=len; v.z/=len;
        }
        else { v={0,1,0}; }
    }
    return n;
}
void upload_mesh_gl(const Mesh &m, GLMesh &g){
    vector<float> verts; verts.reserve(m.vert.size()*3);
    for(const auto &[x, y, z]: m.vert) {
        verts.push_back(static_cast<float>(x)); verts.push_back(static_cast<float>(y)); verts.push_back(static_cast<float>(z));
    }
    vector<unsigned int> idx; idx.reserve(m.faces.size()*3);
    for(const auto &[v]: m.faces){ idx.push_back(v[0]); idx.push_back(v[1]); idx.push_back(v[2]); }

    const auto norms = compute_vertex_normals(m);
    vector<float> normals; normals.reserve(norms.size()*3);
    for(const auto &[x, y, z] : norms) {
        normals.push_back(static_cast<float>(x)); normals.push_back(static_cast<float>(y)); normals.push_back(static_cast<float>(z));
    }

    if(g.vao==0) glGenVertexArrays(1,&g.vao);
    if(g.vbo==0) glGenBuffers(1,&g.vbo);
    if(g.ebo==0) glGenBuffers(1,&g.ebo);
    if(g.nbo==0) glGenBuffers(1,&g.nbo);

    glBindVertexArray(g.vao);

    glBindBuffer(GL_ARRAY_BUFFER,g.vbo);
    glBufferData(GL_ARRAY_BUFFER, verts.size()*sizeof(float), verts.data(), GL_STATIC_DRAW);
    glVertexAttribPointer(0,3,GL_FLOAT,GL_FALSE,3*sizeof(float),static_cast<void *>(nullptr));
    glEnableVertexAttribArray(0);

    glBindBuffer(GL_ARRAY_BUFFER,g.nbo);
    glBufferData(GL_ARRAY_BUFFER, normals.size()*sizeof(float), normals.data(), GL_STATIC_DRAW);
    glVertexAttribPointer(1,3,GL_FLOAT,GL_FALSE,3*sizeof(float),static_cast<void *>(nullptr));
    glEnableVertexAttribArray(1);

    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER,g.ebo);
    glBufferData(GL_ELEMENT_ARRAY_BUFFER, idx.size()*sizeof(unsigned int), idx.data(), GL_STATIC_DRAW);
    g.elem = static_cast<int>(idx.size());

    glBindVertexArray(0);
}

struct Cam {
    float yaw=0, pitch=0; float dist=2.5f; double lastX=0,lastY=0; bool dragging=false; bool left=false;
} cam;
void cursor_pos_cb(GLFWwindow* , const double x, const double y){
    if(cam.dragging) {
        const double dx=x-cam.lastX;
        const double dy=y-cam.lastY;
        cam.yaw += static_cast<float>(dx)*0.5f;
        cam.pitch += static_cast<float>(dy)*0.5f;
    }
    cam.lastX=x; cam.lastY=y;
}
void mouse_btn_cb(GLFWwindow* , const int b, const int a, int ) {
    if(b==GLFW_MOUSE_BUTTON_LEFT) {
        if(a==GLFW_PRESS) {
            cam.dragging=true;
        } else cam.dragging=false;
    }
}
void scroll_cb(GLFWwindow* , double , const double y) {
    cam.dist *= static_cast<float>(pow(0.95, y));
    if(cam.dist<0.01f) cam.dist=0.01f;
}

int main(){
    string mode; cout<<"输入模式(QEM或LOOP)：\t";
    cin>>mode;
    int param;
    if(mode=="QEM"||mode=="qem"||mode=="Qem") {
        cout<<"输入参数(QEM百分比，0-100)：\t"; cin>>param;
    } else {
        cout<<"输入参数(LOOP细分次数，正整数)：\t"; cin>>param;
    }
    string path = R"(D:\IDE\Clion\opengl\cg\exp5\rbt.obj)";
    cout<<"输入OBJ路径（回车使用默认: "<<path<<"）:\t";
    string tmp; getline(cin,tmp); string line;
    getline(cin,line); if(!line.empty()) path=line;
    Mesh mesh;
    cout<<"读取文件: "<<path<<"\n";
    if(!load_obj(path, mesh)){
        cerr<<"无法读取OBJ或文件格式不支持。\n"; return 0;
    }
    cout<<"读取 "<<mesh.vert.size()<<" 顶点, "<<mesh.faces.size()<<" 面\n";

    // 保留一份原始网格
    Mesh mesh_orig = mesh;

    if(mode=="QEM"||mode=="qem"||mode=="Qem"){
        double keep = max(1,min(100,param));
        cout<<"开始QEM简化，保留 "<<keep<<"% 顶点...\n";
        qem_simplify(mesh, keep);
        cout<<"简化后: "<<mesh.vert.size()<<" 顶点, "<<mesh.faces.size()<<" 面\n";
        string out_p = "../exp5/simplified.obj"; save_obj(out_p, mesh); cout<<"输出文件: "<<out_p<<"\n";
    } else {
        int times = max(0,param);
        cout<<"开始Loop细分, 次数="<<times<<" ...\n";
        loop_subdivide(mesh, times);
        cout<<"细分后: "<<mesh.vert.size()<<" 顶点, "<<mesh.faces.size()<<" 面\n";
        string out_p = "../exp5/subdivided.obj"; save_obj(out_p, mesh); cout<<"输出文件: "<<out_p<<"\n";
    }

    // 初始化 GLFW + GLAD
    if(!glfwInit()){ cerr<<"GLFW init failed\n"; return 0; }
    glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR,3);glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR,3);
    glfwWindowHint(GLFW_OPENGL_PROFILE, GLFW_OPENGL_CORE_PROFILE);
    GLFWwindow* window = glfwCreateWindow(1500,1000,"Mesh Viewer", nullptr, nullptr);
    if(!window){ cerr<<"无法创建窗口\n"; glfwTerminate(); return 0; }
    glfwMakeContextCurrent(window);
    if(!gladLoadGLLoader(reinterpret_cast<GLADloadproc>(glfwGetProcAddress))) {
        cerr<<"glad init failed\n"; return 0;
    }
    glfwSetCursorPosCallback(window, cursor_pos_cb); glfwSetMouseButtonCallback(window, mouse_btn_cb); glfwSetScrollCallback(window, scroll_cb);
    GLuint vs = compile_shader(GL_VERTEX_SHADER, vertex_shader_src); GLuint fs = compile_shader(GL_FRAGMENT_SHADER, frag_shader_src);
    GLuint prog = glCreateProgram(); glAttachShader(prog, vs); glAttachShader(prog, fs); glLinkProgram(prog);
    int ok; glGetProgramiv(prog, GL_LINK_STATUS, &ok);
    if(!ok) {
        char buf[1024]; glGetProgramInfoLog(prog,1024,nullptr,buf); cerr<<"Link error:"<<buf<<"\n";
    }

    // 确保两面都会被绘制
    glDisable(GL_CULL_FACE);

    // 上传两个网格（原始/处理后）
    GLMesh glm_eshOrig, gl_meshProc;
    upload_mesh_gl(mesh_orig, glm_eshOrig);
    upload_mesh_gl(mesh,      gl_meshProc);

    bool wire=false; bool show_faces=true;
    int shadeMode = 0; // 0: smooth, 1: flat
    // 删除：调色板与按键 C 切换

    while(!glfwWindowShouldClose(window)){
        if(glfwGetKey(window, GLFW_KEY_Q)==GLFW_PRESS) cam.dist*=0.995f;
        if(glfwGetKey(window, GLFW_KEY_W)==GLFW_PRESS) cam.dist*=1.005f;
        if(glfwGetKey(window, GLFW_KEY_E)==GLFW_PRESS) {
            wire = !wire; show_faces = !show_faces; std::this_thread::sleep_for(std::chrono::milliseconds(200));
        }
        if(glfwGetKey(window, GLFW_KEY_F)==GLFW_PRESS) {
            shadeMode = 1 - shadeMode; std::this_thread::sleep_for(std::chrono::milliseconds(200));
        }
        int width, height; glfwGetFramebufferSize(window, &width, &height); glViewport(0,0,width,height);
        // 背景置黑
        glClearColor(0.0f, 0.0f, 0.0f, 1.0f);
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
        glEnable(GL_DEPTH_TEST);
        glUseProgram(prog);

        // compute MVP with auto-scale to fit bbox
        float aspect = width>0? static_cast<float>(width)/height:1.0f;
        glm::mat4 proj = glm::perspective(glm::radians(45.0f), aspect, 0.01f, 100.0f);
        glm::mat4 view = glm::translate(glm::mat4(1.0f), glm::vec3(0,0,-cam.dist));
        view = glm::rotate(view, glm::radians(cam.pitch), glm::vec3(1,0,0));
        view = glm::rotate(view, glm::radians(cam.yaw), glm::vec3(0,1,0));

        // 修改：分别计算原始与处理后网格的 bbox/center，并据此统一缩放与左右偏移
        auto compute_bbox = [](const Mesh& m){
            Vec3 minv{1e9,1e9,1e9}, maxv{-1e9,-1e9,-1e9};
            for(const auto&[x, y, z]: m.vert){
                minv.x=min(minv.x,x); minv.y=min(minv.y,y); minv.z=min(minv.z,z);
                maxv.x=max(maxv.x,x); maxv.y=max(maxv.y,y); maxv.z=max(maxv.z,z);
            }
            return pair(minv,maxv);
        };
        auto [min_o,max_o] = compute_bbox(mesh_orig);
        auto [min_p,max_p] = compute_bbox(mesh);
        Vec3 center_o{ (min_o.x+max_o.x)/2.0, (min_o.y+max_o.y)/2.0, (min_o.z+max_o.z)/2.0 };
        Vec3 center_p{ (min_p.x+max_p.x)/2.0, (min_p.y+max_p.y)/2.0, (min_p.z+max_p.z)/2.0 };
        double extent_o = max({max_o.x-min_o.x, max_o.y-min_o.y, max_o.z-min_o.z});
        double extent_p = max({max_p.x-min_p.x, max_p.y-min_p.y, max_p.z-min_p.z});
        double maxExtent = max(extent_o, extent_p);
        auto scale = static_cast<float>(maxExtent > 1e-12 ? 2.0 / maxExtent : 1.0); // 归一化到约[-1,1]
        float sep = 1.0f; // 左右分隔距离（归一化空间）

        glm::mat4 T_o = glm::translate(glm::mat4(1.0f), glm::vec3(-center_o.x, -center_o.y, -center_o.z));
        glm::mat4 T_p = glm::translate(glm::mat4(1.0f), glm::vec3(-center_p.x, -center_p.y, -center_p.z));
        glm::mat4 S    = glm::scale(glm::mat4(1.0f), glm::vec3(scale, scale, scale));
        glm::mat4 OffL = glm::translate(glm::mat4(1.0f), glm::vec3(-sep, 0.0f, 0.0f));
        glm::mat4 OffR = glm::translate(glm::mat4(1.0f), glm::vec3( sep, 0.0f, 0.0f));

        glm::mat4 model_o = OffL * S * T_o;
        glm::mat4 model_p = OffR * S * T_p;

        glm::mat4 MVP_o = proj * view * model_o;
        glm::mat4 MVP_p = proj * view * model_p;
        glm::mat3 N_o = glm::inverseTranspose(glm::mat3(model_o));
        glm::mat3 N_p = glm::inverseTranspose(glm::mat3(model_p));

        // uniforms
        GLint locMVP = glGetUniformLocation(prog, "MVP");
        GLint locM   = glGetUniformLocation(prog, "M");
        GLint locN   = glGetUniformLocation(prog, "N");
        // 光照与相机
        glm::mat4 invV = glm::inverse(view);
        auto camWorld = glm::vec3(invV * glm::vec4(0,0,0,1));
        GLint locLd = glGetUniformLocation(prog, "uLightDir");
        GLint locVp = glGetUniformLocation(prog, "uViewPos");
        GLint locCol= glGetUniformLocation(prog, "uColor");
        GLint locSh = glGetUniformLocation(prog, "uShading");
        GLint locLC = glGetUniformLocation(prog, "uLightColor");
        GLint locAm = glGetUniformLocation(prog, "uAmbient");

        glm::vec3 lightDir = glm::normalize(glm::vec3(0.3f, 0.8f, 0.6f));
        glUniform3fv(locLd,1,&lightDir[0]);
        glUniform3fv(locVp,1,&camWorld[0]);
        glm::vec3 lightColor(1.0f, 1.0f, 1.0f);
        glUniform3fv(locLC,1,&lightColor[0]);
        glUniform1f(locAm, 0.35f);
        glUniform1i(locSh, shadeMode);

        // 绘制原始（左）
        glUniformMatrix4fv(locMVP,1,GL_FALSE,&MVP_o[0][0]);
        glUniformMatrix4fv(locM,  1,GL_FALSE,&model_o[0][0]);
        glUniformMatrix3fv(locN,  1,GL_FALSE,&N_o[0][0]);
        glm::vec3 baseColorOrig(0.82f, 0.86f, 0.95f); // 略带蓝，便于区分
        glUniform3fv(locCol,1,&baseColorOrig[0]);
        glBindVertexArray(glm_eshOrig.vao);
        if(wire) glPolygonMode(GL_FRONT_AND_BACK, GL_LINE); else glPolygonMode(GL_FRONT_AND_BACK, GL_FILL);
        glDrawElements(GL_TRIANGLES, glm_eshOrig.elem, GL_UNSIGNED_INT, nullptr);
        glBindVertexArray(0);

        // 绘制处理后（右）
        glUniformMatrix4fv(locMVP,1,GL_FALSE,&MVP_p[0][0]);
        glUniformMatrix4fv(locM,  1,GL_FALSE,&model_p[0][0]);
        glUniformMatrix3fv(locN,  1,GL_FALSE,&N_p[0][0]);
        glm::vec3 baseColorProc(0.95f, 0.75f, 0.35f); // 暖色
        glUniform3fv(locCol,1,&baseColorProc[0]);
        glBindVertexArray(gl_meshProc.vao);
        if(wire) glPolygonMode(GL_FRONT_AND_BACK, GL_LINE); else glPolygonMode(GL_FRONT_AND_BACK, GL_FILL);
        glDrawElements(GL_TRIANGLES, gl_meshProc.elem, GL_UNSIGNED_INT, nullptr);
        glBindVertexArray(0);

        glfwSwapBuffers(window); glfwPollEvents();
    }
    glfwTerminate();
    return 0;
}
