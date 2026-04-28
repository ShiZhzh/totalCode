#include "suffix_tree.h"
using namespace std;
// 构造函数，初始化根节点和活动点
SuffixTree::SuffixTree() {
    root->init("");
    activeNode->init(root, nullptr, 0);
}
// 析构函数，释放所有分配的内存
SuffixTree::~SuffixTree() {
    clear();
}
// 清理树结构，释放所有节点
void SuffixTree::clear() {
    // 删除树结构，但保留根节点作为新树的起点
    if (root != nullptr) {
        // 只删除子节点，保留根节点
        const SuffixNode* child = root->child;
        while (child != nullptr) {
            const SuffixNode* next = child->brother;
            deleteNode(child);
            child = next;
        }
        //重置根节点而不是删除
        root->child = nullptr;root->brother = nullptr;root->suffixLink = nullptr;
        root->str = ""; root->flag = -1;
    }
    // 重置活动点指向根节点
    if (activeNode != nullptr) {
        activeNode->node = root;activeNode->edge = nullptr;activeNode->length = 0;
    }
    // 重置其他状态
    leafCnt = 0;
    remainder = 0;
}
// 递归删除节点及其所有子节点
void SuffixTree::deleteNode(const SuffixNode* node) {
    if (node == nullptr) return;
    // 递归删除所有子节点
    const SuffixNode* child = node->child;
    while (child != nullptr) {
        const SuffixNode* next = child->brother;  // 保存下一个兄弟节点
        deleteNode(child);
        child = next;
    }
    // 删除当前节点
    delete node;
}
// 构建后缀树主流程（Ukkonen算法）
/*
规则 1 （不插入，延伸现有边）
如果活动点当前能沿已有边匹配到下一个字符，就只把活动长度 active.length++，不做任何插入。

规则 2 （在节点处插入新叶）
如果活动点位于某个节点（active.edge==nullptr），且该节点没有以当前字符开头的出边，就直接从该节点挂出一条新叶边。

规则 3 （分裂边并插入内部节点＋叶）
如果活动点在某条边的中间（active.edge!=nullptr && active.length<edge.str.length()），且边上下一个字符不匹配，
就在该位置把边分裂出一个新内部节点，然后从这个内部节点挂出一条新叶边。
*/
void SuffixTree::create(const string& text) {
    // 清理旧的树结构
    clear();
    int pos = 0;
    treeString = text;
    int operationCount = 0; // 操作计数变量

    // 处理每个字符，构建后缀树
    while (pos < text.length()) {
        const int curPos = pos++;
        operationCount++; // 每次处理字符计数
        // 尝试在当前活动点找到匹配该字符的边
        if (const char ch = text[curPos]; find(ch)) {
            remainder++; // 找到匹配，插入延迟，待处理后缀数量增加
            operationCount++; // 匹配操作计数
            continue;    // 继续处理下一个字符
        }
        // 未找到匹配，需要根据当前状态进行分裂或插入操作

        // 情况1: 活动点没有边但有待处理后缀（活动点到了一个内部节点）
        if (!activeNode->edge && remainder != 0) {
            SuffixNode* child = activeNode->node->child;
            SuffixNode* splitNode = activeNode->node;
            // 创建新叶子节点
            auto* newLeaf = new SuffixNode();
            string suffix = text.substr(curPos, text.length() - curPos);
            newLeaf->init(suffix);
            newLeaf->flag = leafCnt++;
            // 将新叶子添加为兄弟节点
            while (child->brother != nullptr) {
                child = child->brother;
            }
            child->brother = newLeaf;
            // 沿着后缀链接向下跳转活动点（规则1）
            followSuffixLink();
            // 递归处理其余待插入的后缀
            splitSuffix(text, curPos, splitNode);
            continue;
        }
        
        // 情况2: 没有待处理的后缀（直接在当前活动点添加新边）
        if (remainder == 0) {
            // 创建新叶子节点
            auto* newLeaf = new SuffixNode();
            string suffix = text.substr(curPos, text.length() - curPos);
            newLeaf->init(suffix);
            newLeaf->flag = leafCnt++;
            
            // 添加为子节点或兄弟节点
            if (SuffixNode* child = activeNode->node->child; child == nullptr) {
                activeNode->node->child = newLeaf;
            } else {
                // 找到最后一个兄弟并添加
                while (child->brother != nullptr) {
                    child = child->brother;
                }
                child->brother = newLeaf;
            }
        }

        // 情况3: 有活动边且有待处理后缀（需要分裂边）
        else {
            SuffixNode* splitNode = activeNode->edge;
            // 分裂活动边，创建中间节点
            auto* splitChild = new SuffixNode();
            string remain = splitNode->str.substr(activeNode->length, splitNode->str.length() - activeNode->length);
            splitChild->init(remain);
            splitChild->flag = splitNode->flag;
            splitNode->flag = -1; // 标记为内部节点
            // 继承原节点的子节点和后缀链接
            splitChild->child = splitNode->child;
            splitChild->suffixLink = splitNode->suffixLink;
            // 更新原节点信息
            splitNode->child = splitChild;
            splitNode->suffixLink = nullptr;

            // 创建新的叶子节点
            auto* newLeaf = new SuffixNode();
            string suffix = text.substr(curPos, text.length() - curPos);
            newLeaf->init(suffix);
            newLeaf->flag = leafCnt++;
            // 添加新叶子为兄弟节点
            splitNode->child->brother = newLeaf;

            // 更新分裂节点的字符串
            splitNode->str = splitNode->str.substr(0, activeNode->length);
            // 沿着后缀链接向下跳转活动点（规则1）
            followSuffixLink();
            // 递归处理其余待插入的后缀
            splitSuffix(text, curPos, splitNode);
        }
    }

    cout << "构建后缀树的操作计数 (线性复杂度): " << operationCount << endl;
}
// 递归处理剩余待插入的后缀，即reminder个欠下的后缀
void SuffixTree::splitSuffix(const string& text, const int curPos, SuffixNode* prefixNode) {
    // 计算当前处理的后缀起始位置
    const int start = curPos - remainder + 1;
    const int nodeStrLen = static_cast<int>(activeNode->node->str.length());
    const int edgeLen = activeNode->length;
    const int searchStart = nodeStrLen + edgeLen + start; // 跳过已处理字符的起始位置
    // 处理每个剩余的后缀
    for (int idx = searchStart; idx <= curPos; idx++) {
        // 尝试在当前活动点找到匹配该字符的边
        if (const char ch = text[idx]; find(ch)) continue;
        SuffixNode* splitNode = nullptr;
        // 情况1: 活动点在节点上（没有活动边）
        if (activeNode->edge == nullptr) {
            // 直接创建并插入新叶子
            auto* newLeaf = new SuffixNode();
            string suffix = text.substr(idx, text.length() - idx);
            newLeaf->init(suffix);
            newLeaf->flag = leafCnt++;
            
            // 添加为子节点或兄弟节点
            if (SuffixNode* child = activeNode->node->child; child == nullptr) {
                activeNode->node->child = newLeaf;
            } else {
                // 找到最后一个兄弟并添加
                while (child->brother != nullptr) {
                    child = child->brother;
                }
                child->brother = newLeaf;
            }
        }
        else {
            // 情况2: 活动点在边上，需要分裂边
            splitNode = activeNode->edge;
            
            // 分裂活动边，创建中间节点
            auto* splitChild = new SuffixNode();
            string remain = splitNode->str.substr(activeNode->length, splitNode->str.length() - activeNode->length);
            splitChild->init(remain);
            splitChild->flag = splitNode->flag;
            splitNode->flag = -1; // 标记为内部节点
            
            // 继承原节点的子节点和后缀链接
            splitChild->child = splitNode->child;
            splitChild->suffixLink = splitNode->suffixLink;
            
            // 更新原节点信息
            splitNode->child = splitChild;
            splitNode->suffixLink = nullptr;
            
            // 创建新的叶子节点
            auto* newLeaf = new SuffixNode();
            string suffix = text.substr(idx, text.length() - idx);
            newLeaf->init(suffix);
            newLeaf->flag = leafCnt++;
            
            // 添加新叶子为兄弟节点
            splitNode->child->brother = newLeaf;
            
            // 更新分裂节点的字符串
            splitNode->str = splitNode->str.substr(0, activeNode->length);
            
            // 设置后缀链接（规则2：任何因为分裂而创建的内部节点都与下一个因分裂创建的内部节点连接）
            prefixNode->suffixLink = splitNode;
        }

        // 已处理一个后缀
        remainder--;
        
        // 沿着后缀链接向下跳转活动点（规则1）
        followSuffixLink();
        
        // 递归处理剩余后缀
        if (remainder > 0) {
            splitSuffix(text, curPos, splitNode);
        }
    }
}
// 辅助方法：沿着后缀链接向下跳转活动点
void SuffixTree::followSuffixLink() const {
    // 如果当前节点已经是根节点，则保持活动点不变
    if (root == activeNode->node) {
        //不用处理
    } 
    // 如果当前节点没有后缀链接，则跳回根节点
    else if (activeNode->node->suffixLink == nullptr) {
        activeNode->node = root;
    } 
    // 否则跳转到其后缀链接指向的节点
    else {
        activeNode->node = activeNode->node->suffixLink;
    }
    // 重置活动边和匹配长度
    activeNode->edge = nullptr;
    activeNode->length = 0;
}
// 在当前活动点查找字符ch，维护活动点三元组
bool SuffixTree::find(const char ch) const {
    const SuffixNode* node = activeNode->node;
    SuffixNode* edge = activeNode->edge;
    bool exists = false;
    // 如果目前没有活动边，则在子节点中按首字符查找
    if (edge == nullptr) {
        SuffixNode* child = node->child;
        while (child != nullptr) {
            if (child->str[0] == ch) {
                activeNode->edge = child;
                activeNode->length++;
                exists = true;
                break;
            }
            child = child->brother;
        }
    }
    // 如果在活动边内部，看看是不是匹配下一个字符
    else if (activeNode->length != edge->str.length() &&
             edge->str[activeNode->length] == ch) {
        activeNode->length++;
        exists = true;
    }
    // 如果已匹配完整条边，则将活动点提升到该边的终点节点，再从该节点匹配
    //此时原来的活动点成为了普通内部节点
    else if (activeNode->length == edge->str.length()) {
        activeNode->node = edge;
        activeNode->edge = nullptr;
        activeNode->length = 0;
        SuffixNode* child = edge->child;
        while (child != nullptr) {
            // 定位ch
            if (child->str[0] == ch) {
                activeNode->edge = child;
                activeNode->length++;
                exists = true;
                break;
            }
            child = child->brother;
        }
    }
    return exists;
}
// 查询pattern是否为子串
bool SuffixTree::search(const string& pattern) const {
    int idx = 0;
    const SuffixNode* node = root;
    for (int i = 0; i < pattern.length(); i++) {
        if (node->str.length() < idx + 1) {
            idx = 0;
            node = node->child;
            while (node != nullptr) {
                if (node->str[idx] == pattern[i]) {//存在
                    idx++;
                    break;
                }
                node = node->brother;//继续找
            }
            if (node == nullptr) return false;
        } else if (node->str[idx] == pattern[i]) {
            idx++;
        } else {
            // 当前字符与树中路径不匹配，说明pattern不存在
            return false;
        }
    }
    return true;
}
// 统计pattern在树中出现次数
int SuffixTree::count(const string& pattern) const {
    int idx = 0;//在 node->str 中的偏移位置
    int cnt = 0;
    const SuffixNode* node = root;
    const SuffixNode* matched = nullptr;
    //先找到一个匹配的
    for (int i = 0; i < pattern.length(); i++) {
        if (node->str.length() < idx + 1) {
            idx = 0;
            node = node->child;
            while (node != nullptr) {
                if (node->str[idx] == pattern[i]) {
                    matched = node;
                    idx++;
                    break;
                }
                node = node->brother;
            }
            if (node == nullptr) return -1;
        } else if (node->str[idx] == pattern[i]) {
            matched = node;
            idx++;
        } else {
            return -1;
        }
    }
    if (matched!=nullptr&&matched->child == nullptr)
        return ++cnt;
    return countLeaves(matched);
}
// 统计某节点下的叶子数（dfs）
int SuffixTree::countLeaves(const SuffixNode* node) {
    int leaves = 0;
    const SuffixNode* child = node->child;
    while (child != nullptr) {
        if (child->child == nullptr) {
            leaves++;
        } else {
            leaves += countLeaves(child);
        }
        child = child->brother;
    }
    return leaves;
}
// 打印整棵后缀树（调用节点打印）
void SuffixTree::print() const {
    cout << "[root]" << endl;
    const SuffixNode* child = root->child;
    while (child != nullptr) {
        cout << DASH;
        child->print(TAB);
        child = child->brother;
    }
    cout << endl;
}
// 查找最长重复子串（dfs）
string SuffixTree::maxRepeat(const SuffixNode* node) {
    if (node->child == nullptr) return "";
    const SuffixNode* child = node->child;
    int maxLen = 0;
    string maxStr;
    while (child != nullptr) {
        if (string sub = maxRepeat(child); sub.length() > maxLen) {
            maxLen = static_cast<int>(sub.length());
            maxStr = sub;
        }
        child = child->brother;
    }
    return node->str + maxStr;
}
// 查找与s的最长公共子串
string SuffixTree::maxCommon(const string& s, int& operationCount) const {
    // 在临时后缀树上操作，原树不受影响
    SuffixTree tmp;
    const string merged = treeString + s + "#";
    tmp.create(merged);
    tmp.treeString = treeString;
    string result = tmp.searchCommon(tmp.root, operationCount); // 传递计数变量
    return result;
}

