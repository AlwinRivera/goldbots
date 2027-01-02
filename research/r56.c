#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#pragma pack(push,1)
typedef struct{int64_t t;double o,h,l,c;int64_t v;int32_t s;int64_t rv;}Bar;
#pragma pack(pop)
static int news(int m){int w[]={540,930,1020,1260};for(int i=0;i<4;i++)if(m>=w[i]-10&&m<w[i]+10)return 1;return 0;}
int main(int a,char**v){FILE*f=fopen(v[1],"rb");double cost=atof(v[2]);fseek(f,0,2);long n=(ftell(f)-148)/60;fseek(f,148,0);Bar*b=malloc(n*60);if(fread(b,60,n,f)!=n)return 1;
long ds=0,ps=-1,pe=0;
for(long i=300;i<n-1;i++){int64_t d=b[i].t/86400;if(b[i-1].t/86400!=d){ps=ds;pe=i;ds=i;}
 if(b[i].t<1325376000||ps<0||pe-ps<200)continue;int dow=(d+4)%7;if(dow==0||dow==6)continue;if((b[i].t%86400)/60!=120)continue;
 double H=0,L=1e9,TH=0,TL=1e9;for(long k=ps;k<pe;k++){if(b[k].h>H)H=b[k].h;if(b[k].l<L)L=b[k].l;}
 for(long k=ds;k<i;k++){if(b[k].h>TH)TH=b[k].h;if(b[k].l<TL)TL=b[k].l;}
 if(TH>=H||TL<=L){H=0;L=1e9;for(long k=i-288;k<i;k++){if(b[k].h>H)H=b[k].h;if(b[k].l<L)L=b[k].l;}}
 double R=H-L;if(R<=0||b[i].o>=H||b[i].o<=L)continue;
 long end=i;while(end<n-1&&b[end].t/86400==d&&(b[end].t%86400)/60<1380)end++;
 for(int q=0;q<4;q++){double slip=q==2?.005:q==3?.010:0;int done=0;
  long fx[2]={-1,-1};for(long k=i;k<end;k++){if(fx[1]<0&&b[k].h>=H)fx[1]=k;if(fx[0]<0&&b[k].l<=L)fx[0]=k;}
  for(int z0=0;z0<2;z0++){int j=(fx[1]>=0&&(fx[0]<0||fx[1]<=fx[0]))?1-z0:z0;int s=j?1:-1;long x=fx[j];if(x<0)continue;if(q&&done)continue;done=1;
   if(q>=2&&news((b[x].t%86400)/60))continue;
   double lv=s>0?H:L,e=s>0?(b[x].o>lv?b[x].o:lv):(b[x].o<lv?b[x].o:lv);e+=s*slip;double sl=s>0?L:H,tp=lv+s*2*R,ex;long z=x;
   if(s>0?b[x].l<=L:b[x].h>=H)ex=sl;else{long zz=x+2880<n?x+2880:n-1;ex=b[zz].c;z=zz;for(long k=x+1;k<zz;k++){if(s>0?b[k].l<=sl:b[k].h>=sl){ex=s>0?(b[k].o<sl?b[k].o:sl):(b[k].o>sl?b[k].o:sl);z=k;break;}if(s>0?b[k].h>=tp:b[k].l<=tp){ex=tp;z=k;break;}}}
   printf("%c %ld %ld %.5f %.5f\n",'A'+q,(long)d,(long)(b[z].t/86400),((ex-e)*s-cost)/R,cost/R);}}}
return 0;}
