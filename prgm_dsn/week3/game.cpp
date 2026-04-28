#include<bits/stdc++.h>
using namespace std;
bool out(const int n, int k){
    if(n%k==0){
        return true;
    }
    if(n%10==k){
        return true;
    }
    return false;
}
int main(){
    int n, k;
    cin >> n >> k;
    int num = 0;
    bool people[n] = {false};
    int i = 0;
    int amount = n;
    while(amount>1){
        i = (i + 1) % n;
        num++;
        while(people[i]==1){
            i = (i + 1) % n;
        }
        if(out(num, k)){
            people[i] = true;
            amount--;
        }
    }
    while(people[i]==1){
        i = (i + 1) % n; 
    }
    cout << (i == 0 ? n : i);
    return 0;
}