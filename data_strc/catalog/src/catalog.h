#ifndef CATALOG_H
#define CATALOG_H
#include <bits/stdc++.h>
#include"../tool/error.h"
using namespace std;
inline string dashes ="|"+string(8, '-');
class TreeNode {
public:
    TreeNode *parent;//父指针
    TreeNode *child;//第一个儿子指针
    TreeNode *brother;//兄弟指针
    bool is_file;//true表示文件，false表示目录
    string file_name;//用字符串存储树节点对应的文件或目录的名字
    int depth;//当前节点的深度
    int size;//当前节点的子文件数目
    int size_f;
    TreeNode() {
        parent = nullptr;
        child = nullptr;
        brother = nullptr;
        is_file = false;
        file_name.clear();
        depth = 0;
        size = 0;
        size_f = 0;
    }
};

class CatalogTree {
public:
    TreeNode * root;
    TreeNode * now;//树节点指针，指向树中当前访问位置的树节点

    CatalogTree();//构造函数
    ~CatalogTree() {//析构函数
        delete_children(root);//删除树的根节点及其n辈孩子节点
    };
    void clear() ;
    void clear_tree() ;//清空整个目录树
    void delete_children(TreeNode* node);//删除树的根节点及其n辈孩子节点
    void get_path(const TreeNode* node, ostream& outfile, TreeNode* origin);//找到路径
    static TreeNode* mkdir(const string& name, TreeNode* node);//在对应t位置创建对应名字的目录
    static TreeNode* mkfile(const string& name, TreeNode* node);//在对应t位置创建对应名字的文件
    void list(ostream& out) const;//列出当前目录下的文件
    void delete_single(const string& str);//删除某文件或目录（通过给出相对路径/绝对路径）
    void cd(ostream& out);//打印当前目录的绝对路径
    void cd_path(string str);//跳转到指定路径
    void cd_father();//跳转到父路径
    void tree_to_stream(const TreeNode* node, int depth, ostream &outfile);//向文件打印出目录结构
    void file_to_tree(istream &infile);//从文件读取目录结构
    void save(const string& filename);//将目录结构保存至文件
    void load(const string& filename);//将目录结构从文件载入
    [[nodiscard]] pair<int,int> size() const;//返回当前目录下的文件数目
    void print(const TreeNode* D, int Depth, ostream& out) ;//显示当前目录的树形结构
    void rename(const string& path, const string& new_name);//重命名路径str下的文件为name
    void rename_here(const string& name, const string& new_name) const;//重命名当前目录下名为str的文件为name
    void merge(const string& file1,const string& file2);//合并两个文件的目录树
    void copy(const string& path1, const string& path2);//合并两个路径的目录树
    void move(const string& path1, const string& path2);//合并两个路径的目录树
    void find(const string& name);//查找文件str的路径
};
#endif //CATALOG_H
