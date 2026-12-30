#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <math.h>
#pragma pack(push,1)
typedef struct{int64_t t;double o,h,l,c;int64_t v;int32_t s;int64_t rv;}Bar;
#pragma pack(pop)
int main(int a,char**v){FILE*f=fopen(v[1],"rb");double pip=atof(v[2]);fseek(f,0,2);long n=(ftell(f)-148)/60;fseek(f,148,0);Bar*b=malloc(n*60);if(fread(b,60,n,f)!=n)return 1;
int Ns[]={24,48};double ks[]={2,2.5,3},ss[]={1,2},ms[]={0,6};int w0[]={19*60,60},w1[]={22*60+30,240},wx[]={23*60+25,355};
for(int in=0;in<2;in++){int N=Ns[in];double*M=calloc(n,8),*S=calloc(n,8),x=0,y=0;
 for(long i=0;i<n;i++){double c=b[i].c-b[0].c;x+=c;y+=c*c;if(i>=N){double q=b[i-N].c-b[0].c;x-=q;y-=q*q;}if(i>=N-1){double m=x/N,q=y/N-m*m;M[i]=m+b[0].c;S[i]=q>0?sqrt(q):0;}}
 for(int ik=0;ik<3;ik++)for(int is=0;is<2;is++)for(int im=0;im<2;im++)for(int w=0;w<2;w++){int cell=in*24+ik*8+is*4+im*2+w;long busy=0;
  for(long i=N;i<n-1;i++){if(b[i].t<1325376000||i<busy||S[i]<=0)continue;int m=(b[i+1].t%86400)/60;if(m<w0[w]||m>=w1[w])continue;int dow=(b[i+1].t/86400+4)%7;if(dow==0||dow==6)continue;
   if(b[i+1].t-b[i-N+1].t>N*300+3600)continue;
   double z=(b[i].c-M[i])/S[i];int s=z<=-ks[ik]?1:z>=ks[ik]?-1:0;if(!s)continue;double e=b[i+1].o,d=(M[i]-e)*s;if(d<=0||d<ms[im]*pip)continue;double tp=M[i],sl=e-s*d*ss[is];
   int64_t day=b[i+1].t/86400;double ex=b[i+1].c;long k;for(k=i+1;k<n;k++){if(b[k].t/86400!=day)break;if(s>0?b[k].l<=sl:b[k].h>=sl){ex=sl;break;}if(s>0?b[k].h>=tp:b[k].l<=tp){ex=tp;break;}ex=b[k].c;if((b[k].t%86400)/60>=wx[w])break;}
   printf("%d %ld %.3f\n",cell,(long)day,(ex-e)*s/pip);busy=k;}}}
return 0;}
