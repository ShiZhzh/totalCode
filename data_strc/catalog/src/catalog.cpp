#include"catalog.h"

CatalogTree::CatalogTree() {
    root = new TreeNode();
    root->file_name = "root";
    root->depth = 0;
    root->is_file = false;
    root->size = 0;
    root->size_f = 0;
    now = root;
}
void CatalogTree::clear() {
    auto t = now->child;
    while (t != nullptr) {
        delete_children(t);
        t = t->brother;
    }
    now->child = nullptr;
    now->size = 0;
    now->size_f = 0;
}

void CatalogTree::clear_tree() {
    delete_children(root);
    root->child = nullptr;
    root->size = 0;
    root->size_f = 0;
    now = root;
}

void CatalogTree::delete_children(TreeNode *node) {
    //删除的是文件
    if (node->is_file) {
        //删除的是第一个孩子
        if (auto ptr = node->parent->child; node == ptr) {
            node->parent->child = node->brother;
        }
        //删除的是非第一个孩子, 则将其前一个孩子的brother指向其后一个孩子
        else {
            while (ptr->brother != node) {
                ptr = ptr->brother;
            }
            ptr->brother = node->brother;
        }
        while (node != nullptr) {
            node->size--;
            node = node->parent;
        }
        delete node;
    }
    //删除的是目录
    else {
        //如果没有孩子, 直接删除
        if (node->child == nullptr) {
            //根节点
            if (node == root) return;
            //处理父节点
            if (node->parent->child == node) {
                node->parent->child = node->brother;
            }
            else {
                auto t = node->parent->child;
                while (t->brother != node) {
                    t = t->brother;
                }
                t->brother = node->brother;
            }
            while (node != nullptr) {
                node->size_f--;
                node = node->parent;
            }
            delete node;
        }
        //有孩子, 递归删除
        else {
            while (node->child != nullptr) {
                auto file_ptr = node->child;
                while (file_ptr -> brother != nullptr) {
                    file_ptr = file_ptr->brother;
                }
                delete_children(file_ptr);
            }
            delete_children(node);
        }
    }
}

TreeNode* CatalogTree::mkdir(const string& name, TreeNode *node) {
    //不能产生相同的目录
    const TreeNode* temp = node->child;
    while (temp != nullptr) {
        if (temp->file_name == name) {
            throw illegalParameterValue("已存在同名目录");
        }
        temp = temp->brother;
    }

    auto *newNode = new TreeNode();
    newNode->file_name = name;
    newNode->parent = node;
    newNode->depth = node->depth + 1;
    newNode->is_file = false; //创建的是目录
    newNode ->size = 0;
    newNode->size_f = 0;
    if (node->child == nullptr) {
        node->child = newNode;
    }
    else {
        auto temp_node = node->child;
        while (temp_node->brother != nullptr) {
            temp_node = temp_node->brother;
        }
        temp_node->brother = newNode;
    }
    while (node != nullptr) {
        node->size_f++;
        node = node->parent;
    }
    return newNode;
}

TreeNode * CatalogTree::mkfile(const string& name, TreeNode *node) {
    //不能产生相同的文件
    const TreeNode* temp = node->child;
    while (temp != nullptr) {
        if (temp->file_name == name) {
            throw illegalParameterValue("已存在同名文件");
        }
        temp = temp->brother;
    }

    auto *newNode = new TreeNode();
    newNode->file_name = name;
    newNode->parent = node;
    newNode->depth = node->depth + 1;
    newNode->is_file = true;
    newNode ->size = 0;
    //空目录
    if (node->child == nullptr) {
        node->child = newNode;
    }
    //非空目录
    else {
        auto temp_node = node->child;
        while (temp_node->brother != nullptr) {
            temp_node = temp_node->brother;
        }
        temp_node->brother = newNode;
    }
    //向上更新孩子数目
    while (node != nullptr) {
        node->size++;
        node = node->parent;
    }
    return newNode;
}

