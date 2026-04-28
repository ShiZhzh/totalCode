#include "src/suffix_tree.h"
using namespace std;

int main() {
    auto* st = new SuffixTree();
    string command;
    SuffixTree::order(); // 显示命令列表
    while (true) {
        cout << "请输入命令: ";
        cin >> command;
        if (command == "exit") {
            break;
        }
        string qs;
        if (command == "create") {
            cout << "输入创建后缀树的字符串: ";
            string word;
            cin >> word;
            st->clear(); // 清理旧的后缀树
            st->create(word + "$");
            cout << "后缀树已创建" << endl;
        }
        else if (command == "find") {
            if (st->treeString.empty()) {
                cout << "不存在后缀树" << endl;
                continue;
            }
            cout << "请输入要查找的字符串: ";
            cin >> qs;
            if (st->search(qs)) {
                cout << "存在子串" << endl;
            } else {
                cout << "不存在子串" << endl;
            }
        }
        else if (command == "count") {
            if (st->treeString.empty()) {
                cout << "不存在后缀树" << endl;
                continue;
            }
            cout << "请输入要统计的子串: ";
            cin >> qs;
            if (const int cnt = st->count(qs); cnt == -1) {
                cout << "不存在此子串" << endl;
            } else {
                cout << "子串重复个数: " << cnt << endl;
            }
        }
        else if (command == "repeat") {
            if (st->treeString.empty()) {
                cout << "不存在后缀树" << endl;
                continue;
            }
            cout << "最长重复子串: ";
            cout << SuffixTree::maxRepeat(st->root) << endl;
        }
        else if (command == "common") {
            if (st->treeString.empty()) {
                cout << "不存在后缀树" << endl;
                continue;
            }
            cout << "请输入另一个字符串: ";
            string other;
            cin >> other;
            int operationCount = 0;
            if (string result = st->maxCommon(other, operationCount); result.empty()) {
                cout << "不存在公共字符串" << endl;
            } else {
                cout << "最长公共子串: " << result << endl;
                cout << "操作计数: " << operationCount << endl;
            }
        }
        else if (command == "rpt") {
            if (st->treeString.empty()) {
                cout << "不存在后缀树" << endl;
                continue;
            }
            cout << "请输入重复次数 k: ";
            int k;
            cin >> k;
            vector<string> result;
            st->findRepeatsWithMinCount(k, result, st->root, "");
            if (result.empty()) {
                cout << "没有重复次数大于等于 " << k << " 的子串" << endl;
            } else {
                cout << "重复次数大于等于 " << k << " 的子串: " << endl;
                for (const auto& str : result) {
                    cout << str << endl;
                }
            }
        }
        else if (command == "print") {
            if (st->treeString.empty()) {
                cout << "不存在后缀树" << endl;
                continue;
            }
            st->print();
        }
        else if (command == "clear") {
            st->clear();
            cout << "已清除后缀树" << endl;
        }
        else if (command == "help") {
            SuffixTree::order();
        }
        else {
            cout << "命令错误，请输入 help 查看命令列表" << endl;
        }
    }
    cout << "已退出" << endl;
    delete st;
    return 0;
}




