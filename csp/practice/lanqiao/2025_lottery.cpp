#include <bits/stdc++.h>
using namespace std;
class Wheel {
public:
    vector<int> v;
    int now=0;
    explicit Wheel(const int n) {
        v.resize(n);
    }
    void setNum(){
        for(int & i : v) {
            cin>>i;
        }
    }
    [[nodiscard]] int nowVal() const {
        return v[now];
    }
    void nextN(const int n) {
        now=(now+n)%v.size();
    }
};
int judgeVal(vector<int>& v) {
    int sum=0;
    if (v[0]==v[1]) {
        if (v[1]==v[2])sum+=200;
        else sum+=100;
    }
    else if (v[0]==v[2]) {
        if (v[2]==v[1])sum+=200;
        else sum+=100;
    }
    else if (v[1]==v[2]) {
        if (v[2]==v[0])sum+=200;
        else sum+=100;
    }
    else if (v[0]+1==v[1]&&v[1]+1==v[2]) sum+=200;
    else {
        sort(v.begin(),v.end());
        if (v[0]+1==v[1]&&v[1]+1==v[2]) sum+=100;
    }
    return sum;
}
int main() {
    int n;
    cin>>n;
    Wheel wheel1(n);
    Wheel wheel2(n);
    Wheel wheel3(n);
    wheel1.setNum();
    wheel2.setNum();
    wheel3.setNum();
    int sum=0;
    int cycles;
    cin>>cycles;
    for(int i=0;i<cycles;i++) {
        vector<int>nowVal(3);
        int step;
        cin>>step;
        wheel1.nextN(step);
        nowVal[0]=wheel1.nowVal();
        cin>>step;
        wheel2.nextN(step);
        nowVal[1]=wheel2.nowVal();
        cin>>step;
        wheel3.nextN(step);
        nowVal[2]=wheel3.nowVal();
        sum+=judgeVal(nowVal);
    }
    cout<<sum<<endl;
    return 0;
}