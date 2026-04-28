// mesh_simplify_and_loop_subdivision.cpp
// 单文件示例：读取 OBJ，支持 QEM 网格简化 和 Loop 细分，带 GLFW + GLAD 可视化
// 使用方法：程序启动后通过 cin 输入模式和参数
//   输入模式(QEM 或 LOOP): QEM 或 LOOP
//   如果输入 QEM：接着输入 0-100 的整数表示简化百分比（保留百分比，例如 30 表示保留 30% 顶点）
//   如果输入 LOOP：接着输入正整数表示细分次数
// 默认读取文件：D:\IDE\Clion\opengl\cg\exp5\rbt.obj（若需其它文件名请在运行时输入完整路径）

#include <bits/stdc++.h>
#include <glad/glad.h>
#include <GLFW/glfw3.h>
#include <glm/glm.hpp>
#include <glm/gtc/matrix_transform.hpp>
#include <glm/gtc/type_ptr.hpp>
#include <glm/gtc/matrix_inverse.hpp>

using namespace std;

// ------------------- 简单 OBJ 解析 -------------------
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
        if(line.size()==0) continue;
        stringstream ss(line);
        string tok; ss>>tok;
        if(tok=="v"){
            Vec3 v; ss>>v.x>>v.y>>v.z; m.vert.push_back(v);
        } else if(tok=="vn"){
            Vec3 n; ss>>n.x>>n.y>>n.z; m.normals.push_back(n);
        } else if(tok=="vt"){
            Vec2 t; ss>>t.u>>t.v; m.uvs.push_back(t);
        } else if(tok=="f"){
            vector<string> ids;
            string s;
            while(ss>>s) ids.push_back(s);
            if(ids.size()<3) continue;
            // assume triangles or polygon -> triangulate fan
            for(size_t i=1;i+1<ids.size();++i){
                auto parse_idx=[&](const string &fidx){
                    // formats: v, v/vt, v//vn, v/vt/vn
                    int vi=0; string t=fidx; size_t p=t.find('/');
                    if(p==string::npos) vi=stoi(t);
                    else { vi=stoi(t.substr(0,p)); }
                    if(vi<0) vi = (int)m.vert.size()+1+vi; // negative index
                    return vi-1; // to 0-based
                };
                Triangle tri;
                tri.v[0]=parse_idx(ids[0]);
                tri.v[1]=parse_idx(ids[i]);
                tri.v[2]=parse_idx(ids[i+1]);
                m.faces.push_back(tri);
            }
        }
    }
    return !m.vert.empty() && !m.faces.empty();
}

// ------------------- QEM 简化（简化/示例实现） -------------------
// 该实现为常见的 Garland-Heckbert QEM 的简化版：
//  - 为每个面计算平面二次矩阵 Q = [a b c d]^T [a b c d]
//  - 每个顶点的 Q 为相邻面的 Q 之和
//  - 对每条边计算合并代价（求解最优位置），使用优先队列
//  - 合并边直到目标顶点数

struct Matrix {
    // 4x4 对称矩阵，按上三角存储简化
    double m[10];
    Matrix(){ memset(m,0,sizeof(m)); }
    Matrix(double a){ for(int i=0;i<10;++i) m[i]=a; }
    Matrix& operator+=(const Matrix &o){ for(int i=0;i<10;++i) m[i]+=o.m[i]; return *this; }
};

Matrix make_quadric_from_plane(double a,double b,double c,double d){
    Matrix Q;
    Q.m[0]=a*a; Q.m[1]=a*b; Q.m[2]=a*c; Q.m[3]=a*d;
    Q.m[4]=b*b; Q.m[5]=b*c; Q.m[6]=b*d;
    Q.m[7]=c*c; Q.m[8]=c*d;
    Q.m[9]=d*d;
    return Q;
}

struct QEMState {
    Mesh mesh;
    vector<Matrix> vQ; // per vertex
    struct Edge { int a,b; double cost; Vec3 pos; bool valid; int id; };
    vector<Edge> edges;
    unordered_map<long long,int> edge_map;
    vector<int> vert_map; // map to representative
    vector<vector<int>> v2e; // incident edges

