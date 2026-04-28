#include<bits/stdc++.h>
using namespace std;
bool is_vowel(const char ch) {
    bool isVowel = true;
    if (ch!='a'&&ch!='e'&&ch!='i'&&ch!='o'&&ch!='u') {
        isVowel = false;
    }
    return isVowel;
}
int main() {
    int n;
    cin >> n;
    vector<char>s;
    char c;
    bool seq=false;
    for (int i = 0; i < n; i++) {
        cin >> c;
        if (is_vowel(c)&&!seq) {
            s.push_back(c);
            seq=true;
        }
        else if (is_vowel(c)&&seq) {
            continue;
        }
        else {
            s.push_back(c);
            seq=false;
        }
    }
    for (const char &ch : s) {
        cout << ch;
    }
    cout << endl;
    return 0;
}