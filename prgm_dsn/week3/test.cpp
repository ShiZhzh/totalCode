#include<iostream>
using namespace std;
int n,k,num,l[20],cnt,p;//l[]标记列
char b[12][12];//记录棋盘
void search(int k){//对每一层搜索
    if(num==p){//符合条件，计数加一
        cnt++;return;
    }
    if(k>=n) return ;//越界返回
    for(int i=0;i<n;i++){
        if(!l[i]&&b[k][i]=='#'){
            l[i]=1;
            num++;
            search(k+1);//选了这一层
            num--;
            l[i]=0;
        }
    }
    search(k+1);//没选这一层
}
int main(){
    while(cin>>n>>p){
        cnt=0;
        if(n==-1&&p==-1)
            break;
        for(int i=0;i<n;i++){
            for(int j=0;j<n;j++){
                cin>>b[i][j];
            }
        }
        search(0);
        cout<<cnt<<endl;
    }
    return 0;
}