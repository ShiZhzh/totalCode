#include<iostream>

using namespace std;

typedef long long LL;

const int N = 1e5+7;

int q[N],tmp[N];

LL mergeSort(int q[],int l ,int r){
    if(l>=r) return 0;
    int mid = l+r>>1;
    LL x = mergeSort(q,l,mid)+mergeSort(q,mid+1,r);//不要用+=
    int k =0,i=l,j=mid+1;
    while(i<=mid&&j<=r){
        if(q[i]<=q[j]) tmp[k++] = q[i++];
        else{
            tmp[k++] = q[j++];
            x+=mid-i+1;
        }
    }
    while(i<=mid) tmp[k++] = q[i++];
    while(j<=r) tmp[k++] = q[j++];
    for(int i= l,j=0;i<=r;i++,j++) q[i]=tmp[j];//i是从l开始，容易写成0
    return x;
}
int main(){
    int n;
    cin>>n;
    for(int i =0;i<n;i++) cin>>q[i];
    cout<<mergeSort(q,0,n-1)<<endl;
    return 0;
}
