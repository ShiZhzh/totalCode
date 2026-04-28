#include<iostream>
#include<algorithm>

using namespace std;

const int N = 1e5+7;

int q[N];

//快速排序模板
/*
 * 思想：选择一个值（当前是中间值），分割数组，保证左边都小，右边都大
 */
void quickSort(int q[], int l, int r){
    if(l>=r) return;
    int i = l -1,j = r + 1,//注意初值设置
    x=q[l+r>>1];
    while(i < j){
        do i++; while(x > q[i]);
        do j--; while(x < q[j]);
        if(i<j) swap(q[i],q[j]);//容易忽略if条件
    }
    quickSort(q,l,j);
    quickSort(q,j+1,r);
}
int main(){
    int n;
    cin>>n;
    for(int i = 0;i<n;i++)
        scanf("%d",&q[i]);
    quickSort(q,0,n-1);
    for(int i = 0;i<n;i++)
        printf("%d ",q[i]);
    return 0;
}
