#include<bits/stdc++.h>
using namespace std;
int n;
char s[6000];
bool is_vowel(const char c) {
    if (c=='a' || c=='e' || c=='i' || c=='o' || c=='u') {
        return true;
    }
    return false;
}
int judge(const int m) {
    int len=1;
    const int range=min(n-m,m);
    if (range<1)return 1;
    for(int i=1;i<=range;i++) {
        if (s[m-i]!=s[m+i]) {
            break;
        }
        len+=2;
    }
    const int max_len=len;
    if (s[m-1]==s[m]) {
        len=2;
        for (int i=1;m-1-i>=0&&m+i<n;i++) {
            if (s[m-1-i]!=s[m+i]) {
                break;
            }
            len+=2;
        }
    }
    else if (s[m+1]==s[m]) {
        len=2;
        for (int i=1;m-i>=0&&m+1+i<n;i++) {
            if (s[m-i]!=s[m+1+i]) {
                break;
            }
            len+=2;
        }
    }
    return max_len>len?max_len:len;
}
int main(){
    cin >> n;
    for (int i = 0; i < n;i++){
        char c;
        cin >> c;
        if (is_vowel(c)) {
            s[i] = 'a';
        }
        else {
            s[i] = c;
        }}
    int
     max_len =0;
    for (int i = 0; i < n; i++) {
        if (max_len < judge(i)) {
            max_len = judge(i);
        }
    }
    cout << max_len;
    return 0;
}