    QEMState(const Mesh &m): mesh(m){ }
};

long long edge_key(int a,int b){ if(a>b) swap(a,b); return ( (long long)a<<32 ) | (unsigned long long)b; }

Vec3 solve_optimal(const Matrix &Q){
    // Solve for v that minimizes v^T * Q * v, with homogeneous coord. 4x4.
    // Here use simple fallback: try minimizing by solving 3x3 submatrix if invertible, else take midpoint.
    // Q matrix mapping: [ m0 m1 m2 m3; m1 m4 m5 m6; m2 m5 m7 m8; m3 m6 m8 m9 ]
    double A[3][3];
    A[0][0]=Q.m[0]; A[0][1]=Q.m[1]; A[0][2]=Q.m[2];
    A[1][0]=Q.m[1]; A[1][1]=Q.m[4]; A[1][2]=Q.m[5];
    A[2][0]=Q.m[2]; A[2][1]=Q.m[5]; A[2][2]=Q.m[7];
    double det = A[0][0]*(A[1][1]*A[2][2]-A[1][2]*A[2][1]) - A[0][1]*(A[1][0]*A[2][2]-A[1][2]*A[2][0]) + A[0][2]*(A[1][0]*A[2][1]-A[1][1]*A[2][0]);
    Vec3 res{0,0,0};
    if(fabs(det)>1e-12){
        // Solve A x = -b where b = [m3, m6, m8]
        double b[3] = { Q.m[3], Q.m[6], Q.m[8] };
        // invert A via Cramer's rule / adjoint
        double inv[3][3];
        double invdet = 1.0/det;
        inv[0][0] = (A[1][1]*A[2][2]-A[1][2]*A[2][1]) * invdet;
        inv[0][1] = (A[0][2]*A[2][1]-A[0][1]*A[2][2]) * invdet;
        inv[0][2] = (A[0][1]*A[1][2]-A[0][2]*A[1][1]) * invdet;
        inv[1][0] = (A[1][2]*A[2][0]-A[1][0]*A[2][2]) * invdet;
        inv[1][1] = (A[0][0]*A[2][2]-A[0][2]*A[2][0]) * invdet;
        inv[1][2] = (A[0][2]*A[1][0]-A[0][0]*A[1][2]) * invdet;
        inv[2][0] = (A[1][0]*A[2][1]-A[1][1]*A[2][0]) * invdet;
        inv[2][1] = (A[0][1]*A[2][0]-A[0][0]*A[2][1]) * invdet;
        inv[2][2] = (A[0][0]*A[1][1]-A[0][1]*A[1][0]) * invdet;
        double x[3];
        for(int i=0;i<3;++i){ x[i]=0; for(int j=0;j<3;++j) x[i]+=inv[i][j]*(-b[j]); }
        res.x = x[0]; res.y = x[1]; res.z = x[2];
    }
    return res;
}

