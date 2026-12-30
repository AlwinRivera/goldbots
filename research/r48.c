#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#pragma pack(push,1)
typedef struct{int64_t t;double o,h,l,c;int64_t v;int32_t s;int64_t rv;}Bar;
#pragma pack(pop)
int main(int a,char**v){FILE*f=fopen(v[1],"rb");double sp=atof(v[2]);fseek(f,0,2);long n=(ftell(f)-148)/60;fseek(f,148,0);Bar*b=malloc(n*60);if(fread(b,60,n,f)!=n)return 1;
int Ns[]={12,24,48,96};double rs[]={2,3};
for(int in=0;in<4;in++)for(int ir=0;ir<2;ir++){int N=Ns[in];double rr=rs[ir],H=0,L=0;long armed=-1;
 for(long i=N;i<n-1;i++){if(b[i].t<1325376000)continue;int hr=(b[i].t%86400)/3600,dow=(b[i].t/86400+4)%7;
  if(dow==0||dow==6||hr<2||hr>=22){armed=-1;continue;}
  if(armed<0||i-armed>=12){H=0;L=1e9;for(long k=i-N;k<i;k++){if(b[k].h>H)H=b[k].h;if(b[k].l<L)L=b[k].l;}if(b[i].o>=H||b[i].o<=L){armed=-1;continue;}armed=i;}
  int up=b[i].h>=H,dn=b[i].l<=L;if(!up&&!dn)continue;double R=H-L;int s=up?1:-1;double e=s>0?H:L,sl=s>0?L:H,tp=e+s*rr*R,r=0;long k=i;
  if(up&&dn)r=-1;else for(k=i+1;k<n;k++){if(s>0?b[k].l<=sl:b[k].h>=sl){r=-1;break;}if(s>0?b[k].h>=tp:b[k].l<=tp){r=rr;break;}}
  if(in==3&&ir==0)printf("%ld %ld %.4f %.5f\n",(long)b[i].t,(long)b[k<n?k:n-1].t,r-sp/R,R);armed=-1;i+=11;}}
return 0;}
