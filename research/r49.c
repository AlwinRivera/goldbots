#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#pragma pack(push,1)
typedef struct{int64_t t;double o,h,l,c;int64_t v;int32_t s;int64_t rv;}Bar;
#pragma pack(pop)
/* price in quote; q = USD per quote unit; units limited by leverage on USD notional base*/
int main(int a,char**v){FILE*f=fopen(v[1],"rb");double sp=atof(v[2]),pip=atof(v[3]),q=atof(v[4]),bu=atof(v[5]);fseek(f,0,2);long n=(ftell(f)-148)/60;fseek(f,148,0);Bar*b=malloc(n*60);if(fread(b,60,n,f)!=n)return 1;
double ds[]={5,10,20,40},fs[]={.5,.8};int Ns[]={96,12};
for(long i=100;i<n-1;i++){if(b[i].t<946684800||b[i].t/86400==b[i-1].t/86400)continue;long d0=b[i].t/86400;int dw=(d0+4)%7;if(dw==0||dw==6)continue;
 for(int x=0;x<16;x++){double d=ds[x/4]*pip,fr=fs[x%4/2];int N=Ns[x%2];double w=5.35;int s=0;double u=0,ref=0,best=0,add=0;/*eq = w + s*u*(p-ref)*q */
  for(long k=i;k<n&&b[k].t/86400==d0;k++){long m=b[k].t%86400;if(m<7200)continue;if(m>=64800){if(s){w+=s*u*(b[k].o-ref)*q;}s=0;break;}
   if(w<.3)break;
   if(!s){double H=0,L=1e9;for(long j=k-N;j<k;j++){if(j<0)continue;if(b[j].h>H)H=b[j].h;if(b[j].l<L)L=b[j].l;}
    if(b[k].h>=H&&b[k].o<H){s=1;ref=H;}else if(b[k].l<=L&&b[k].o>L){s=-1;ref=L;}else continue;
    u=fr*w/((d+sp)*q);double mx=800*w/bu;if(u>mx)u=mx;if(u>6e6)u=6e6;if(u<100)u=100;if(u*(d+sp)*q>w){s=0;break;}w-=u*sp*q;best=ref;add=ref;
    if((s>0?b[k].c-(best-d):(best+d)-b[k].c)<=0){w-=u*d*q;s=0;}continue;}
   double st=best-s*d;double ad=s>0?b[k].l:b[k].h;if(s*(ad-st)<=0){double e=s*(b[k].o-st)<0?b[k].o:st;w+=s*u*(e-ref)*q;s=0;if(w<0)w=0;continue;}
   double ex=s>0?b[k].h:b[k].l;while(s*(ex-best)>=d/2){best+=s*d/2;double E=w+s*u*(best-ref)*q;double nu=fr*E/((d+sp)*q),mx=800*E/bu;if(nu>mx)nu=mx;if(nu>6e6)nu=6e6;if(nu>u){w=E-(nu-u)*sp*q;ref=best;u=nu;}}
  }
  if(w<0)w=0;printf("%d %ld %.2f\n",x,d0,w);}}
return 0;}