void build_qem(QEMState &S){
    int n = S.mesh.vert.size();
    S.vQ.assign(n, Matrix());
    // compute face planes
    for(auto &f: S.mesh.faces){
        Vec3 p0 = S.mesh.vert[f.v[0]];
        Vec3 p1 = S.mesh.vert[f.v[1]];
        Vec3 p2 = S.mesh.vert[f.v[2]];
        Vec3 e1{p1.x-p0.x,p1.y-p0.y,p1.z-p0.z};
        Vec3 e2{p2.x-p0.x,p2.y-p0.y,p2.z-p0.z};
        Vec3 nrm{ e1.y*e2.z - e1.z*e2.y, e1.z*e2.x - e1.x*e2.z, e1.x*e2.y - e1.y*e2.x };
        double norm = sqrt(nrm.x*nrm.x + nrm.y*nrm.y + nrm.z*nrm.z);
        if(norm==0) continue;
        nrm.x/=norm; nrm.y/=norm; nrm.z/=norm;
        double a=nrm.x,b=nrm.y,c=nrm.z;
        double d = -(a*p0.x + b*p0.y + c*p0.z);
        Matrix Q = make_quadric_from_plane(a,b,c,d);
        S.vQ[f.v[0]] += Q; S.vQ[f.v[1]] += Q; S.vQ[f.v[2]] += Q;
    }
    // build edge list
    S.edge_map.clear(); S.edges.clear();
    int fid=0;
    for(auto &f: S.mesh.faces){
        for(int k=0;k<3;++k){ int a=f.v[k], b=f.v[(k+1)%3];
            long long key=edge_key(a,b);
            if(S.edge_map.find(key)==S.edge_map.end()){
                QEMState::Edge e; e.a=a; e.b=b; e.valid=true; e.id=(int)S.edges.size();
                S.edge_map[key]=e.id; S.edges.push_back(e);
            }
        }
        ++fid;
    }
    // compute initial costs and positions
    for(auto &e: S.edges){
        Matrix Q = S.vQ[e.a]; Q += S.vQ[e.b];
        Vec3 opt = solve_optimal(Q);
        e.pos = opt;
        // compute cost v^T Q v
        double x=opt.x, y=opt.y, z=opt.z;
        double v4[4]={x,y,z,1.0};
        double cost=0;
        // compute full quad form
        double mat[4][4] = {{Q.m[0],Q.m[1],Q.m[2],Q.m[3]},{Q.m[1],Q.m[4],Q.m[5],Q.m[6]},{Q.m[2],Q.m[5],Q.m[7],Q.m[8]},{Q.m[3],Q.m[6],Q.m[8],Q.m[9]}};
        for(int i=0;i<4;++i) for(int j=0;j<4;++j) cost += v4[i]*mat[i][j]*v4[j];
        e.cost = cost;
    }
}

struct EdgeCmp { bool operator()(const QEMState::Edge* a, const QEMState::Edge* b) const { return a->cost > b->cost; } };

void qem_simplify(Mesh &mesh, double keep_ratio){
    if(keep_ratio<=0 || keep_ratio>100) return;
    QEMState S(mesh);
    build_qem(S);
    int target = max(4, (int)round(S.mesh.vert.size() * (keep_ratio/100.0)));
    int currv = (int)S.mesh.vert.size();
    // vertex valid map
    vector<bool> alive(currv,true);
    // adjacency faces & per-vertex faces
    vector<vector<int>> vfaces(currv);
    for(int i=0;i<(int)S.mesh.faces.size();++i){ auto &f=S.mesh.faces[i]; for(int k=0;k<3;++k) vfaces[f.v[k]].push_back(i); }
    // build priority queue
    priority_queue<QEMState::Edge*, vector<QEMState::Edge*>, EdgeCmp> pq;
    for(auto &e: S.edges) pq.push(&e);

    // We'll perform naive edge collapses: pick smallest cost edge, merge b into a (set a=pos), remap faces.
    int iter=0;
    while(currv>target && !pq.empty()){
        auto e = pq.top(); pq.pop();
        if(!e->valid) continue;
        int a=e->a, b=e->b; if(!alive[a] || !alive[b]) continue;
        // merge b -> a
        Vec3 newpos = e->pos;
        S.mesh.vert[a]=newpos;
        alive[b]=false; --currv;
        // Update faces: replace occurrences of b with a, remove degenerate faces
        vector<Triangle> newfaces; newfaces.reserve(S.mesh.faces.size());
        for(auto &f: S.mesh.faces){
            Triangle nf = f;
            for(int k=0;k<3;++k) if(nf.v[k]==b) nf.v[k]=a;
            // check degenerate
            if(nf.v[0]==nf.v[1] || nf.v[1]==nf.v[2] || nf.v[2]==nf.v[0]) continue;
            newfaces.push_back(nf);
        }
        S.mesh.faces.swap(newfaces);
        // recompute quadrics and edge costs (naive expensive way)
        build_qem(S);
        // rebuild pq
        while(!pq.empty()) pq.pop();
        for(auto &ee: S.edges) if(ee.valid) pq.push(&ee);
        if(++iter>1000000) break;
    }
    // compact vertex list and remap indices
    vector<int> remap(S.mesh.vert.size(), -1); vector<Vec3> newverts; newverts.reserve(currv);
    for(size_t i=0;i<S.mesh.vert.size();++i){ if(alive[i]){ remap[i]=(int)newverts.size(); newverts.push_back(S.mesh.vert[i]); } }
    for(auto &f: S.mesh.faces){ for(int k=0;k<3;++k) f.v[k]=remap[f.v[k]]; }
    mesh.vert.swap(newverts);
    mesh.faces.swap(S.mesh.faces);
}

