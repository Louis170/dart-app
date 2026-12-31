// Fast ray tracer: rays go from camera through board-plane points, so output is already rectified.
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
typedef struct{float x,y,z;}V;
static inline V v(float a,float b,float c){V r={a,b,c};return r;}
static inline V add(V a,V b){return v(a.x+b.x,a.y+b.y,a.z+b.z);}
static inline V sub(V a,V b){return v(a.x-b.x,a.y-b.y,a.z-b.z);}
static inline V mul(V a,float s){return v(a.x*s,a.y*s,a.z*s);}
static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V crs(V a,V b){return v(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
static inline V nrm(V a){return mul(a,1.f/sqrtf(dot(a,a)+1e-12f));}
typedef struct{uint32_t s;}R;
static inline float rnd(R*r){r->s^=r->s<<13;r->s^=r->s>>17;r->s^=r->s<<5;return (r->s>>8)*(1.f/16777216.f);}
static inline float gss(R*r){float a=rnd(r)+1e-7f,b=rnd(r);return sqrtf(-2*logf(a))*cosf(6.2831853f*b);}
// dart params (floats): 0-2 entry point(z=0), 3-5 dir, 6 roll, 7 lp,8 lb,9 ls,10 lf, 11 rb,12 rs, 13 fw, 14 shape,
// 15-17 barrel,18-20 shaft,21-23 fl1,24-26 fl2, 27 pattern,28 patscale,29 metal, 30-32 point col
#define ND 38
static __thread float gU=0;
typedef struct{V o,d,u,w;float r[5],a[6];const float*p;float rad;}D;
static void mk(D*q,const float*p){q->o=v(p[0],p[1],p[2]);q->d=nrm(v(p[3],p[4],p[5]));V h=fabsf(q->d.x)<.8?v(1,0,0):v(0,1,0);
 V u=nrm(crs(q->d,h)),w=crs(q->d,u);float c=cosf(p[6]),s=sinf(p[6]);q->u=add(mul(u,c),mul(w,s));q->w=crs(q->d,q->u);
 q->a[0]=0;q->a[1]=p[7];q->a[2]=q->a[1]+p[8];q->a[3]=q->a[2]+p[9];q->a[4]=q->a[3]+p[10];
 q->r[0]=p[35];q->r[1]=p[11];q->r[2]=p[12];q->p=p;q->rad=p[13]+3;}
static inline float clampf(float x,float a,float b){return x<a?a:x>b?b:x;}
// returns t or 1e9
static float hit(const D*q,V o,V d,V*n,V*col,float*spec,int any){
 // bounding: closest approach between ray and axis
 V w0=sub(o,q->o);float b=dot(d,q->d),dd=dot(d,w0),e=dot(q->d,w0),den=1-b*b;
 float sc=den>1e-5f?(e-b*dd)/den:0;sc=clampf(sc,0,q->a[4]);
 V pa=add(q->o,mul(q->d,sc));V w1=sub(pa,o);float t0=dot(w1,d);V c=sub(w1,mul(d,t0));if(dot(c,c)>q->rad*q->rad)return 1e9f;
 float best=1e9f;
 // cylinders
 V dp=sub(d,mul(q->d,b)),op=sub(w0,mul(q->d,e));float A=dot(dp,dp),B=dot(dp,op),C0=dot(op,op);
 for(int i=0;i<3;i++){float r=q->r[i];float disc=B*B-A*(C0-r*r);if(disc<=0||A<1e-9f)continue;float t=(-B-sqrtf(disc))/A;if(t<=1e-3f||t>=best)continue;
  float s=e+b*t;float lo=q->a[i],hi=i==2?q->a[3]+q->p[10]*.5f:q->a[i+1];
  if(s<lo||s>hi){ // cap facing the ray
   float cap=b>0?lo:hi;if(fabsf(b)<1e-5f)continue;float tc=(cap-e)/b;if(tc<=t||tc<1e-3f||tc>=best)continue;V x=add(op,mul(dp,tc));if(dot(x,x)>r*r)continue;
   best=tc;if(any)return tc;*n=b>0?mul(q->d,-1):q->d;
  }else{best=t;if(any)return t;*n=nrm(add(op,mul(dp,t)));}
  const float*p=q->p;
  if(i==0){*col=v(p[30],p[31],p[32]);*spec=.6f;}
  else if(i==1){float g=1-p[37]*(.5f-.5f*sinf(s*p[36]));if(p[37]>.3f&&s>q->a[2]-9&&s<q->a[2]-1)g=.45f;*col=mul(v(p[15],p[16],p[17]),g);*spec=p[29];}
  else{*col=v(p[18],p[19],p[20]);*spec=.25f;}
 }
 // fins
 for(int k=0;k<2;k++){V nn=k?q->u:q->w,uu=k?q->w:q->u;float dn=dot(d,nn);if(fabsf(dn)<1e-6f)continue;float t=-dot(w0,nn)/dn;if(t<1e-3f||t>=best)continue;
  float s=e+b*t-q->a[3];if(s<0||s>q->p[10])continue;float y=dot(w0,uu)+t*dot(d,uu);float f=s/q->p[10],W=q->p[13];int sh=(int)q->p[14];
  float lim=sh==0?W*fminf(1,f*2.2f)*(f>.8f?1-(f-.8f)*1.2f:1):sh==1?W*sqrtf(fmaxf(0,1-(2*f-1)*(2*f-1))):sh==2?W*fminf(1,f*1.3f):W*.7f*fminf(1,f*3);
  if(fabsf(y)>lim)continue;if(gU>q->p[33]&&!(fabsf(y)>lim-1.2f))continue;best=t;if(any)return t;*n=dn>0?mul(nn,-1):nn;*spec=.15f;const float*p=q->p;int pt=(int)p[27];float ps=p[28];
  int m=0;if(pt==1)m=((int)floorf(s/ps))&1;else if(pt==2)m=((int)floorf(fabsf(y)/ps))&1;else if(pt==3)m=((int)floorf((s+y)/ps))&1;else if(pt==4)m=fabsf(y)<ps*.5f||fabsf(s-p[10]*.5f)<ps*.5f;else if(pt==5)m=(k^(y>0));else if(pt==6)m=(((int)floorf(s/ps))^((int)floorf((y+90)/ps)))&1;
  else if(pt==7){float bw=p[34];if(fabsf(y)<lim-bw&&s>bw&&s<p[10]-bw){float g=sinf(s*1.9f/ps*3+p[6]*9)*cosf(y*2.3f/ps*3+p[6]*5)+.6f*sinf((s+y)*4.1f/ps+p[6]*3)+.5f*cosf((s-y*1.7f)*3.3f/ps);m=g>-.25f;}}
  *col=m?v(p[24],p[25],p[26]):v(p[21],p[22],p[23]);}
 return best;}
// lights: n x 8: x,y,z, r,g,b, radius(ring/area), type(0 sphere jitter,1 ring around board z)
// cam: x,y,z, blur (camera angular sigma), out size n, cx,cy (mm), mm/px
void render(const uint8_t*tex,int ts,float tmm,const float*darts,int nd,const float*L,int nl,const float*amb,const float*cam,int N,float cx,float cy,float mm,int spp,uint32_t seed,float*out){
 D q[12];for(int i=0;i<nd;i++)mk(q+i,darts+i*ND);R r={seed*2654435761u|1};V C=v(cam[0],cam[1],cam[2]);V fw=nrm(mul(C,-1));V rt=nrm(crs(fw,v(0,1,0)));V up=crs(rt,fw);
 for(int y=0;y<N;y++)for(int x=0;x<N;x++){V acc=v(0,0,0);
  for(int s=0;s<spp;s++){float px=cx+(x+rnd(&r)-N*.5f)*mm,py=cy-(y+rnd(&r)-N*.5f)*mm;V d=nrm(sub(v(px,py,0),C));
   d=nrm(add(d,add(mul(rt,gss(&r)*cam[3]),mul(up,gss(&r)*cam[3]))));if(d.z>-1e-3f)continue;
   float tb=-C.z/d.z;V n=v(0,0,1),col;float spec=0.03f,t=tb;int hd=0;V n2,c2;float s2;gU=rnd(&r);
   for(int i=0;i<nd;i++){float h=hit(q+i,C,d,&n2,&c2,&s2,0);if(h<t){t=h;n=n2;col=c2;spec=s2;hd=1;}}
   V P=add(C,mul(d,t));
   if(!hd){float u=(P.x/tmm+ts*.5f)-.5f,w=(ts*.5f-P.y/tmm)-.5f;int iu=(int)clampf(floorf(u),0,ts-2),iw=(int)clampf(floorf(w),0,ts-2);float fu=clampf(u-iu,0,1),fv=clampf(w-iw,0,1);const uint8_t*a=tex+3*(iw*ts+iu),*b=a+3*ts;float c[3];
    for(int k=0;k<3;k++){c[k]=((a[k]*(1-fu)+a[k+3]*fu)*(1-fv)+(b[k]*(1-fu)+b[k+3]*fu)*fv)/255.f;}col=v(c[0],c[1],c[2]);}
   col=v(col.x*col.x,col.y*col.y,col.z*col.z);float ao=1;V e=v(amb[0]*ao,amb[1]*ao,amb[2]*ao);V sp=v(0,0,0);
   for(int l=0;l<nl;l++){const float*g=L+8*l;V lp;if(g[7]>.5f){float a=6.2831853f*rnd(&r);lp=v(g[6]*cosf(a),g[6]*sinf(a),g[2]);}else lp=add(v(g[0],g[1],g[2]),v(gss(&r)*g[6],gss(&r)*g[6],gss(&r)*g[6]*.3f));
    V ld=sub(lp,P);float dist=sqrtf(dot(ld,ld));ld=mul(ld,1/dist);float nl_=dot(n,ld);if(hd)nl_=fabsf(nl_)*.3f+fmaxf(nl_,0)*.7f;if(nl_<=0)continue;
    V so=add(P,mul(ld,.6f));int sh=0;for(int i=0;i<nd&&!sh;i++){float h=hit(q+i,so,ld,0,0,0,1);if(h<dist)sh=1;}if(sh)continue;
    float at=g[7]>.5f?1:1;e=add(e,mul(v(g[3],g[4],g[5]),nl_*at));V hv=nrm(sub(ld,d));float k=powf(fmaxf(0,dot(n,hv)),40)*spec*2.5f;sp=add(sp,mul(v(g[3],g[4],g[5]),k));}
   acc=add(acc,add(v(col.x*e.x,col.y*e.y,col.z*e.z),sp));}
  float*o=out+3*(y*N+x);o[0]=acc.x/spp;o[1]=acc.y/spp;o[2]=acc.z/spp;}
}
