#include<bits/stdc++.h>
using namespace std;
int main() {
    int n;
    cin>>n;
    string input;
    for (int i=0;i<n;i++) {
        cin>>input;
        int keys[26]={0};
        bool capslk=false;
        bool key=true;
        for (int j=0;j<input.length();j++) {
            if (input.at(j)>='a' && input.at(j)<='z') {
                keys[input[j]-'a']++;
            }
            else if (input.at(j)>='A' && input.at(j)<='Z') {
                keys[input[j]-'A']++;
            }
        }
        for (int i=0;i<26;i++) {
            if (keys[i]==0) {
                key=false;
                break;
            }
            if (keys[i]==2) {
                capslk=true;
            }
        }
        if (key==true&&capslk==true) {
            cout<<"yes"<<endl;
        }
        else {
            cout<<"no"<<endl;
        }
    }
    return 0;
}