// ------------------- Loop 细分 -------------------

struct EdgeKey { int a,b; EdgeKey(int x,int y){ if(x<y){a=x;b=y;} else {a=y;b=x;} } };
struct EdgeKeyHash{ size_t operator()(EdgeKey const& k) const noexcept { return ((size_t)k.a<<32) ^ (size_t)k.b; } };
struct EdgeKeyEq{ bool operator()(EdgeKey const& A, EdgeKey const& B) const noexcept { return A.a==B.a && A.b==B.b; } };

void loop_subdivide(Mesh &mesh, int times){
    for(int t=0;t<times;++t){
        int n = mesh.vert.size();
        // build adjacency
        unordered_map<long long, vector<int>> edge2faces;
        vector<vector<int>> neighbors(n);
        for(int i=0;i<(int)mesh.faces.size();++i){ auto &f=mesh.faces[i];
            for(int k=0;k<3;++k){ int a=f.v[k], b=f.v[(k+1)%3]; long long key=edge_key(a,b); edge2faces[key].push_back(i);
                neighbors[a].push_back(b); neighbors[b].push_back(a);
            }
        }
        for(auto &v: neighbors){ sort(v.begin(), v.end()); v.erase(unique(v.begin(), v.end()), v.end()); }
        // compute new edge vertices
        unordered_map<long long,int> edge_newv;
        vector<Vec3> newverts = mesh.vert; // keep old vertices first
        for(auto &ef: edge2faces){
            int a = (int)(ef.first>>32); int b = (int)(ef.first & 0xffffffff);
            Vec3 va = mesh.vert[a], vb = mesh.vert[b];
            Vec3 newp;
            if(ef.second.size()==2){
                // interior edge
                auto &f1 = mesh.faces[ef.second[0]]; auto &f2 = mesh.faces[ef.second[1]];
                int opp1=-1, opp2=-1;
                for(int k=0;k<3;++k) if(f1.v[k]!=a && f1.v[k]!=b) opp1=f1.v[k];
                for(int k=0;k<3;++k) if(f2.v[k]!=a && f2.v[k]!=b) opp2=f2.v[k];
                Vec3 vopp1 = mesh.vert[opp1], vopp2 = mesh.vert[opp2];
                newp.x = 3.0/8.0*(va.x+vb.x) + 1.0/8.0*(vopp1.x+vopp2.x);
                newp.y = 3.0/8.0*(va.y+vb.y) + 1.0/8.0*(vopp1.y+vopp2.y);
                newp.z = 3.0/8.0*(va.z+vb.z) + 1.0/8.0*(vopp1.z+vopp2.z);
            } else {
                // boundary edge: midpoint
                newp.x = 0.5*(va.x+vb.x); newp.y = 0.5*(va.y+vb.y); newp.z = 0.5*(va.z+vb.z);
            }
            int id = (int)newverts.size(); newverts.push_back(newp);
            edge_newv[ef.first]=id;
        }
        // compute new positions for old vertices
        vector<Vec3> updated_old(n);
        for(int i=0;i<n;++i){
            int k = neighbors[i].size();
            if(k<3){ // boundary or isolated: keep
                updated_old[i]=mesh.vert[i];
                continue;
            }
            double beta = (k==3) ? 3.0/16.0 : 3.0/(8.0*k);
            Vec3 sum{0,0,0};
            for(int nb: neighbors[i]){ sum.x+=mesh.vert[nb].x; sum.y+=mesh.vert[nb].y; sum.z+=mesh.vert[nb].z; }
            updated_old[i].x = (1 - k*beta)*mesh.vert[i].x + beta * sum.x;
            updated_old[i].y = (1 - k*beta)*mesh.vert[i].y + beta * sum.y;
            updated_old[i].z = (1 - k*beta)*mesh.vert[i].z + beta * sum.z;
        }
        // build new faces: each old triangle [a,b,c] -> 4 new triangles
        vector<Triangle> newfaces;
        newfaces.reserve(mesh.faces.size()*4);
        for(auto &f: mesh.faces){
            int a=f.v[0], b=f.v[1], c=f.v[2];
            long long abk=edge_key(a,b), bck=edge_key(b,c), cak=edge_key(c,a);
            int vab=edge_newv[abk], vbc=edge_newv[bck], vca=edge_newv[cak];
            // 4 faces
            Triangle t1; t1.v[0]=a; t1.v[1]=vab; t1.v[2]=vca; newfaces.push_back(t1);
            Triangle t2; t2.v[0]=b; t2.v[1]=vbc; t2.v[2]=vab; newfaces.push_back(t2);
            Triangle t3; t3.v[0]=c; t3.v[1]=vca; t3.v[2]=vbc; newfaces.push_back(t3);
            Triangle t4; t4.v[0]=vab; t4.v[1]=vbc; t4.v[2]=vca; newfaces.push_back(t4);
        }
        // finalize mesh
        mesh.vert = newverts;
        for(int i=0;i<n;++i) mesh.vert[i]=updated_old[i];
        mesh.faces.swap(newfaces);
    }
}

