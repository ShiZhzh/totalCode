#ifndef TOOL_H
#define TOOL_H
#include<bits/stdc++.h>
#include "error.h"
using namespace std;
namespace fs = filesystem;

/**
 * @brief 文件数据比较
 * @param file1 文件1
 * @param file2 文件2
 * @return 相同为true 不同为false
 */
inline bool compare_files(const string& file1, const string& file2) {
    ifstream f1(file1);
    ifstream f2(file2);
    if (!f1.is_open()) {
        throw illegalParameterValue("文件比较无法打开文件"+file1);
    }
    if (!f2.is_open()) {
        throw illegalParameterValue("文件比较无法打开文件"+file2);
    }
    string line1, line2;
    while (getline(f1, line1) && getline(f2, line2)) {
        //逐行比较
        if (line1 != line2) {
            return false;
        }
    }
    f1.close();
    f2.close();
    return true;
}

inline void deleteFiles(const string& directoryPath,const string& name) {
    try {
        for (const auto& entry : fs::directory_iterator(directoryPath)) {
            if (entry.is_regular_file()) {
                if (string filename = entry.path().filename().string(); (filename.find(name) != string::npos)) {
                    if (fs::remove(entry.path())) {

                    } else {
                        cerr << "删除文件失败: " << entry.path() << endl;
                    }
                }
            }
        }
    } catch (const fs::filesystem_error& e) {
        cerr << "文件系统操作出错: " << e.what() << endl;
    }
    cout << "已删除"<<directoryPath<<"下残留文件" << endl;
}

#endif
