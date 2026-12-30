#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#pragma pack(push,1)
typedef struct{int64_t t;double o,h,l,c;int64_t v;int32_t s;int64_t rv;}Bar;
#pragma pack(pop)
int main(int a,char**v){FILE*f=fopen(v[1],"rb");double sp=atof(v[2]);fseek(f,0,2);long n=(ftell(f)-148)/60;fseek(f,148,0);Bar*b=malloc(n*60);if(fread(b,60,n,f)!=n)return 1;
for(long i=96;i<n-1;i++){if(b[i].t<1325376000||b[i].t%3600)continue;int hr=(b[i].t%86400)/3600,dow=(b[i].t/86400+4)%7;if(dow==0||dow==6||hr<2||hr>=22)continue;
 double H=0,L=1e9;for(long k=i-96;k<i;k++){if(b[k].h>H)H=b[k].h;if(b[k].l<L)L=b[k].l;}double e=b[i].o,W=H-L;if(W<=0)continue;int up=e-L>H-e;
 for(int m=0;m<2;m++){int s=(up^m)?1:-1;double d=s>0?e-L:H-e;if(d<.4*W)d=.4*W;double r=-9;for(long k=i;k<n&&k<i+2880;k++){if(s>0?b[k].l<=e-d:b[k].h>=e+d){r=-1;break;}if(s>0?b[k].h>=e+2*d:b[k].l<=e-2*d){r=2;break;}}if(r<-5)r=0;
  printf("%d %ld %.4f %.4f\n",m,(long)(b[i].t/86400),r-sp/d,sp/d);}}
return 0;}