string SuffixTree::searchCommon(SuffixNode* node, int& operationCount) {
    if (node->child == nullptr) return "";
    int maxLen = 0, hasStr1 = 0, hasStr2 = 0;
    string maxStr;
    SuffixNode* child = node->child;
    while (child != nullptr) {
        operationCount++; // 记录操作次数
        if (child->child == nullptr) {
            if (child->flag <= treeString.length() - 1) hasStr1++;
            if (child->flag > treeString.length() - 1) hasStr2++;
        }
        if (child->flag == -3) hasStr2++;
        if (child->flag == -2) hasStr1++;
        if (string sub = searchCommon(child, operationCount); sub.length() > maxLen) {
            maxLen = static_cast<int>(sub.length());
            maxStr = sub;
        }
        child = child->brother;
    }
    if (hasStr2 != 0 && hasStr1 == 0) node->flag = -3;
    if (hasStr1 != 0 && hasStr2 == 0) node->flag = -2;
    if ((hasStr1 != 0 && hasStr2 != 0) || !maxStr.empty())
        return node->str + maxStr;
    return "";
}
// 查找所有出现次数大于等于k的重复子串
void SuffixTree::findRepeatsWithMinCount(const int k, vector<string>& result, const SuffixNode* node, const string& path) {
    if (!node) node = root;
    if (node->child == nullptr) return;
    const SuffixNode* child = node->child;
    while (child) {
        string cur = path + child->str;
        if (const int cnt = countLeaves(child); cnt >= k && !cur.empty()) result.push_back(cur);
        findRepeatsWithMinCount(k, result, child, cur);
        child = child->brother;
    }
}
void SuffixTree::order() {
    cout << "命令：" << endl;
    cout << "create, 创建新后缀树" << endl;
    cout << "find, 查询字符串是否为子串" << endl;
    cout << "count, 查询子串出现次数" << endl;
    cout << "repeat, 查询最长重复子串" << endl;
    cout << "rpt k, 查询重复k次的子串" << endl;
    cout << "common, 查询最长公共子串" << endl;
    cout << "print, 打印后缀树" << endl;
    cout << "clear, 清空后缀树" << endl;
    cout << "help, 打印命令" << endl;
    cout << "exit, 退出" << endl;
}