// ------------------- OBJ 输出 -------------------

bool save_obj(const string &path, const Mesh &m){
    ofstream out(path);
    if(!out.is_open()) return false;
    for(auto &v: m.vert) out<<"v "<<v.x<<" "<<v.y<<" "<<v.z<<"\n";
    for(auto &f: m.faces) out<<"f "<<f.v[0]+1<<" "<<f.v[1]+1<<" "<<f.v[2]+1<<"\n";
    return true;
}

// ------------------- OpenGL 简单可视化 -------------------

static const char *vertex_shader_src = R"glsl(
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

static const char *frag_shader_src = R"glsl(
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

GLuint compile_shader(GLenum type, const char *src){ GLuint s=glCreateShader(type); glShaderSource(s,1,&src,nullptr); glCompileShader(s); int ok; glGetShaderiv(s,GL_COMPILE_STATUS,&ok); if(!ok){ char buf[1024]; glGetShaderInfoLog(s,1024,nullptr,buf); cerr<<"Shader compile error:"<<buf<<"\n"; }
    return s;
}

struct GLMesh { GLuint vao=0, vbo=0, ebo=0; int elem=0; GLuint nbo=0; };

// 计算平滑法线（顶点相邻三角面法线累加后归一化）
static vector<Vec3> compute_vertex_normals(const Mesh& m){
    vector<Vec3> n(m.vert.size(), {0,0,0});
    for(const auto &f : m.faces){
        Vec3 p0=m.vert[f.v[0]], p1=m.vert[f.v[1]], p2=m.vert[f.v[2]];
        Vec3 e1{p1.x-p0.x, p1.y-p0.y, p1.z-p0.z};
        Vec3 e2{p2.x-p0.x, p2.y-p0.y, p2.z-p0.z};
        Vec3 fn{ e1.y*e2.z - e1.z*e2.y, e1.z*e2.x - e1.x*e2.z, e1.x*e2.y - e1.y*e2.x };
        // 累加未归一面法线，等价于按面积加权
        for(int k=0;k<3;++k){
            int vi=f.v[k];
            n[vi].x += fn.x; n[vi].y += fn.y; n[vi].z += fn.z;
        }
    }
    for(auto &v : n){
        double len = sqrt(v.x*v.x+v.y*v.y+v.z*v.z);
        if(len>1e-12){ v.x/=len; v.y/=len; v.z/=len; }
        else { v={0,1,0}; }
    }
    return n;
}

