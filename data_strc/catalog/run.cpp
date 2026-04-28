#include"src/catalog.h"
#include"tool/tool.h"
class Test {
    public:
    CatalogTree T;

    Test(){T.clear_tree();}
    void init(){T.clear_tree();}
    //输出各类操作
    static void operation(){
        cout << "目录树系统操作介绍："<<endl;
        cout << "dir         列出当前目录下的所有子目录与文件项"<<endl;
        cout << "cd          列出当前目录的绝对路经"<<endl;
        cout << "cd ..       当前目录变为当前目录的父目录"<<endl;
        cout << "cd str      当前目录变为str所表示路径的目录"<<endl;
        cout << "mkdir str   在 (当前目录下 )创建一个子目录str"<<endl;
        cout << "mkfile str  在 (当前目录下 )创建一个文件"<<endl;
        cout << "delete str  删除当前目录下名为str的目录或文件"<<endl;
        cout << "save str    从根节点开始保存虚拟目录到str文件中"<<endl;
        cout << "load str    从str中读取之前保存的目录树结构，并根据其重新建立当前目录树"<<endl;
        cout << "quit        退出程序"<<endl;
        cout << "附加操作："<<endl;
        cout << "help               显示操作"<<endl;
        cout << "size               显示当前目录下的文件数目"<<endl;
        cout << "print              显示当前目录的树形结构"<<endl;
        cout << "rename str name    重命名路径str下的文件为name"<<endl;
        cout << "rename str name    重命名当前目录下名为str的文件为name"<<endl;
        cout << "merge file1 file2  合并两个文件的目录树"<<endl;
        cout << "copy path1 path2   path1目录树复制到path2"<<endl;
        cout << "move path1 path2   path1目录树移动到path2"<<endl;
        cout << "find str           查找文件str的路径"<<endl;
        cout << "clear              清空当前目录下的所有文件"<<endl;
        cout << "clear all          清空整个目录树"<<endl;
    }
    //运行函数
    void run(istream&in,ostream&out) {
        string s, op;
        while (getline(in, s)) {
            stringstream ss(s);
            try {
                string str2;
                string str1;
                getline(ss, op, ' ');
                getline(ss, str1, ' ');
                getline(ss, str2, ' ');
                if (op == "dir") {
                    T.list(out);
                }
                else if (op == "cd") {
                    if (str1.empty()) {
                        T.cd(out);
                        out << endl;
                    }
                    else if (str1 == "..") {

                        T.cd_father();
                    }
                    else {
                        T.cd_path(str1);
                    }
                }
                else if (op == "mkdir") {
                    CatalogTree::mkdir(str1, T.now);
                }
                else if (op == "mkfile") {
                    CatalogTree::mkfile(str1, T.now);
                }
                else if (op == "delete") {
                    T.delete_single(str1);
                }
                else if (op == "save") {
                    T.save(str1);
                }
                else if (op == "load") {
                    T.load("../store/"+str1);
                }
                else if (op == "quit") {
                    return ;
                }
                else if (op == "help") {
                    operation();
                }
                else if (op == "size") {
                    const auto [fst, snd] = T.size();
                    cout<<fst<<"dirs and "<<snd<<"files"<<endl;
                }
                else if (op == "print") {
                    T.print(T.root, 0, cout);
                }
                else if (op == "rename") {
                    if (str1[0]=='/')T.rename(str1, str2);
                    else T.rename_here(str1, str2);
                }
                else if (op == "merge") {
                    T.clear_tree();
                    T.merge("../store/"+str1, "../store/"+str2);
                }
                else if (op == "copy") {
                    T.copy(str1, str2);
                }
                else if (op == "move") {
                    T.move(str1, str2);
                }
                else if (op == "find") {
                    T.find(str1);
                }
                else if (op == "clear") {
                    if (str1=="all") {
                        T.clear_tree();
                    }
                    else {
                        T.clear();
                    }
                }
                else {
                    if (!op.empty())out << "Invalid command"<<endl;
                }
          }
            catch(illegalParameterValue& e) {
                // cout<<op+"  提示:"<<e.what()<<endl;
            }
        }
    }
    //控制台测试
    void normal_test() {
        init();
        cin.clear();
        run(cin,cout);
    }
    //文件测试
    void file_test() {
        init();
        deleteFiles("../output/","out");
        //deleteFiles("../store/","");
        int l,r;
        cout<<"输入测试样例范围（0-9）"<<endl;
        cout<<"l:";
        cin >> l;
        cout<<"r:";
        cin>>r;
        if (l>9||l<0||r>9||r<0)throw illegalParameterValue("范围错误");
        for (int i = l; i <= r; i++) {
            ifstream ifile ("../test_data/in"+to_string(i)+".txt", ios::in);
            ofstream oFile ("../output/out"+to_string(i)+".txt", ios::trunc);
            run(ifile,oFile);
            cout << "已生成out"<<i<<".txt" << endl;
            if (compare_files("../test_data/out"+to_string(i)+".txt","../output/out"+to_string(i))+".txt")
                cout<<"测试in"<<i<<".txt完成，输出正确"<<endl;
            init();
        }
    }
};
