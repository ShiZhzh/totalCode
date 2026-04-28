#ifndef SUFFIX_TREE_H_
#define SUFFIX_TREE_H_
#include <bits/stdc++.h>
#define DASH "|---"
#define TAB "    "
using namespace std;
// 后缀树节点结构体
struct SuffixNode {
    SuffixNode* child = nullptr;      // 指向第一个子节点
    SuffixNode* brother = nullptr;    // 指向下一个兄弟节点
    SuffixNode* suffixLink = nullptr; // 后缀链接
    string str;                       // 节点上对应的字符串
    int flag = -1;                    // 叶子节点：起始位置；非叶子：特殊标记
    // 初始化节点
    void init(const string& s) {
        str = s;
        child = nullptr;
        brother = nullptr;
        flag = -1;
    }
    // 递归打印节点及其子树
    void print(const string& indent) const {
        cout << str;
        if (child == nullptr) {
            cout << " (index of " << flag<<")";
        }
        cout << endl;
        const SuffixNode* tmp = child;
        while (tmp != nullptr) {
            cout << indent << DASH;
            string nextIndent = indent + indent;
            tmp->print(nextIndent);
            tmp = tmp->brother;
        }
    }
};
// 活动点三元组结构体
struct ActivePoint {
    SuffixNode* node = nullptr;   // 当前活动点所在节点
    SuffixNode* edge = nullptr;   // 当前活动边
    int length = 0;               // 活动边上的偏移长度

    // 初始化活动点
    void init(SuffixNode* n, SuffixNode* e, const int len) {
        node = n;
        edge = e;
        length = len;
    }
};
// 后缀树主类
class SuffixTree {
    public:
        SuffixNode* root = new SuffixNode();         // 根节点
        ActivePoint* activeNode = new ActivePoint();   // 当前活动点
        int remainder = 0;                           // 剩余待插入后缀数
        int leafCnt = 0;                         // 叶子节点标记计数器
        string treeString;                      // 当前树表示的字符串

    SuffixTree();   // 构造函数
    ~SuffixTree();  // 添加析构函数
    void clear();   // 添加清理函数
    void create(const string& text); // 构建后缀树
    void splitSuffix(const string& text, int curPos, SuffixNode* prefixNode);  // 处理剩余待插入的后缀
    [[nodiscard]] bool find(char ch) const; // 在当前活动点查找字符ch，并处理
    [[nodiscard]] bool search(const string& pattern) const;// 查询pattern是否为子串
    void print() const;// 打印整棵后缀树
    [[nodiscard]] int count(const string& pattern) const;// 统计pattern在树中出现次数
    static string maxRepeat(const SuffixNode* node);// 查找最长重复子串
    [[nodiscard]] string maxCommon(const string& s, int& operationCount) const;// 查找与s的最长公共子串
    string searchCommon(SuffixNode* node, int& operationCount); // 辅助递归查找最长公共子串
    static int countLeaves(const SuffixNode* node);// 统计某节点下的叶子数
    void findRepeatsWithMinCount(int k, vector<string>& result, const SuffixNode* node, const string& path);// 查找所有出现次数大于等于k的重复子串
    static void order();

    private:
        // 沿着后缀链接向下跳转活动点
        void followSuffixLink() const;
        static void deleteNode(const SuffixNode* node);
};

#endif /* SUFFIX_TREE_H_ */
