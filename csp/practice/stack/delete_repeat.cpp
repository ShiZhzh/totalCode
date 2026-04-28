/*
 * 给出由小写字母组成的字符串 S，重复项删除操作会选择两个相邻且相同的字母，并删除它们。
 */
#include<bits/stdc++.h>
using namespace std;
void solve(string& s) {
    stack<char> st;
    for (char c : s) {
        if (st.empty() || c != st.top()) {
            st.push(c);
        } else {
            st.pop(); // s 与 st.top()相等的情况
        }
    }
    string result;
    while (!st.empty()) { // 将栈中元素放到result字符串汇总
        result += st.top();
        st.pop();
    }
    ranges::reverse (result); // 此时字符串需要反转一下
    s = result;
    ranges::sort(s);
    cout << s << endl;
}
int main() {
    ios_base::sync_with_stdio(false);
    cin.tie(nullptr);
    string s;
    cin>>s;
    solve(s);
    cout<<s<<endl;
    return 0;
}