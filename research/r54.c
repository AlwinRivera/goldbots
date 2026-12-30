#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#pragma pack(push,1)
typedef struct{int64_t t;double o,h,l,c;int64_t v;int32_t s;int64_t rv;}Bar;
#pragma pack(pop)
int main(int a,char**v){FILE*f=fopen(v[1],"rb");double sp=atof(v[2]),bu=atof(v[3]);int runs=atoi(v[4]);fseek(f,0,2);long n=(ftell(f)-148)/60;fseek(f,148,0);Bar*b=malloc(n*60);if(fread(b,60,n,f)!=n)return 1;srand(54);
double g[]={10,20,95,1000,1e4,1e5};long N=0,day[6]={0},ev[6]={0},lt1=0;double sumd=0,flips=0,fd=0,tw=0;long nw=0,wins=0,tot=0;double *ends=malloc(8*8000L*runs);
for(long i=300;i<n-3000;i++){if(b[i].t<1325376000||b[i].t/86400==b[i-1].t/86400)continue;long d0=b[i].t/86400;int dw=(d0+4)%7;if(dw==0||dw==6)continue;
 for(int r=0;r<runs;r++){double w=5.23,mx=w,wd=-1,md=w;long k=i;int fl=0;
  while(k<n&&w<1e5){long m=b[k].t%86400;int dwk=(b[k].t/86400+4)%7;if(wd<0&&(b[k].t/86400>d0||m>=42300)){wd=w;md=mx;fd+=fl;}
   if(dwk==0||dwk==6||m<7200||m>=79200){k++;continue;}
   double lev=w<=4e4?1000:w<=8e4?500:200,u=.95*w*lev/bu;if(u>6e6)u=6e6;u=((long)(u/10))*10;if(u<100)break;
   double up=w/u,dn=.8*w/u;if(dn<=sp*1.05)break;int s=rand()&1024?1:-1;double e=b[k].o;/*bid*/double tp=s>0?e+sp+up:e-up-sp,sl=s>0?e+sp-dn:e+dn-sp;long j=k;int res=0;
   for(;j<n;j++){if(s>0?b[j].l<=sl:b[j].h>=sl){res=-1;break;}if(s>0?b[j].h>=tp:b[j].l<=tp){res=1;break;}}
   if(!res)break;tot++;fl++;if(res>0){w+=w;wins++;}else w-=.8*w;tw+=(b[j].t-b[k].t)/3600.;nw++;if(wd<0&&(b[j].t/86400>d0||b[j].t%86400>=42300)){/*still open at 17:45*/wd=res>0?w:w;md=w>mx?w:mx;fd+=fl;}
   if(w>mx)mx=w;k=j+1;}
  if(wd<0){wd=w;md=mx;fd+=fl;}
  ends[N++]=wd;sumd+=wd;if(wd<1)lt1++;for(int q=0;q<6;q++){if(wd>=g[q])day[q]++;if(mx>=g[q])ev[q]++;}}}
printf("runs %ld win rate %.1f%% avg flip %.1fh flips by 5:45PM %.1f avg $%.2f under$1 %.0f%%\n",N,100.*wins/tot,tw/nw,fd/N,sumd/N,100.*lt1/N);
for(int q=0;q<6;q++)printf(" >=$%.0f: today 1 in %.0f, ever 1 in %.0f (%ld)\n",g[q],day[q]?(double)N/day[q]:0,ev[q]?(double)N/ev[q]:0,ev[q]);return 0;}
