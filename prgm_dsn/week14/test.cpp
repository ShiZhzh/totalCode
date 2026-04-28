#include<bits/stdc++.h>
const long long N = 1000100;
const long long mod = 1000000007;
using namespace std;
long long n;
vector<long long> g[N];
class pa{
public:
    long long len,cnt;
    void operator = (const pa &t){len=t.len,cnt=t.cnt;}
    bool operator < (const pa &t)const{return len*(long long)10000000+cnt<t.len*(long long)10000000+t.cnt;}
    pa(long long x,long long y):len(x),cnt(y){};
    pa(){len=1,cnt=1;}
};
pa dp1[N],dp2[N];
void dfs(long long u,long long fa){
    long long len1=0,len2=0;
    for(long long i=0;i<g[u].size();i++){
        long long v = g[u][i];if(v==fa)continue;

        dfs(v,u);

        if(dp1[u].len<dp1[v].len+1){
            dp1[u]=dp1[v];dp1[u].len++;
        }else if(dp1[u].len==dp1[v].len+1){dp1[u].cnt+=dp1[v].cnt;}

        if(dp1[v].len>len2)len2=dp1[v].len;
        if(len1<len2)swap(len1,len2);

        dp2[u]=max(dp2[u],dp1[u]);
        dp2[u]=max(dp2[u],dp2[v]);
    }
    if(len2==0)return;
    if(len1+len2+1>=dp2[u].len){
        if(len1+len2+1!=dp2[u].len)dp2[u].cnt=0;
        dp2[u].len=len1+len2+1;
        if(len1==len2){
            long long cnt = 0,sum = 0;
            for(long long i=0;i<g[u].size();i++){
                long long v= g[u][i];if(v==fa)continue;

                if(dp1[v].len==len1){
                    sum+=dp1[v].cnt*cnt;
                    cnt+=dp1[v].cnt;
                }
            }
            dp2[u].cnt+=sum;
        }else{
            long long cnt1=0,cnt2=0;
            for(long long i=0;i<g[u].size();i++){
                long long v= g[u][i];if(v==fa)continue;

                if(dp1[v].len==len1){
                    cnt1=dp1[v].cnt;
                }else if(dp1[v].len==len2){
                    cnt2+=dp1[v].cnt;
                }
            }
            dp2[u].cnt+=cnt1*cnt2;
        }
    }
}
signed main(){
     cin>>n;
     for(long long i=1;i<=n;i++) {
        long long x,y;
        cin>>x>>y;
        g[x].push_back(y);g[y].push_back(x);
    }
    dfs(1,0);
    cout<<dp2[1].len-1<<" "<<dp2[1].cnt;
    return 0;
}
