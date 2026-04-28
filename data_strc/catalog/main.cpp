#include"run.cpp"
int main() {
    Test t;
    string s;
    cout<<"输入模式：文件测试 f   控制台测试 n "<<endl;
    while (true) {
        try {
            cout<<"模式：";
            cin>>s;
            if (s=="f") {
                t.file_test();
                break;
            }
            if (s=="n") {
                t.normal_test();
                break;
            }
            cout<<"模式错误:"<<s<<endl;
        }
        catch(illegalParameterValue& e) {
            cout<<"错误："<<e.what()<<endl;
        }
    }
    return 0;
}