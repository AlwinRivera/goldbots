#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#pragma pack(push,1)
typedef struct{int64_t t;double o,h,l,c;int64_t v;int32_t s;int64_t rv;}Bar;
#pragma pack(pop)
int main(int a,char**v){FILE*f=fopen(v[1],"rb");double cost=atof(v[2]);fseek(f,0,2);long n=(ftell(f)-148)/60;fseek(f,148,0);Bar*b=malloc(n*60);if(fread(b,60,n,f)!=n)return 1;
int S[]={4,8,10,14,18,20};long ds=0,ps=-1,pe=0;
for(long i=300;i<n-1;i++){int64_t d=b[i].t/86400;if(b[i-1].t/86400!=d){ps=ds;pe=i;ds=i;}
 if(b[i].t<946684800||ps<0||pe-ps<200)continue;int dow=(d+4)%7;if(dow==0||dow==6)continue;int m=(b[i].t%86400)/60;
 for(int q=0;q<6;q++){if(m!=S[q]*60)continue;
  double H=0,L=1e9,YH=0,YL=1e9,TH=0,TL=1e9;for(long k=i-288;k<i;k++){if(b[k].h>H)H=b[k].h;if(b[k].l<L)L=b[k].l;}
  for(long k=ps;k<pe;k++){if(b[k].h>YH)YH=b[k].h;if(b[k].l<YL)YL=b[k].l;}for(long k=ds;k<i;k++){if(b[k].h>TH)TH=b[k].h;if(b[k].l<TL)TL=b[k].l;}
  int broken=TH>=YH||TL<=YL;double R=H-L;if(R<=0||b[i].o>=H||b[i].o<=L)continue;
  for(int s=-1;s<=1;s+=2){double e=s>0?H:L;long x=-1;for(long k=i;k<i+288&&k<n;k++)if(s>0?b[k].h>=e:b[k].l<=e){x=k;break;}if(x<0)continue;
   double r=-99;if(s>0?b[x].l<=L:b[x].h>=H)r=-1;else{long z=x+2880<n?x+2880:n-1;for(long k=x+1;k<z;k++){if(s>0?b[k].l<=L:b[k].h>=H){r=-1;break;}if(s>0?b[k].h>=e+2*R:b[k].l<=e-2*R){r=2;break;}}if(r<-90)r=(b[z].c-e)*s/R;}
   printf("%ld %d %d %.5f %.5f\n",(long)d,S[q],broken,r-cost/R,cost/R);}}}
return 0;}
