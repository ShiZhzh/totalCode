#include "src/suffix_tree.h"
using namespace std;

int main() {
    auto* suffixTree = new SuffixTree();
    string command;
    SuffixTree::order();
    cin >> command;
    while (command != "exit") {
        string qs;
        if (command == "create") {
            cout << "输入创建后缀树的字符串:";
            string word;
            cin >> word;
            suffixTree->root->init("");
            suffixTree->activeNode->init(suffixTree->root, nullptr, 0);
            suffixTree->flagCounter = 0;
            suffixTree->create(word + "$");
        }
        else if (command == "find") {
            if (suffixTree->treeString.empty()) {
                cout << "不存在后缀树" << endl;
            }
            cout << "请输入要查找的字符串:";
            cin >> qs;
            if (suffixTree->search(qs)) {
                cout << "存在子串" << endl;
            } else {
                cout << "不存在子串" << endl;
            }
        }
        else if (command == "count") {
            if (suffixTree->treeString.empty()) {
                cout << "不存在后缀树" << endl;
            }
            if (qs.empty()) {
                cout << "请输入要查找的字符串:";
                cin >> qs;
                if (const int cnt = suffixTree->count(qs); cnt == -1)
                    cout << "不存在此子串" << endl;
                else
                    cout << "子串重复个数: " << cnt << endl;
            }
        }
        else if (command == "repeat") {
            if (suffixTree->treeString.empty()) {
                cout << "不存在后缀树" << endl;
            }
            cout << "最长重复子串: ";
            cout << SuffixTree::maxRepeat(suffixTree->root) << endl;
        }
        else if (command == "common") {
            if (suffixTree->treeString.empty()) {
                cout << "不存在后缀树" << endl;
            }
            string other;
            cout << "请输入另一个字符串:";
            cin >> other;
            if (string result = suffixTree->maxCommon(other); result.empty()) {
                cout << "不存在公共字符串" << endl;
            } else {
                cout << result << endl;
            }
            cout << "请创建新子串或退出" << endl;
        }
        else if (command == "print") {
            suffixTree->print();
        }
        else if (command == "help") {
            SuffixTree::order();
        }
        else {
            cout << "命令错误" << endl;
        }
        cout << "请输入命令:";
        cin >> command;
    }
    cout << "已退出" << endl;
    return 0;
}




