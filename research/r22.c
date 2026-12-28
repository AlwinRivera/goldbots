#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <math.h>
#pragma pack(push,1)
typedef struct { int64_t t; double o,h,l,c; int64_t v; int32_t s; int64_t rv; } Bar;
#pragma pack(pop)
int main(int argc,char**argv){
  const char* f=argv[1]; double cost=atof(argv[2]); int tf=atoi(argv[3]); /* minutes */
  FILE* fp=fopen(f,"rb"); fseek(fp,0,SEEK_END); long sz=ftell(fp); long n=(sz-148)/60; fseek(fp,148,SEEK_SET);
  Bar* b=malloc(n*sizeof(Bar)); fread(b,60,n,fp); fclose(fp);
  long s0=0; while(s0<n && b[s0].t<1325376000) s0++;
  /* build tf-bar boundaries: index of first M5 bar in each tf bucket */
  long* bs=malloc(n*sizeof(long)); long nb=0; int64_t lastk=-1;
  for(long i=s0;i<n;i++){ int64_t k=b[i].t/(tf*60); if(k!=lastk){bs[nb++]=i; lastk=k;} }
  double sum[3]={0},sq[3]={0},cnt[3]={0},sum2=0; long cap=12*24*5;
  for(long q=1;q+1<nb;q++){
    long p0=bs[q-1],p1=bs[q],e1=bs[q+1];
    double H=-1e9,L=1e9; for(long i=p0;i<p1;i++){ if(b[i].h>H)H=b[i].h; if(b[i].l<L)L=b[i].l; }
    double R=H-L; if(R<=0) continue;
    if(b[p1].o>=H||b[p1].o<=L) continue;
    for(int side=-1;side<=1;side+=2){
      double e=side>0?H:L, sl=side>0?L:H, tp=e+side*2*R; long fi=-1;
      for(long i=p1;i<e1;i++){ if((side>0&&b[i].h>=e)||(side<0&&b[i].l<=e)){fi=i;break;} }
      if(fi<0) continue;
      double r; if((side>0&&b[fi].l<=sl)||(side<0&&b[fi].h>=sl)) r=-R; else {
        r=NAN; long end=fi+cap<n?fi+cap:n-1;
        for(long i=fi+1;i<end;i++){
          if(side>0){ if(b[i].l<=sl){r=-R;break;} if(b[i].h>=tp){r=2*R;break;} }
          else { if(b[i].h>=sl){r=-R;break;} if(b[i].l<=tp){r=2*R;break;} } }
        if(isnan(r)) r=(b[end].c-e)*side; }
      double x=(r-cost)/R; int half=b[fi].t<1546300800?1:2;
      sum[0]+=x;sq[0]+=x*x;cnt[0]++; sum[half]+=x;cnt[half]++; sum2+=(r-2*cost)/R;
    }
  }
  double m=sum[0]/cnt[0], sd=sqrt(sq[0]/cnt[0]-m*m);
  printf("n %.0f avg %+.4fR t %.2f halves %+.4f/%+.4f 2x %+.4f\n",cnt[0],m,m/sd*sqrt(cnt[0]),sum[1]/cnt[1],sum[2]/cnt[2],sum2/cnt[0]);
  return 0; }
