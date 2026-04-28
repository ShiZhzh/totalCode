#include"run.cpp"

int main() {
    Run r;
    cout<<"输入模式：文件测试 f   控制台测试 n "<<endl;
    cout<<"模式：";
    string s;
    getline(cin,s,'\n');
    if (s=="f") {
        r.file_test();
    }
    else if (s=="f -all") {
        r.file_test(true);
    }
    else if (s=="n") {
        r.normal_test();
    }
    else if (s=="l") {
        r.solve_lot();
    }
    else if (s=="l -all") {
        r.solve_lot(true);
    }
    return 0;
}