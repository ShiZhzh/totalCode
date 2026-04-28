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
    char c;
    int amt=0;
    int max_len=0;
    bool seq=false;
    for (int i = 0; i < n; i++) {
        cin >> c;
        if (is_vowel(c)&&!seq) {
            seq=true;
            amt=1;
        }
        else if (is_vowel(c)&&seq) {
            amt++;
        }
        else {
            seq=false;
            if (max_len<amt) {
                max_len=amt;
            }
        }
    }
    cout << max_len << endl;
    return 0;
}