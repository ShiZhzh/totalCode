#include<bits/stdc++.h>
using namespace std;
map<int,int>mp={
    {0,13},{1,1},{2,2},{3,3},{4,5},
    {5,4},{6,4},{7,2},{8,2},{9,2}
};
vector<int>day={2,0,0,0,0,1,0,1};
vector<int>dayAmt={0,31,28,31,30,31,30,31,31,30,31,30,31};
bool isRunYear() {
    return (day[2]*10+day[3])%4==0;
}
void step() {
    int month=day[4]*10+day[5];
    int d=day[6]*10+day[7];
    if (isRunYear()&&month==2) {
        if (d==28){
            day[7]++;return;
        }
    }
    if (d+1<=dayAmt[month]) {
        if (day[7]==9){
            day[7]=0;
            day[6]++;
            return;
        }
        day[7]++;
    }
    else {
        day[7]=1;
        day[6]=0;
        if (month+1<=12) {
            if (month==9) {
                day[4]=1;day[5]=0;
            }
            else {
                day[5]++;
            }
        }
        else {
            day[4]=0;
            day[5]=1;
            if (day[3]==9) {
                day[2]++;
                day[3]=0;
            }
            else {
                day[3]++;
            }
        }
    }
}
bool end() {
    const vector<int>e={2,0,2,4,0,4,1,4};
    return day==e;
}
int main() {
    int bas=0;
    while (!end()) {
        int t=0;
        for (int d:day)t+=mp[d];
        if (t>50)bas++;
        step();
    }
    cout<<bas<<endl;
}
