#include "suffix_tree.h"
using namespace std;
// 构造函数，初始化根节点和活动点
SuffixTree::SuffixTree() {
    root->init("");
    activeNode->init(root, nullptr, 0);
}
// 构建后缀树主流程
void SuffixTree::create(const string& text) {
    int pos = 0;
    treeString = text;
    while (pos < text.length()) {
        const int curPos = pos++;
        if (const char ch = text[curPos]; find(ch)) {
            remainder++;//待处理++
            continue;
        }
        // 分裂并插入新叶子
        if (!activeNode->edge && remainder != 0) {
            SuffixNode* child = activeNode->node->child;
            SuffixNode* splitNode = activeNode->node;
            auto* newLeaf = new SuffixNode();
            string suffix = text.substr(curPos, text.length() - curPos);
            newLeaf->init(suffix);
            newLeaf->flag = flagCounter++;
            // 插入到最后一个兄弟节点
            while (child->brother != nullptr) {
                child = child->brother;
            }
            child->brother = newLeaf;
            // 活动点跳转（反跳）
            if (activeNode->node->suffixLink == nullptr) {
                activeNode->node = root;
            } else {
                activeNode->node = activeNode->node->suffixLink;
            }
            activeNode->edge = nullptr;
            activeNode->length = 0;
            splitSuffix(text, curPos, splitNode);
            continue;
        }
        if (remainder == 0) {
            // 直接插入新叶子
            auto* newLeaf = new SuffixNode();
            string suffix = text.substr(curPos, text.length() - curPos);
            newLeaf->init(suffix);
            newLeaf->flag = flagCounter++;
            if (SuffixNode* child = activeNode->node->child; child == nullptr) {
                activeNode->node->child = newLeaf;
            } else {
                while (child->brother != nullptr) {
                    child = child->brother;
                }
                child->brother = newLeaf;
            }
        } else {
            // 分裂活动边并插入新叶子
            SuffixNode* splitNode = activeNode->edge;
            auto* splitChild = new SuffixNode();
            string remain = splitNode->str.substr(activeNode->length, splitNode->str.length() - activeNode->length);
            splitChild->init(remain);
            splitChild->flag = splitNode->flag;
            splitNode->flag = -1;
            splitChild->child = splitNode->child;
            splitChild->suffixLink = splitNode->suffixLink;
            splitNode->child = splitChild;
            splitNode->suffixLink = nullptr;
            auto* newLeaf = new SuffixNode();
            string suffix = text.substr(curPos, text.length() - curPos);
            newLeaf->init(suffix);
            newLeaf->flag = flagCounter++;
            splitNode->child->brother = newLeaf;
            splitNode->str = splitNode->str.substr(0, activeNode->length);
            // 活动点跳转（反跳）
            if (root == activeNode->node) {
                // activeNode->node = root;
            } else if (activeNode->node->suffixLink == nullptr) {
                activeNode->node = root;
            } else {
                activeNode->node = activeNode->node->suffixLink;
            }
            activeNode->edge = nullptr;
            activeNode->length = 0;
            splitSuffix(text, curPos, splitNode);
        }
    }
}
// 递归处理剩余待插入的后缀
void SuffixTree::splitSuffix(const string& text, const int curPos, SuffixNode* prefixNode) {
    const int start = curPos - remainder + 1;
    const int nodeStrLen = static_cast<int>(activeNode->node->str.length());
    const int edgeLen = activeNode->length;
    const int searchStart = nodeStrLen + edgeLen + start;//除去所有已处理字符的起始位置
    for (int idx = searchStart; idx <= curPos; idx++) {
        if (const char ch = text[idx]; find(ch)) continue;
        SuffixNode* splitNode = nullptr;
        if (activeNode->edge == nullptr) {
            // 直接插入新叶子
            auto* newLeaf = new SuffixNode();
            string suffix = text.substr(idx, text.length() - idx);
            newLeaf->init(suffix);
            newLeaf->flag = flagCounter++;
            if (SuffixNode* child = activeNode->node->child; child == nullptr) {
                activeNode->node->child = newLeaf;
            } else {
                while (child->brother != nullptr) {
                    child = child->brother;
                }
                child->brother = newLeaf;
            }
        } else {
            // 分裂活动边并插入新叶子
            splitNode = activeNode->edge;
            auto* splitChild = new SuffixNode();
            string remain = splitNode->str.substr(activeNode->length, splitNode->str.length() - activeNode->length);
            splitChild->init(remain);
            splitChild->flag = splitNode->flag;
            splitNode->flag = -1;
            splitChild->child = splitNode->child;
            splitChild->suffixLink = splitNode->suffixLink;
            splitNode->child = splitChild;
            splitNode->suffixLink = nullptr;
            auto* newLeaf = new SuffixNode();
            string suffix = text.substr(idx, text.length() - idx);
            newLeaf->init(suffix);
            newLeaf->flag = flagCounter++;
            splitNode->child->brother = newLeaf;
            splitNode->str = splitNode->str.substr(0, activeNode->length);
            prefixNode->suffixLink = splitNode;//记录后缀链接
        }
        remainder--;
        // 活动点跳转（反跳）
        if (root == activeNode->node) {
            // activeNode->node = root;
        } else if (activeNode->node->suffixLink == nullptr) {
            activeNode->node = root;
        } else {
            activeNode->node = activeNode->node->suffixLink;
        }
        activeNode->edge = nullptr;
        activeNode->length = 0;
        if (remainder > 0) {
            splitSuffix(text, curPos, splitNode);
        }
    }
}
// 在当前活动点查找字符ch，维护活动点三元组
bool SuffixTree::find(const char ch) const {
    const SuffixNode* node = activeNode->node;
    SuffixNode* edge = activeNode->edge;
    bool exists = false;
    //设置活动边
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
    //活动点不变，只是边内增长
    else if (activeNode->length != edge->str.length() && edge->str[activeNode->length] == ch) {
        activeNode->length++;
        exists = true;
    }
    //活动点改变，原来的退化为内部节点
    else if (activeNode->length == edge->str.length()) {
        activeNode->node = edge;
        activeNode->edge = nullptr;
        activeNode->length = 0;
        SuffixNode* child = edge->child;
        while (child != nullptr) {
            //定位ch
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
            return false;//如果节点字符串更长一定不存在
        }
    }
    return true;
}
// 统计pattern在树中出现次数
int SuffixTree::count(const string& pattern) const {
    int idx = 0, cnt = 0;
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
        cout << "|---";
        child->print("    ");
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
string SuffixTree::maxCommon(const string& s) {
    const string merged = treeString + s + "#";
    const string oldTree = treeString;
    root->init("");
    activeNode->init(root, nullptr, 0);
    flagCounter = 0;
    remainder = 0;
    create(merged);
    treeString = oldTree;
    return searchCommon(root);
}
// 递归查找最长公共子串
string SuffixTree::searchCommon(SuffixNode* node) {
    if (node->child == nullptr) return "";
    int maxLen = 0, hasStr1 = 0, hasStr2 = 0;
    string maxStr;
    SuffixNode* child = node->child;
    while (child != nullptr) {
        if (child->child == nullptr) {
            // 判断叶子节点属于哪个字符串
            if (child->flag <= treeString.length() - 1) hasStr1++;  // 属于原始字符串
            if (child->flag > treeString.length() - 1) hasStr2++; // 属于第二个字符串
        }
        // 处理特殊标记
        if (child->flag == -3) hasStr2++;  // 节点只包含第二个字符串的后代
        if (child->flag == -2) hasStr1++;     // 节点只包含原始字符串的后代
        // 递归查找子节点中的最长公共子串
        if (string sub = searchCommon(child); sub.length() > maxLen) {
            maxLen = static_cast<int>(sub.length());
            maxStr = sub;
        }
        child = child->brother;
    }
    // 标记当前节点的性质
    if (hasStr2 != 0 && hasStr1 == 0) node->flag = -3;  // 仅包含第二个字符串的叶子
    if (hasStr1 != 0 && hasStr2 == 0) node->flag = -2;  // 仅包含原始字符串的叶子
    // 如果节点有来自两个不同字符串的后代，或者子树中已找到公共子串
    // 则返回当前节点的字符串加上子树中的最长公共子串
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
// 查找所有长度为L的子串
void SuffixTree::findSubstringsOfLength(const int L, vector<string>& result, const SuffixNode* node, const string& path) {
    if (!node) node = root;
    if (L <= 0) return;
    if (node->child == nullptr) return;
    const SuffixNode* child = node->child;
    while (child) {
        string cur = path + child->str;
        if (cur.length() >= L) {
            for (int i = 0; i <= cur.length() - L; ++i) {
                result.push_back(cur.substr(i, L));
            }
        }
        findSubstringsOfLength(L, result, child, cur);
        child = child->brother;
    }
}
// 支持多字符串的最长公共子串
string SuffixTree::maxCommonMultiStrings(const vector<string>& strs) {
    // 合并所有字符串，用不同分隔符分隔
    string merged;
    vector<int> sepPos;
    char sep = '#';
    for (const auto & str : strs) {
        merged += str;
        merged += sep++;
        sepPos.push_back(static_cast<int>(merged.length()) - 1);
    }
    const string oldTree = treeString;
    root->init("");
    activeNode->init(root, nullptr, 0);
    flagCounter = 0;
    remainder = 0;
    create(merged);
    treeString = oldTree;
    // 递归查找最长公共子串
    return searchCommonMulti(root, sepPos, static_cast<int>(merged.length()));
}
// 辅助递归查找多字符串最长公共子串
string SuffixTree::searchCommonMulti(const SuffixNode* node, const vector<int>& sepPos, const int totalLen) {
    if (node->child == nullptr) return "";
    vector hasStr(sepPos.size() + 1, false);
    int maxLen = 0;
    string maxStr;
    const SuffixNode* child = node->child;
    while (child) {
        vector<bool> childHasStr = hasStr;
        if (child->child == nullptr) {
            const int flag = child->flag;
            for (size_t i = 0; i < sepPos.size(); ++i) {
                if ((i == 0 && flag <= sepPos[0]) ||
                    (i > 0 && flag > sepPos[i-1] && flag <= sepPos[i])) {
                    childHasStr[i] = true;
                }
            }
            if (flag > sepPos.back() && flag < totalLen) {
                childHasStr[sepPos.size()] = true;
            }
        }
        if (string sub = searchCommonMulti(child, sepPos, totalLen); sub.length() > maxLen) {
            maxLen = static_cast<int>(sub.length());
            maxStr = sub;
        }
        for (size_t i = 0; i < hasStr.size(); ++i) {
            hasStr[i] = hasStr[i] || childHasStr[i];
        }
        child = child->brother;
    }
    bool all = true;
    for (const bool b : hasStr) all = all && b;
    if (all)
        return node->str + maxStr;
    return maxStr;
}
void SuffixTree::order() {
    cout << "命令：" << endl;
    cout << "create, 创建新后缀树" << endl;
    cout << "find, 查询字符串是否为子串" << endl;
    cout << "count, 查询子串出现次数" << endl;
    cout << "repeat, 查询最长重复子串" << endl;
    cout << "common, 查询最长公共子串" << endl;
    cout << "print, 打印后缀树" << endl;
    cout << "help, 打印命令" << endl;
    cout << "exit, 退出" << endl;
    cout << "请输入命令:";
}