void CatalogTree::list(ostream &out) const {
    auto node = now ->child;
    vector<string> file, dir;
    while (node != nullptr) {
        string temp = node->file_name;
        if (node -> is_file) {
            temp += "*";
            file.push_back(temp);
        }
        else {
            dir.push_back(temp);
        }
        node = node->brother;
    }
    ranges::sort(file);
    ranges::sort(dir);
    for (const auto & it : file) {
       out << it << endl;
    }
    for (const auto & it : dir) {
        out << it << endl;
    }
}

void CatalogTree::delete_single(const string& str) {
    TreeNode* ptr = now->child;
    while (ptr != nullptr) {
        if (ptr->file_name == str) {
            delete_children(ptr);
            return;
        }
        ptr = ptr->brother;
    }
}

void CatalogTree::cd(ostream &out) {
    get_path(now, out, now);
}

void CatalogTree::get_path(const TreeNode *node, ostream &outfile, TreeNode* origin) {
    if (node == root) {
        outfile << "/";
        return;
    }
    get_path(node->parent, outfile, origin);
    outfile << node->file_name;
    if (node != origin) {
        outfile << "/";
    }
}

void CatalogTree::cd_path(string str) {
    if (str == "/") {
        now = root;
        return;
    }
    //绝对路径
    if (str[0] == '/') {
        now = root;
        str = str.substr(1); //去掉第一个字符
        stringstream ss(str);
        string temp;
        auto np = now->child;
        auto pre = np;
        while (getline(ss, temp, '/')) { //按照'/'分割字符串
            bool flag = false;
            while (np != nullptr) {
                if (np->file_name == temp) {
                    pre = np;
                    np = np->child;
                    flag = true;
                    break;
                }
                np = np->brother;
            }
            if (flag == false) {
                throw illegalParameterValue("不存在路径");
            }
        }
        now = pre;
    }
    //相对路径
    else {
        auto np = now->child;
        bool flag = false;
        while (np != nullptr) {
            if (np->file_name == str&&!np->is_file) {
                flag = true;
                break;
            }
            np = np->brother;
        }
        if (flag == false) {
            throw illegalParameterValue("不存在路径");
        }
        now = np;
    }
}

void CatalogTree::cd_father() {
    if (now != root) {
        now = now->parent;
    }
    else {
        throw illegalParameterValue("已到达根目录");
    }
}

/**
 * 向打印目录树到流
 * @param node 当前处理的节点
 * @param depth 当前层数，为了处理文件前的缩进
 * @param outfile 输出流
 */
void CatalogTree::tree_to_stream(const TreeNode* node, const int depth, ostream &outfile) {
    if (node == nullptr) {
        return;
    }
    for (int i = 0; i < depth; i++) {
        outfile << dashes;
    }
    outfile << node->file_name;
    if (node->is_file) {
        outfile << ".f";
        outfile<< endl;
    }
    else {
        outfile << ".d" ;
        if (node == now) {
            outfile << "*";
        }
        outfile << endl;
        auto t = node->child;
        while (t != nullptr) {
            tree_to_stream(t, depth + 1, outfile);
            t = t->brother;
        }
    }
}

void CatalogTree::file_to_tree(istream &infile) {
    string temp;
    int now_dep = 0;
    TreeNode* last_dir = root;
    now = root;

    while (getline(infile, temp)) {
        int depth = 0;
        while (temp.substr(depth, dashes.size()) == dashes) {
            depth += static_cast<int>(dashes.size());
        }

        // 处理节点内容
        string content = temp.substr(depth);
        if (content == "root.d" || content == "root.d*") {
            continue; // 跳过 root 节点本身
        }

        const int level = depth / static_cast<int>(dashes.size());

        bool set_now = false;//是否还原为“当前节点”
        if (content.back() == '*') {
            set_now = true;
            content.pop_back();
        }
        //处理文件类型
        const char type = content.back(); // 'f' 或 'd'
        content.pop_back();         // 去掉 'f' 或 'd'
        if (!content.empty() && content.back() == '.') content.pop_back();

        string name = content;
        //判断是否退回上一层
        if (level > now_dep) {
            now = last_dir;
        } else if (level < now_dep) {
            for (int i = 0; i < now_dep - level; ++i) {
                cd_father();
            }
        }

        TreeNode* created = nullptr;
        if (type == 'f') {
            created = mkfile(name, now);
        } else if (type == 'd') {
            created = mkdir(name, now);
            last_dir = created;
        }

        if (set_now && created != nullptr) {
            now = created;
        }

        now_dep = level;
    }
}

