#include "src/suffix_tree.h"
#include <iostream>
#include <fstream>
using namespace std;

int main() {
    ifstream inputFile("../test.txt");
    if (!inputFile.is_open()) {
        cerr << "无法打开输入文件 test.txt" << endl;
        return 1;
    }

    string Q, R;
    getline(inputFile, Q);
    getline(inputFile, R);
    inputFile.close();

    cout << "字符串 Q 的长度: " << Q.length() << endl;
    cout << "字符串 R 的长度: " << R.length() << endl;

    auto* st = new SuffixTree();
    st->create(Q + "$"); // 构建后缀树时会输出操作计数

    int operationCount = 0; // 操作计数变量
    string result = st->maxCommon(R, operationCount);

    cout << "最长公共子串: " << result << endl;
    cout << "查找最长公共子串的操作计数: " << operationCount << endl;

    delete st;
    return 0;
}
