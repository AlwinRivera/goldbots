#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <math.h>
#pragma pack(push,1)
typedef struct{int64_t t;double o,h,l,c;int64_t v;int32_t s;int64_t rv;}Bar;
#pragma pack(pop)
Bar*b;long n;
int dir(int r,long i){/*uses bars < i*/double c=b[i-1].c;if(r==0)return rand()&1024?1:-1;
 if(r>=1&&r<=6){int L=r<=2?1:r<=4?12:96;double d=c-b[i-L].o;if(d==0)return 0;int s=d>0?1:-1;return r%2?s:-s;}
 if(r==7){double H=0,L=1e9;for(long k=i-13;k<i-1;k++){if(b[k].h>H)H=b[k].h;if(b[k].l<L)L=b[k].l;}return c>H?1:c<L?-1:0;}
 if(r==8){double m=0,q=0;for(long k=i-20;k<i;k++)m+=b[k].c;m/=20;for(long k=i-20;k<i;k++)q+=(b[k].c-m)*(b[k].c-m);q=sqrt(q/20);return c>m+2.5*q?-1:c<m-2.5*q?1:0;}
 if(r==9){double H=0,L=1e9;for(long k=i-25;k<i-1;k++){if(b[k].h>H)H=b[k].h;if(b[k].l<L)L=b[k].l;}if(b[i-1].h>H&&c<H)return -1;if(b[i-1].l<L&&c>L)return 1;return 0;}return 0;}
int main(int a,char**v){FILE*f=fopen(v[1],"rb");double sp=.00011;fseek(f,0,2);n=(ftell(f)-148)/60;fseek(f,148,0);b=malloc(n*60);if(fread(b,60,n,f)!=n)return 1;srand(5);
char*nm[]={"random","follow last 5 min","fade last 5 min","follow last hour","fade last hour","follow last 8h","fade last 8h","1h breakout","fade 2.5SD stretch","ICT sweep reversal"};double T[]={.00134,.0004},S[]={.00107,.00033},be[]={.444,.455};
for(int z=0;z<2;z++)for(int r=0;r<10;r++){long N[2]={0},W[2]={0};double hrs=0;
 for(long i=300;i<n-1;i++){if(b[i].t<1325376000)continue;int m=(b[i].t%86400)/60,dw=(b[i].t/86400+4)%7;if(dw==0||dw==6||m<60||m>=1420)continue;int s=dir(r,i);if(!s)continue;double e=b[i].o,tp=s>0?e+sp+T[z]:e-T[z]-sp,sl=s>0?e+sp-S[z]:e+S[z]-sp;long k=i;int w=-1;for(;k<n;k++){if(s>0?b[k].l<=sl:b[k].h>=sl){w=0;break;}if(s>0?b[k].h>=tp:b[k].l<=tp){w=1;break;}}if(w<0)break;int h=b[i].t>=1546300800;N[h]++;W[h]+=w;hrs+=(b[k].t-b[i].t)/3600.;i=k;}
 double p0=(double)W[0]/N[0],p1=(double)W[1]/N[1],p=(double)(W[0]+W[1])/(N[0]+N[1]);printf("%s %-20s flips %6ld win %.1f%% (12-18 %.1f%% t%+.1f | 19-26 %.1f%% t%+.1f) avg per flip %+.1f%% of balance, %.1fh\n",z?"30/25 ":"100/80",nm[r],N[0]+N[1],100*p,100*p0,(p0-be[z])/sqrt(be[z]*(1-be[z])/N[0]),100*p1,(p1-be[z])/sqrt(be[z]*(1-be[z])/N[1]),z?100*(p*.3-(1-p)*.25):100*(p-(1-p)*.8),hrs/(N[0]+N[1]));}
return 0;}
