#include<cstdio>
#include<cstdarg>
int my_scanf(const char* fmt,...)
{
    constexpr int ret=0;
    va_list args;
    va_start(args,fmt);
    vscanf(fmt,args);
    va_end(args);
    return ret;
}
int main()
{
    int a;
    my_scanf("%d",&a);
    printf("%d",a);
    return 0;
}