void CatalogTree::save(const string& filename) {
    ofstream of("../store/"+filename, ios::trunc);
    tree_to_stream(root, 0, of);
    of.close();
}

void CatalogTree::load(const string& filename) {
    ifstream in(filename, ios::in);
    file_to_tree(in);
    in.close();
}

pair<int,int> CatalogTree::size() const {
    return make_pair(now->size_f, now->size);
}

void CatalogTree::print(const TreeNode* D, const int Depth, ostream& out) {
    tree_to_stream(D, Depth, out);
}

void CatalogTree::rename(const string& path, const string& new_name) {
    TreeNode* old_now = now;
    try {
        cd_path(path);
    } catch (illegalParameterValue&e) {
        throw illegalParameterValue(e.what());
    }

    // 检查重命名后是否存在重名
    const TreeNode* p = now->parent->child;
    while (p) {
        if (p->file_name == new_name && p != now) {
            now = old_now;
            throw illegalParameterValue("目标名称已存在");
        }
        p = p->brother;
    }

    now->file_name = new_name;
    now = old_now;
}

void CatalogTree::rename_here(const string& name, const string& new_name) const {
    TreeNode*temp=now->child;
    while (temp) {
        if (temp->file_name == new_name) {
            throw illegalParameterValue("新名字被占用");
        }
        temp = temp->brother;
    }
    temp=now->child;
    bool exists = false;
    while (temp) {
        if (temp->file_name == name) {
            temp->file_name = new_name;
            exists = true;
            break;
        }
        temp = temp->brother;
    }
    if (!exists) {
        throw illegalParameterValue("不存在"+name);
    }
}

void CatalogTree::merge(const string& file1, const string& file2) {
    CatalogTree t1, t2;
    t1.load(file1);
    t2.load(file2);
    // 清空当前目录树，准备接收合并结果
    clear_tree();
    // 合并函数（跳过 root 本身，只合并其子项）
    function<void(TreeNode*, TreeNode*)> merge_nodes = [&](TreeNode* dst, const TreeNode* src) {
        TreeNode* s = src->child;
        while (s) {
            // 检查是否在 dst->child 中存在同名节点
            TreeNode* d = dst->child;
            TreeNode* matched = nullptr;
            while (d) {
                if (d->file_name == s->file_name) {
                    matched = d;
                    break;
                }
                d = d->brother;
            }
            if (matched) {//存在同名
                // 同名同类型：若为目录则递归合并，否则跳过
                if (matched->is_file != s->is_file) {
                    throw illegalParameterValue("合并冲突：存在同名但不同类型的项：" + s->file_name);
                }
                if (!matched->is_file) {
                    merge_nodes(matched, s); // 合并同名目录
                }
                // 同名文件：跳过
            } else {
                // 复制新节点并接到 dst->child 列表末尾
                auto* copy = new TreeNode(*s);
                copy->parent = dst;
                copy->child = nullptr;
                copy->brother = nullptr;
                if (!dst->child) {
                    dst->child = copy;
                } else {
                    TreeNode* temp = dst->child;
                    while (temp->brother) temp = temp->brother;
                    temp->brother = copy;
                }
                // 更新统计
                if (copy->is_file) {
                    for (TreeNode* t = dst; t; t = t->parent) t->size++;
                } else {
                    for (TreeNode* t = dst; t; t = t->parent) t->size_f++;
                    merge_nodes(copy, s); // 合并子目录
                }
            }
            s = s->brother;
        }
    };

    // 合并两个虚拟根节点的子项
    merge_nodes(root, t1.root);
    merge_nodes(root, t2.root);

    now = root;
}

