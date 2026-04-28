/*
 * 有 n 个物品，每个物品有两个权值 a 和 b ，然后让你选出任意件数（但可能会有限制）的物品，使得两个权值和间的比值最大
 */
#include<cstdio>
#include<cstring>
#include<iostream>
#include<algorithm>
#define eps 1e-4
using namespace std;
const int M=1005;
#ifndef Judge
#define getchar() (p1==p2&&(p2=(p1=buf)+fread(buf,1,1<<21,stdin),p1==p2)?EOF:*p1++)
#endif
char buf[1<<21],*p1=buf,*p2=buf;
inline int read(){
    int x=0,f=1; char c=getchar();
    for(;!isdigit(c);c=getchar()) if(c=='-') f=-1;
    for(;isdigit(c);c=getchar()) x=x*10+c-'0';
    return x*f;
}
int n,k;
double a[M],b[M],c[M],l,r=1e6,mid,sum;
inline bool check(){
   for(int i=1;i<=n;++i)
   c[i]=a[i]-b[i]*mid;
   sort(c+1,c+1+n),sum=0;
   for(int i=k;i<=n;++i)
      sum+=c[i];
   return sum>=0;
}

int main(){
    while(1){
        n=read(),k=read();
        if(!n&&!k)
            return 0;
        l=0,r=1e6,++k;
        for(int i=1;i<=n;++i)
            a[i]=read();
        for(int i=1;i<=n;++i)
            b[i]=read();
        while(r-l>eps){
            mid=(l+r)/2;
            check()?l=mid:r=mid;
        }
        printf("%.0lf\n",100.0*l);
    }
    return 0;
}
/*
3 1
5 0 2
5 1 6
4 2
1 2 7 9
5 6 7 9
0 0

83
100
 */