void upload_mesh_gl(const Mesh &m, GLMesh &g){
    vector<float> verts; verts.reserve(m.vert.size()*3);
    for(auto &v: m.vert){ verts.push_back((float)v.x); verts.push_back((float)v.y); verts.push_back((float)v.z); }

    vector<unsigned int> idx; idx.reserve(m.faces.size()*3);
    for(auto &f: m.faces){ idx.push_back(f.v[0]); idx.push_back(f.v[1]); idx.push_back(f.v[2]); }

    auto norms = compute_vertex_normals(m);
    vector<float> normals; normals.reserve(norms.size()*3);
    for(auto &n : norms){ normals.push_back((float)n.x); normals.push_back((float)n.y); normals.push_back((float)n.z); }

    if(g.vao==0) glGenVertexArrays(1,&g.vao);
    if(g.vbo==0) glGenBuffers(1,&g.vbo);
    if(g.ebo==0) glGenBuffers(1,&g.ebo);
    if(g.nbo==0) glGenBuffers(1,&g.nbo);

    glBindVertexArray(g.vao);

    glBindBuffer(GL_ARRAY_BUFFER,g.vbo);
    glBufferData(GL_ARRAY_BUFFER, verts.size()*sizeof(float), verts.data(), GL_STATIC_DRAW);
    glVertexAttribPointer(0,3,GL_FLOAT,GL_FALSE,3*sizeof(float),(void*)0);
    glEnableVertexAttribArray(0);

    glBindBuffer(GL_ARRAY_BUFFER,g.nbo);
    glBufferData(GL_ARRAY_BUFFER, normals.size()*sizeof(float), normals.data(), GL_STATIC_DRAW);
    glVertexAttribPointer(1,3,GL_FLOAT,GL_FALSE,3*sizeof(float),(void*)0);
    glEnableVertexAttribArray(1);

    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER,g.ebo);
    glBufferData(GL_ELEMENT_ARRAY_BUFFER, idx.size()*sizeof(unsigned int), idx.data(), GL_STATIC_DRAW);
    g.elem = (int)idx.size();

    glBindVertexArray(0);
}

// simple trackball
struct Cam {
    float yaw=0, pitch=0; float dist=2.5f; double lastX=0,lastY=0; bool dragging=false; bool left=false;
} cam;

void cursor_pos_cb(GLFWwindow* w, double x, double y){ if(cam.dragging){ double dx=x-cam.lastX, dy=y-cam.lastY; cam.yaw += (float)dx*0.5f; cam.pitch += (float)dy*0.5f; } cam.lastX=x; cam.lastY=y; }
void mouse_btn_cb(GLFWwindow* w, int b, int a, int mods){ if(b==GLFW_MOUSE_BUTTON_LEFT){ if(a==GLFW_PRESS){ cam.dragging=true; } else cam.dragging=false; } }
void scroll_cb(GLFWwindow* w, double x, double y){ cam.dist *= (float)pow(0.95, y); if(cam.dist<0.01f) cam.dist=0.01f; }