void CatalogTree::copy(const string& path1, const string& path2) {
    TreeNode* old_now = now;
    cd_path(path1);
    TreeNode* src = now;//path1的节点
    now = old_now;
    cd_path(path2);
    TreeNode* dst = now;//path2的节点
    now = old_now;
    // 检查是否存在同名节点
    const TreeNode* temp = dst->child;
    while (temp) {
        if (temp->file_name == src->file_name && temp->is_file == src->is_file) {
            throw illegalParameterValue("目标目录下已存在同名文件");
        }
        temp = temp->brother;
    }
    //复制from节点到to节点的孩子节点
    function<void(TreeNode*, TreeNode*)> copy_node = [&](const TreeNode* from, TreeNode* to) {
        auto* new_node = new TreeNode(*from);
        new_node->child = nullptr;
        new_node->brother = nullptr;
        new_node->parent = to;
        // 插入到兄弟链表末尾
        if (to->child == nullptr) {
            to->child = new_node;
        } else {
            TreeNode* temp_ = to->child;
            while (temp_->brother) temp_ = temp_->brother;
            temp_->brother = new_node;
        }
        if (new_node->is_file) {
            for (TreeNode* t = to; t != nullptr; t = t->parent) t->size++;
        } else {
            for (TreeNode* t = to; t != nullptr; t = t->parent) t->size_f++;
            TreeNode* child = from->child;
            while (child) {
                copy_node(child, new_node);//递归复制
                child = child->brother;
            }
        }
    };

    copy_node(src, dst);
}

void CatalogTree::move(const string& path1, const string& path2) {
    TreeNode* old_now = now;
    cd_path(path1);
    TreeNode* src = now;//path1节点
    TreeNode* src_parent = src->parent;
    now = old_now;
    cd_path(path2);
    TreeNode* dst = now;//path2节点
    now = old_now;
    // 检查是否存在同名节点
    const TreeNode* temp = dst->child;
    while (temp) {
        if (temp->file_name == src->file_name && temp->is_file == src->is_file) {
            throw illegalParameterValue("目标目录下已存在同名文件");
        }
        temp = temp->brother;
    }
    // 从原父节点的孩子链表中移除 src
    if (src_parent->child == src) {
        src_parent->child = src->brother;
    } else {
        TreeNode* prev = src_parent->child;
        while (prev && prev->brother != src) {
            prev = prev->brother;
        }
        if (prev) {
            prev->brother = src->brother;
        }
    }
    // 更新父节点指针
    src->parent = dst;
    src->brother = nullptr;
    // 插入到目标目录的末尾
    if (dst->child == nullptr) {
        dst->child = src;
    } else {
        TreeNode* temp_ = dst->child;
        while (temp_->brother) temp_ = temp_->brother;
        temp_->brother = src;
    }
    // 更新计数（先减去原来路径的）
    TreeNode* t = src_parent;
    if (src->is_file) {
        while (t) {
            t->size--;
            t = t->parent;
        }
    } else {
        while (t) {
            t->size_f--;
            t = t->parent;
        }
    }
    // 再加到新路径
    t = dst;
    if (src->is_file) {
        while (t) {
            t->size++;
            t = t->parent;
        }
    } else {
        while (t) {
            t->size_f++;
            t = t->parent;
        }
    }
}

void CatalogTree::find(const string& name) {
    TreeNode* old_now = now;
    //dfs搜索
    function<void(TreeNode*)> dfs = [&](TreeNode* node) {
        if (node->file_name == name) {
            get_path(node, cout, node);
            cout << endl;
        }
        if (!node->is_file) {
            TreeNode* t = node->child;
            while (t) {
                dfs(t);
                t = t->brother;
            }
        }
    };
    dfs(root);
    now = old_now;
}
