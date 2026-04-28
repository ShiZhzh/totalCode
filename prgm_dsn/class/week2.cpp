#include<iostream>
#include<algorithm>
#include<vector>
#include<tuple>
#include<set>
#include<map>
using namespace std;


int main(){
    pair<char,int>p;
    p= make_pair('a',3);
    cout<<p.first<<endl;

    tuple<int,char,pair<char,int>>t;
    t= make_tuple(2,'s', make_pair('d',4));
    cout<<get<2>(t).first<<endl;

    int a[5]={2,3,4,1,5};
    sort(a,a+5);
    for(int &i:a){
        cout<<i<<" ";
    }
    struct P{int a,b,c;}Ps[5]
            ={{1,2,3},{2,4,7},{4,1,6},{8,3,9},{1,0,3}};
    sort(Ps,Ps+5,[](const P &p1,const P &p2)->bool{
        if(p1.a!=p2.a)return p1.a<p2.a;
        if(p1.b!=p2.b)return p1.b>p2.b;
        return p1.c>p2.c;
    });
    for(P &i:Ps){
        cout<<'('<<i.a<<i.b<<i.c<<')'<<endl;
    }

    int arr[10]={1,2,3,4,5,5,5,6,7,8};
    cout<<*upper_bound(arr,arr+10,5)<<" ";
    cout<<*lower_bound(arr,arr+10,5)<<endl;

    int arr2[5]={1,1,3,3,3};
    int* po =unique(arr2,arr2+5);
    cout<<*po<<" "<<endl;
    for(int &i:arr2){
        cout<<i<<" ";
    }cout<<endl;

    int num[3]={1,2,3};
    do
    {
        cout<<num[0]<<" "<<num[1]<<" "<<num[2]<<endl;
    }while(next_permutation(num,num+3));

    set<int>s={1,3,4,2,5};
    auto s1=s.find(7);
    if(s1==s.end())cout<<"not found"<<" ";
    cout<<s.count(1)<<endl;

    map<int,bool>mp;
    mp[13]=true;//init
    if(mp.find(13)!=mp.end())cout<<"found"<<endl;



    return 0;
}