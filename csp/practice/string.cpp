#include<bits/stdc++.h>
using namespace std;
int main() {
    char a[10];
    for (int i=0;i<3;i++) {
        a[i]=getchar();
    }
    a[3]='\0';
    puts(a);
    memset(a,2,sizeof(a));
    int a_int;
    sscanf(a,"%d",&a_int);
    printf("%d\n",a_int);
    a_int++;
    sprintf(a,"%d",a_int);
    puts(a);
    return 0;
}