#include<bits/stdc++.h>
using namespace std;

int main() {
    int n;
    cin>>n;
    int sum=0;
    vector<int> values(n);
    for(int i=0;i<n;i++) {
        cin>>values[i];
        sum+=values[i];
    }
    if (sum%2==1) {
        cout<<0<<endl;
        return 0;
    }
    sum/=2;
    int amt=0;
    int value=0;
    for (int i=0;i<n-1;i++) {
        value+=values[i];
        if (value==sum) {
            amt++;
        }
    }
    cout<<amt<<endl;
    return 0;
}