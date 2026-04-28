#include <bits/stdc++.h>
using namespace std;
#define ll long long int
ofstream fout("t.out");
deque<pair<ll,ll>>chats;
tuple<ll,ll,int> top_idx={-1,0,-1};
int cnt=1;
void init() {
    top_idx={-1,0,-1};
    chats.clear();
    cnt=1;
}
void add(const ll u) {
    bool exist=false;
    for (const auto &u_: chats) {
        if (u_.first==u) {
            exist=true;
            break;
        }
    }
    if (!exist) {
        chats.emplace_back(u,0);
        fout << "OpId #" <<cnt << ": success." << endl;
        cnt++;
        return;
    }
    fout << "OpId #" <<cnt << ": same likeness." << endl;
    cnt++;
}
void close(const ll u) {
    bool exist=false;
    ll chat_amt=0;
    for (size_t i=0;i<chats.size();i++) {
        if (chats[i].first==u) {
            exist=true;
            chat_amt=chats[i].second;
            chats.erase(chats.begin()+static_cast<int>(i));
            if (get<0>(top_idx)>-1&&get<2>(top_idx)>i)get<2>(top_idx)--;
            break;
        }
    }
    if (exist) {
        if (get<0>(top_idx)==u) {
            top_idx={-1,0,-1};
        }
        fout << "OpId #" << cnt<< ": close " << u << " with " <<chat_amt<< "." << endl;
        cnt++;
        return;
    }
    fout << "OpId #" <<cnt<< ": invalid likeness." << endl;
    cnt++;
}
void chat(const ll w) {
    if (get<0>(top_idx)==-1) {
        if (!chats.empty()) {
            chats[0].second+=w;
            fout << "OpId #" << cnt << ": success." << endl;
            cnt++;
        }
        else {
            fout << "OpId #" << cnt << ": empty." << endl;
            cnt++;
        }
    }
    else {
        get<1>(top_idx)=get<1>(top_idx)+w;
        chats[get<2>(top_idx)].second+=w;
        fout << "OpId #" << cnt << ": success." << endl;
        cnt++;
    }
}
void rotate(const ll x) {
    if (x<1||x>chats.size()) {
        fout << "OpId #" << cnt << ": out of range." << endl;
        cnt++;
        return;
    }
    if (x==1) {
        fout << "OpId #" << cnt << ": success." << endl;
        cnt++;
        return;
    }
    auto [fst, snd]=chats[x-1];
    chats.erase(chats.begin()+static_cast<int>(x-1));
    chats.emplace_front(fst,snd);
    fout << "OpId #" << cnt << ": success." << endl;
    cnt++;
    if (get<0>(top_idx)>-1) {
        if(get<2>(top_idx)==x-1)get<2>(top_idx)=0;
        else get<2>(top_idx)++;
    }
}
void prior() {
    if (chats.empty()) {
        fout << "OpId #" << cnt << ": empty." << endl;
        cnt++;
        return;
    }
    ll max_u=0;size_t idx=0;
    for (size_t i=0;i<chats.size();i++) {
        if (chats[i].first>max_u) {
            max_u=chats[i].first;
            idx=i;
        }
    }
    auto [fst, snd]=chats[idx];
    chats.erase(chats.begin()+static_cast<int>(idx));
    chats.emplace_front(fst,snd);
    fout << "OpId #" << cnt << ": success." << endl;
    cnt++;
    if (get<0>(top_idx)==max_u) {
        get<2>(top_idx)=0;
    }
}
void choose(const ll u) {
    for (size_t i=0;i<chats.size();i++) {
        if (chats[i].first==u) {
            auto [fst, snd]=chats[i];
            chats.erase(chats.begin()+static_cast<int>(i));
            chats.emplace_front(fst,snd);
            fout << "OpId #" << cnt << ": success." << endl;
            cnt++;
            if (get<0>(top_idx)>-1&&get<2>(top_idx)==i) {
                get<2>(top_idx)=0;
            }
            return;
        }
    }
    fout << "OpId #" << cnt << ": invalid likeness." << endl;
    cnt++;
}
void top(const ll u) {
    bool exist=false;
    for (size_t i=0;i<chats.size();i++) {
        if (chats[i].first==u) {
            exist=true;
            get<0>(top_idx)=chats[i].first;
            get<1>(top_idx)=chats[i].second;
            get<2>(top_idx)=static_cast<int>(i);
            break;
        }
    }
    if (!exist) {
        fout << "OpId #" << cnt << ": invalid likeness." << endl;
        cnt++;
    }
    else {
        fout << "OpId #" << cnt << ": success." << endl;
        cnt++;
    }
}
void un_top() {
    if (get<0>(top_idx)==-1) {
        fout << "OpId #" << cnt << ": no such person." << endl;
        cnt++;
        return;
    }
    top_idx={-1,0,-1};
    fout << "OpId #" << cnt << ": success." << endl;
    cnt++;
}
void bye() {
    if (get<0>(top_idx)!=-1&&get<1>(top_idx)>0) {
        fout << "OpId #" << cnt << ": Bye " << get<0>(top_idx) << ": " << get<1>(top_idx) << "." << endl;
        cnt++;
    }
    const int jump_idx=get<2>(top_idx);
    for (size_t i=0;i<chats.size();i++) {
        if (i==jump_idx)continue;
        if (chats[i].second>0) {
            fout << "OpId #" << cnt << ": Bye " << chats[i].first << ": " << chats[i].second << "." << endl;
            cnt++;
        }
    }
}
int main() {
    ifstream fin("t.in");
    int t;
    fin>>t;
    while(t--) {
        int n;
        fin>>n;
        init();
        while(n--) {
            string op;ll num;
            fin>>op;
            if(op=="Add") {
                fin>>num;
                add(num);
            }
            else if(op=="Close") {
                fin>>num;
                close(num);
            }
            else if(op=="Chat") {
                fin>>num;
                chat(num);
            }
            else if(op=="Rotate") {
                fin>>num;
                rotate(num);
            }
            else if (op=="Prior") {
                prior();
            }
            else if(op=="Choose") {
                fin>>num;
                choose(num);
            }
            else if(op=="Top") {
                fin>>num;
                top(num);
            }
            else if(op=="Untop") {
                un_top();
            }
        }
        bye();
    }
    return 0;
}