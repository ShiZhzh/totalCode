#include "src/solve.h"

class Run {
    public:
    KSP t;
    void file_test(const bool out=false) {
        cout<<"测试范围（两个数）：";
        int a,b;
        cin>>a>>b;
        for (int i=a;i<=b;i++) {
            string name="../test_data/in"+to_string(i)+".txt";
            ifstream input(name);
            t.init(input);
            t.solve();
            if (out&&!t.ans.empty()) {
                t.analyze_paths();
                t.is_viable();
                cout<<"================"<<endl<<endl;
            }
        }
    }
    void normal_test() {
        t.init(cin);
        cout<<"k短路：";
        t.solve();cout<<endl;
        t.analyze_paths();
        t.is_viable();
    }
    void solve_lot(const bool out=false) {
        t.solve_lot(cin);
        if (out) {
            cout<<"多源多目标K短路径路径存储："<<endl;
            for (const auto&[fst, snd]:t.all_paths_map) {
                cout<<fst.first<<" "<<fst.second<<":"<<endl;
                for (const auto j:snd) {
                    for (const auto k:j) {
                        cout<<k<<" ";
                    }cout<<endl;
                }cout<<endl;
            }
        }
    }
};
