#include<bits/stdc++.h>
using namespace std;
///素数的判断函数
bool prime(const int n)
{
    if(n==1) return false;
    if (n==2) return true;
    for(int i=2;i*i<=n;i++)
        //采用与所有可能的除数相除的方法
        if (n%i==0) return false;
    return true;
}
/**
 * @brief 用dfs在n个数中选择k个数，采用“每个数都有选和不选两种状态”的算法逻辑
 * @param i dfs的深度
 * @param numbers 所有的可选数字
 * @param cnt 在深搜中选择了的数字数量
 * @param k 要求选择数量
 * @param ant 在深搜中被选择的所有数的和
 * @param ants 存储已经得到的k个数和
 * @param n 备选数字数量
 */
void dfs(const int i,const int numbers[],const int cnt,
         const int k,const int ant,vector<int>&ants,const int n){
    if (cnt>k) return;  //剪枝
    if(i==n){   //dfs结束
        if(cnt==k){ //选择数量达标
            ants.push_back(ant);    //放入存储数组中
        }
        return; //得到k个数的和，本次dfs结束
    }
    //还没有选完k个数
    dfs(i+1,numbers,cnt,k,ant,ants,n);//不选目前这个数
    dfs(i+1,numbers,cnt+1,k,ant+numbers[i],ants,n);//选择目前这个数
}

int main(){
    int n,k;
    cin>>n>>k;
    int numbers[n];
    for(int i=0;i<n;i++){
      cin>>numbers[i];
    }
    vector<int> ants;
    /*
     * 变量n k number ants都可以设置为全局变量
     */
    int amount=0;//计数素数
    dfs(0,numbers,0,k,0,ants,n);
    for(const int i:ants){
        if(prime(i)){
            amount++;
        }
    }
    cout<<amount;
    return 0;
}