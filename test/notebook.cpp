#include<bits/stdc++.h>
using namespace std;

class Word {
public:
    char word[10];
    Word() {}
    Word(const Word &w) {
        strcpy(word, w.word);
    }
    Word& operator=(const Word &w) {
        if (this != &w) {
            strcpy(word, w.word);
        }
        return *this;
    }
    bool operator==(const Word &w) const {
        return strcmp(word, w.word) == 0;
    }
    bool operator<(const Word &w) const {
        return strcmp(word, w.word) < 0;
    }
    friend istream& operator>>(istream &is, Word &w) {
        is >> w.word;
        return is;
    }
    friend ostream& operator<<(ostream &os, const Word &w) {
        os << w.word;
        return os;
    }
};

int main() {
    int m;
    cin >> m;
    set<Word> notebook;
    int operation;
    Word word;
    for (int i = 0; i < m; i++) {
        cin >> operation;
        if (operation == 1) {
            cin >> word;
            auto i = notebook.find(word);
            if (i == notebook.end()) {
                notebook.insert(word);
                cout << "write" << endl;
            } else {
                cout << "found" << endl;
            }
        }
        else if (operation == 2) {
            cin >> word;
            auto i = notebook.find(word);
            if (i != notebook.end()) {
                notebook.erase(i);
                cout << "erased" << endl;
            } else {
                cout << "not found" << endl;
            }
        }
        else if (operation == 3) {
            for(auto i = notebook.begin(); i != notebook.end(); i++) {
                cout << *i << " ";
            }
            cout << endl;
        }
    }
    return 0;
}
