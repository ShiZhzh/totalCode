#include<bits/stdc++.h>
using namespace std;
int string_hash(const string& s) {
    int hash=0;
    for (const char &c:s) {
        if (c>='A' && c<='Z') {
            hash=hash*26+c-'A';
        }
        else if (c>='a' && c<='z') {
            hash=hash*26+c-'a';
        }
    }
    return hash;
}
int main() {
    cout<<"input string num & size:";
    int n,m;
    cin>>n>>m;
    vector<short>freq(static_cast<int>(pow(52,m)),0);
    for(int i=0;i<n;i++) {
        cout<<"input string :";
        string s;
        cin>>s;
        freq[string_hash(s)]++;
    }
    cout<<"query times:";
    int num;
    cin>>num;
    for(int i=0;i<num;i++) {
        cout<<"input string :";
        string s;
        cin>>s;
        cout<<(freq[string_hash(s)]==0?"not exist":
            "has "+to_string(freq[string_hash(s)]))<<endl;
    }
    return 0;
}