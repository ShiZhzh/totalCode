#include<bits/stdc++.h>
#define P 1e-3
using namespace std;
double src(const pair<int,int> &pr, const int &a, const int &b, const int& c, const int& d) {
    double l=pr.first;double r=pr.second;
    double res=0;
    const bool bol=a*pow(l,3)+b*pow(l,2)+c*pow(l,1)+d*pow(l,0)>0;
    while (r-l>P) {
        res=(l+r)/2.0;
        if (bol) {
            if (a*pow(res,3)+b*pow(res,2)+c*pow(res,1)+d*pow(res,0)<0) {
                r=res;
            }
            else {
                l=res;
            }
        }
        else {
            if (a*pow(res,3)+b*pow(res,2)+c*pow(res,1)+d*pow(res,0)>0) {
                r=res;
            }
            else {
                l=res;
            }
        }
    }
    return res;
}
int main() {
    int a,b,c,d;
    cin>>a>>b>>c>>d;
    double prev=0;
    vector<pair<int,int>>res;
    for (int i=-101;i<=101;i++) {
        if (const auto temp=a*pow(i,3)+b*pow(i,2)+c*pow(i,1)+d*pow(i,0); temp==0) {
            cout<<fixed<<setprecision(2)<<static_cast<double>(i)<<" ";
            prev=-prev;
        }
        else if (temp*prev<0) {
            res.emplace_back(i,i-1);
            prev=temp;
        }
    }
    sort(res.begin(),res.end());
    for (const auto &i:res) {
        const double result=src(i,a,b,c,d);
        cout<<fixed<<setprecision(2)<<result<<" ";
    }
    return 0;
}