#include<iostream>

using namespace std;

const int N = 1e5+7;
int q[N],tmp[N];

//归并排序模板
void mergeSort(int q[],int l , int r){
    if(l>=r) return;
    int mid = l+r>>1;
    mergeSort(q,l,mid),mergeSort(q,mid+1,r);
    int k = 0,i=l,j=mid+1;
    while(i<=mid&&j<=r){
        if(q[i]<=q[j]) tmp[k++] = q[i++];
        else tmp[k++] = q[j++];
    }
    while(i<=mid) tmp[k++] = q[i++];
    while(j<=r) tmp[k++] = q[j++];
    for(int i = l, j = 0; i<=r; i++,j++)
        q[i] = tmp[j];//i是从l开始，容易写成0
}
int main(){
    int n;
    cin>>n;
    for(int i = 0; i< n;i++)
        scanf("%d",&q[i]);
    mergeSort(q,0,n-1);
    for(int i = 0; i< n;i++)
        printf("%d ",q[i]);
    return 0;
}


