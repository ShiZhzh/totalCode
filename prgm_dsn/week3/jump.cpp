#include<bits/stdc++.h>
using namespace std;
int main() {
    int input;
    vector<int>step;
    step.clear();
    while (true) {
        cin>>input;
        if (input==0) {
            break;
        }
        step.push_back(input);
    }
    int point=0;
    int add_point=2;
    bool conti=false;
    for (int i:step) {
        if (i==1) {
            point+=1;
            conti=false;
            add_point=2;
        }
        else {
            if (conti) {
                point+=(add_point+=2);
            }
            else {
                point+=add_point;
                conti=true;
            }
        }
    }
    cout<<point;
    return 0;
}