int main(){
    string mode; cout<<"输入模式(QEM或LOOP)：\t"; if(!(cin>>mode)) return 0; int param; if(mode=="QEM"||mode=="qem"||mode=="Qem"){ cout<<"输入参数(QEM百分比，0-100)：\t"; cin>>param; } else { cout<<"输入参数(LOOP细分次数，正整数)：\t"; cin>>param; }
    string path = "D:\\IDE\\Clion\\opengl\\cg\\exp5\\rbt.obj";
    cout<<"输入OBJ路径（回车使用默认: "<<path<<"）:\t"; string tmp; getline(cin,tmp); string line; getline(cin,line); if(line.size()>0) path=line;
    Mesh mesh;
    cout<<"读取文件: "<<path<<"\n";
    if(!load_obj(path, mesh)){ cerr<<"无法读取OBJ或文件格式不支持。\n"; return 0; }
    cout<<"读取 "<<mesh.vert.size()<<" 顶点, "<<mesh.faces.size()<<" 面\n";
    if(mode=="QEM"||mode=="qem"||mode=="Qem"){
        double keep = max(1,min(100,param));
        cout<<"开始QEM简化，保留 "<<keep<<"% 顶点...\n";
        qem_simplify(mesh, keep);
        cout<<"简化后: "<<mesh.vert.size()<<" 顶点, "<<mesh.faces.size()<<" 面\n";
        string outp = "simplified.obj"; save_obj(outp, mesh); cout<<"输出文件: "<<outp<<"\n";
    } else {
        int times = max(0,param);
        cout<<"开始Loop细分, 次数="<<times<<" ...\n";
        loop_subdivide(mesh, times);
        cout<<"细分后: "<<mesh.vert.size()<<" 顶点, "<<mesh.faces.size()<<" 面\n";
        string outp = "subdivided.obj"; save_obj(outp, mesh); cout<<"输出文件: "<<outp<<"\n";
    }

    // 初始化 GLFW + GLAD
    if(!glfwInit()){ cerr<<"GLFW init failed\n"; return 0; }
    glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR,3); glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR,3); glfwWindowHint(GLFW_OPENGL_PROFILE, GLFW_OPENGL_CORE_PROFILE);
    GLFWwindow* window = glfwCreateWindow(1280,720,"Mesh Viewer", NULL, NULL); if(!window){ cerr<<"无法创建窗口\n"; glfwTerminate(); return 0; }
    glfwMakeContextCurrent(window);
    if(!gladLoadGLLoader((GLADloadproc)glfwGetProcAddress)){ cerr<<"glad init failed\n"; return 0; }
    glfwSetCursorPosCallback(window, cursor_pos_cb); glfwSetMouseButtonCallback(window, mouse_btn_cb); glfwSetScrollCallback(window, scroll_cb);
    GLuint vs = compile_shader(GL_VERTEX_SHADER, vertex_shader_src); GLuint fs = compile_shader(GL_FRAGMENT_SHADER, frag_shader_src);
    GLuint prog = glCreateProgram(); glAttachShader(prog, vs); glAttachShader(prog, fs); glLinkProgram(prog);
    int ok; glGetProgramiv(prog, GL_LINK_STATUS, &ok); if(!ok){ char buf[1024]; glGetProgramInfoLog(prog,1024,nullptr,buf); cerr<<"Link error:"<<buf<<"\n"; }

    // 确保两面都会被绘制
    glDisable(GL_CULL_FACE);

    GLMesh glmesh; upload_mesh_gl(mesh, glmesh);
    bool wire=false; bool show_faces=true;
    int shadeMode = 0; // 0: smooth, 1: flat
    // 删除：调色板与按键 C 切换

    while(!glfwWindowShouldClose(window)){
        if(glfwGetKey(window, GLFW_KEY_Q)==GLFW_PRESS) cam.dist*=0.995f;
        if(glfwGetKey(window, GLFW_KEY_W)==GLFW_PRESS) cam.dist*=1.005f;
        if(glfwGetKey(window, GLFW_KEY_E)==GLFW_PRESS){ wire = !wire; show_faces = !show_faces; std::this_thread::sleep_for(std::chrono::milliseconds(200)); }
        if(glfwGetKey(window, GLFW_KEY_F)==GLFW_PRESS){ shadeMode = 1 - shadeMode; std::this_thread::sleep_for(std::chrono::milliseconds(200)); }
        int width, height; glfwGetFramebufferSize(window, &width, &height); glViewport(0,0,width,height);
        // 背景置黑
        glClearColor(0.0f, 0.0f, 0.0f, 1.0f);
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
        glEnable(GL_DEPTH_TEST);
        glUseProgram(prog);

        // compute MVP with auto-scale to fit bbox
        float aspect = width>0? (float)width/height:1.0f;
        glm::mat4 proj = glm::perspective(glm::radians(45.0f), aspect, 0.01f, 100.0f);
        glm::mat4 view = glm::translate(glm::mat4(1.0f), glm::vec3(0,0,-cam.dist));
        view = glm::rotate(view, glm::radians(cam.pitch), glm::vec3(1,0,0));
        view = glm::rotate(view, glm::radians(cam.yaw), glm::vec3(0,1,0));

        // bbox center and scale to normalize size
        Vec3 minv{1e9,1e9,1e9}, maxv{-1e9,-1e9,-1e9};
        for(auto &v: mesh.vert){ minv.x=min(minv.x,v.x); minv.y=min(minv.y,v.y); minv.z=min(minv.z,v.z); maxv.x=max(maxv.x,v.x); maxv.y=max(maxv.y,v.y); maxv.z=max(maxv.z,v.z); }
        Vec3 center{ (minv.x+maxv.x)/2.0, (minv.y+maxv.y)/2.0, (minv.z+maxv.z)/2.0 };
        double extentX = maxv.x - minv.x, extentY = maxv.y - minv.y, extentZ = maxv.z - minv.z;
        double maxExtent = max(extentX, max(extentY, extentZ));
        float scale = (float)(maxExtent>1e-12 ? (2.0 / maxExtent) : 1.0); // 归一化到约[-1,1]

        glm::mat4 T = glm::translate(glm::mat4(1.0f), glm::vec3(-center.x, -center.y, -center.z));
        glm::mat4 S = glm::scale(glm::mat4(1.0f), glm::vec3(scale, scale, scale));
        glm::mat4 model = S * T;

        glm::mat4 MVP = proj * view * model;
        glm::mat3 N = glm::inverseTranspose(glm::mat3(model));

        // uniforms
        GLint locMVP = glGetUniformLocation(prog, "MVP");
        GLint locM   = glGetUniformLocation(prog, "M");
        GLint locN   = glGetUniformLocation(prog, "N");
        glUniformMatrix4fv(locMVP,1,GL_FALSE,&MVP[0][0]);
        glUniformMatrix4fv(locM,  1,GL_FALSE,&model[0][0]);
        glUniformMatrix3fv(locN,  1,GL_FALSE,&N[0][0]);

        // light/view
        glm::mat4 invV = glm::inverse(view);
        glm::vec3 camWorld = glm::vec3(invV * glm::vec4(0,0,0,1));
        GLint locLd = glGetUniformLocation(prog, "uLightDir");
        GLint locVp = glGetUniformLocation(prog, "uViewPos");
        GLint locCol= glGetUniformLocation(prog, "uColor");
        GLint locSh = glGetUniformLocation(prog, "uShading");
        GLint locLC = glGetUniformLocation(prog, "uLightColor");
        GLint locAm = glGetUniformLocation(prog, "uAmbient");

        glm::vec3 lightDir = glm::normalize(glm::vec3(0.3f, 0.8f, 0.6f));
        glUniform3fv(locLd,1,&lightDir[0]);
        glUniform3fv(locVp,1,&camWorld[0]);

        // 固定为灰白色
        glm::vec3 baseColor(0.92f, 0.92f, 0.92f);
        glUniform3fv(locCol,1,&baseColor[0]);
        glm::vec3 lightColor(1.0f, 1.0f, 1.0f);
        glUniform3fv(locLC,1,&lightColor[0]);
        glUniform1f(locAm, 0.35f);
        glUniform1i(locSh, shadeMode);

        glBindVertexArray(glmesh.vao);
        if(wire) glPolygonMode(GL_FRONT_AND_BACK, GL_LINE); else glPolygonMode(GL_FRONT_AND_BACK, GL_FILL);
        glDrawElements(GL_TRIANGLES, glmesh.elem, GL_UNSIGNED_INT, 0);
        glBindVertexArray(0);
        glfwSwapBuffers(window); glfwPollEvents();
    }
    glfwTerminate();
    return 0;
}
