#include <bits/stdc++.h>
using namespace std;
#define ll long long int
deque<pair<ll, ll>> chats;
int top_idx = -1;
int cnt = 1;
void init() {
    top_idx = -1;
    chats.clear();
    cnt = 1;
}
void add(const ll u) {
    for (auto& u_ : chats) {
        if (u_.first == u) {
            cout << "OpId #" << cnt++ << ": same likeness." << endl;
            return;
        }
    }
    chats.emplace_back(u, 0);
    cout << "OpId #" << cnt++ << ": success." << endl;
}

void close(const ll u) {
    for (size_t i = 0; i < chats.size(); i++) {
        if (chats[i].first == u) {
            const ll chat_amt = chats[i].second;
            chats.erase(chats.begin() + static_cast<int>(i));

            if (top_idx == static_cast<int>(i)) {
                top_idx = -1;
            } else if (top_idx > static_cast<int>(i)) {
                top_idx--;
            }

            cout << "OpId #" << cnt++ << ": close " << u << " with " << chat_amt << "." << endl;
            return;
        }
    }
    cout << "OpId #" << cnt++ << ": invalid likeness." << endl;
}

void chat(const ll w) {
    if (chats.empty()) {
        cout << "OpId #" << cnt++ << ": empty." << endl;
        return;
    }
    if (top_idx == -1) {
        chats[0].second += w;
    } else {
        chats[top_idx].second += w;
    }
    cout << "OpId #" << cnt++ << ": success." << endl;
}

void rotate(const ll x) {
    if (x < 1 || x > static_cast<ll>(chats.size())) {
        cout << "OpId #" << cnt++ << ": out of range." << endl;
        return;
    }
    if (x == 1) {
        cout << "OpId #" << cnt++ << ": success." << endl;
        return;
    }
    auto [fst, snd] = chats[x - 1];
    chats.erase(chats.begin() + (x - 1));
    chats.emplace_front(fst, snd);

    if (top_idx == x - 1) {
        top_idx = 0;
    } else if (top_idx != -1 && top_idx < x - 1) {
        top_idx++;
    }

    cout << "OpId #" << cnt++ << ": success." << endl;
}

void prior() {
    if (chats.empty()) {
        cout << "OpId #" << cnt++ << ": empty." << endl;
        return;
    }

    ll max_u = -1;
    size_t idx = 0;
    for (size_t i = 0; i < chats.size(); i++) {
        if (chats[i].first > max_u) {
            max_u = chats[i].first;
            idx = i;
        }
    }

    auto [fst, snd] = chats[idx];
    chats.erase(chats.begin() + static_cast<int>(idx));
    chats.emplace_front(fst, snd);

    if (top_idx == static_cast<int>(idx)) {
        top_idx = 0;
    } else if (top_idx != -1 && top_idx < static_cast<int>(idx)) {
        top_idx++;
    }

    cout << "OpId #" << cnt++ << ": success." << endl;
}

void choose(const ll u) {
    for (size_t i = 0; i < chats.size(); i++) {
        if (chats[i].first == u) {
            auto [fst, snd] = chats[i];
            chats.erase(chats.begin() + static_cast<int>(i));
            chats.emplace_front(fst, snd);

            if (top_idx == static_cast<int>(i)) {
                top_idx = 0;
            } else if (top_idx != -1 && top_idx < static_cast<int>(i)) {
                top_idx++;
            }

            cout << "OpId #" << cnt++ << ": success." << endl;
            return;
        }
    }
    cout << "OpId #" << cnt++ << ": invalid likeness." << endl;
}

void top(const ll u) {
    for (size_t i = 0; i < chats.size(); i++) {
        if (chats[i].first == u) {
            top_idx = static_cast<int>(i);
            cout << "OpId #" << cnt++ << ": success." << endl;
            return;
        }
    }
    cout << "OpId #" << cnt++ << ": invalid likeness." << endl;
}

void un_top() {
    if (top_idx == -1) {
        cout << "OpId #" << cnt++ << ": no such person." << endl;
        return;
    }
    top_idx = -1;
    cout << "OpId #" << cnt++ << ": success." << endl;
}

void bye() {
    set<int> visited;
    if (top_idx != -1 && chats[top_idx].second > 0) {
        cout << "OpId #" << cnt++ << ": Bye " << chats[top_idx].first << ": " << chats[top_idx].second << "." << endl;
        visited.insert(top_idx);
    }
    for (size_t i = 0; i < chats.size(); i++) {
        if (visited.count(static_cast<int>(i))) continue;
        if (chats[i].second > 0) {
            cout << "OpId #" << cnt++ << ": Bye " << chats[i].first << ": " << chats[i].second << "." << endl;
        }
    }
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int t;
    cin >> t;
    while (t--) {
        int n;
        cin >> n;
        init();
        while (n--) {
            string op;
            ll num;
            cin >> op;
            if (op == "Add") {
                cin >> num;
                add(num);
            } else if (op == "Close") {
                cin >> num;
                close(num);
            } else if (op == "Chat") {
                cin >> num;
                chat(num);
            } else if (op == "Rotate") {
                cin >> num;
                rotate(num);
            } else if (op == "Prior") {
                prior();
            } else if (op == "Choose") {
                cin >> num;
                choose(num);
            } else if (op == "Top") {
                cin >> num;
                top(num);
            } else if (op == "Untop") {
                un_top();
            }
        }
        bye();
    }
    return 0;
}
