#include<bits/stdc++.h>
using namespace std;
struct T{
    char c;
    int n=0;
};
int main() {
    string s;
    cin>>s;
    T a[26]={0};
    for(int i=0;i<26;i++){
        a[i].c='a'+i;
    }
    for(const char c:s){
        a[c-'a'].n++;
    }
    sort(a,a+26,[](T&t1,T &t2)->bool{
        if(t1.n!=t2.n) return t1.n>t2.n;
        return t1.c<t2.c;
    });
    for(int i=0;i<26;i++){
        if(a[i].n!=0){
            cout<<a[i].c<<" ";
        }
    }
    return 0;
}