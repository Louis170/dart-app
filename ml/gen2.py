import numpy as np,cv2
import gen as G
G.ND=36;ND=36
def dartset(R):
    p=np.zeros(ND,np.float32);p[:33]=0;q=np.zeros(33,np.float32)
    p[7]=R.uniform(18,34);p[8]=R.uniform(38,58);p[9]=R.uniform(26,56);p[10]=R.uniform(28,46);p[11]=R.uniform(2.7,4.4);p[12]=R.uniform(1.8,3.3);p[13]=R.uniform(13,23);p[14]=R.randint(4)
    m=R.rand();base=R.uniform(.35,.9);p[15:18]=[base]*3 if m<.4 else [base*.3]*3 if m<.55 else [.82,.64,.32] if m<.63 else np.clip(R.uniform(.35,.95)*np.array([1,.45,.52])*R.uniform(.85,1.15,3),0,1) if m<.8 else R.rand(3)
    p[29]=R.uniform(.15,.95);col=lambda:R.rand(3) if R.rand()<.5 else np.array([[.05]*3,[.95]*3,[.8,.05,.08],[.1,.2,.7],[.1,.1,.1],[.5,.5,.5]][R.randint(6)])
    p[18:21]=col() if R.rand()<.5 else [R.uniform(.03,.3)]*3;p[21:24]=col();p[24:27]=col();p[27]=R.choice([0,1,2,3,4,5,6,7,7,7,7]);p[28]=R.uniform(3,16)
    if p[27]==7 and R.rand()<.6:p[21:24]=[R.uniform(.03,.35)]*3;p[24:27]=[R.uniform(.6,1)]*3
    p[30:33]=R.uniform(.2,1.05)*np.array([1,R.uniform(.95,1.02),R.uniform(.92,1.03)]) ;p[33]=1 if R.rand()<.65 else R.uniform(.25,.8);p[34]=R.uniform(1,5);p[35]=R.uniform(.7,1.25);return p
G.dartset=dartset
def point(R,near=None):
    if near is not None and R.rand()<.45:return near+R.normal(0,R.choice([3,7,20]),2)
    u=R.rand();a=R.rand()*6.2832
    if u<.30:r=R.choice([R.uniform(97,109),R.uniform(160,172),R.uniform(0,17)])
    elif u<.52:return np.array([0,103])+R.normal(0,26,2)
    elif u<.68:r=R.uniform(170,232)           # schwarzer Ring, also daneben
    else:r=170*np.sqrt(R.rand())
    return np.array([r*np.cos(a),r*np.sin(a)])
G.point=point
def scene(seed):
    S=G.scene(seed);R=S['R']
    if R.rand()<.45:                          # deutlich schraeger Blick, lange Darts im Bild
        az=np.radians(R.choice([-1,1])*R.uniform(20,62));el=np.radians(R.uniform(-45,50) if R.rand()<.6 else R.normal(0,12));D=R.uniform(700,3200);ppb=R.uniform(330,1100);k=S['cam'][3]
        S['cam']=[D*np.sin(az)*np.cos(el),D*np.sin(el),D*np.cos(az)*np.cos(el),451/ppb/D*R.uniform(.45,1.2)]
        p=S['new'];d=p[3:6]/np.linalg.norm(p[3:6]);X=np.array([p[0],p[1],0])+d*(p[7]+p[8]+p[9]+p[10]);C=np.array(S['cam'][:3]);S['tail']=(C+(X-C)*(C[2]/(C[2]-X[2])))[:2]
    S['neg']=R.rand()<.11;S['deg']=dict(res=1/np.exp(R.uniform(np.log(.45),np.log(2.4))) if R.rand()<.75 else 9,chroma=R.rand()<.5,bloom=R.uniform(0,.8) if R.rand()<.45 else 0,halo=R.uniform(.5,2.2) if R.rand()<.45 else 0,q=int(R.uniform(25,95)),wash=R.uniform(0,.25) if R.rand()<.4 else 0,moire=R.uniform(0,.06) if R.rand()<.3 else 0,cs=int(R.randint(1<<30)))
    S['extra']=[] if R.rand()<.72 else [(R.choice(['cursor','text','blob','bar']),R.uniform(-215,215,2),R.uniform(.7,1.8),R.randint(1<<30),R.rand()<.75) for _ in range(R.randint(1,3))]
    return S
def overlay(S,im,which,cx,cy,mm):
    N=im.shape[0]
    for kind,p,sc,sd,only in S['extra']:
        if which==0 and only:continue
        r=np.random.RandomState(sd);f=lambda x,y:(int(round((N/2+(p[0]+x*sc-cx)/mm)*16)),int(round((N/2-(p[1]-y*sc-cy)/mm)*16)));c=tuple(float(int(v*255)) for v in (r.uniform(.75,1,3) if r.rand()<.7 else r.rand(3)))
        if kind=='cursor':
            P=np.array([f(*q) for q in((0,0),(0,17),(4,13.2),(6.6,19),(9.4,17.8),(6.8,12.2),(12,12))],np.int32);cv2.fillPoly(im,[P],c,cv2.LINE_AA,4);cv2.polylines(im,[P],True,(12,12,12),max(1,int(.8/mm)),cv2.LINE_AA,4)
        elif kind=='text':
            q=f(0,0);cv2.putText(im,''.join(r.choice(list('ABCDEFGHIKLMNOPRSTUW0123456789:'),r.randint(2,9))),(q[0]//16,q[1]//16),0,sc*.35/mm,c,max(1,int(1.2/mm)),cv2.LINE_AA)
        elif kind=='blob':cv2.ellipse(im,(f(0,0)[0]//16,f(0,0)[1]//16),(int(r.uniform(3,40)/mm),int(r.uniform(3,22)/mm)),r.uniform(0,180),0,360,c,-1,cv2.LINE_AA)
        else:
            w,h=r.uniform(20,160),r.uniform(6,30);a,b=f(0,0),f(w,h);cv2.rectangle(im,(a[0]//16,a[1]//16),(b[0]//16,b[1]//16),c,-1)
    return im
def degrade(im,d,mm,k):
    """schlechtes Video nachahmen: wenig Aufloesung, Kompression, Ueberstrahlen, Schaerfe-Saeume"""
    N=im.shape[0];im=im.astype(np.float32)/255
    if d['bloom']:
        h=np.clip(im-.72,0,1);im=np.clip(im+cv2.GaussianBlur(h,(0,0),1.1/mm)*d['bloom']*2.2,0,1)
    if d['wash']:im=im*(1-d['wash'])+d['wash']*np.array([.32,.38,.42],np.float32)
    if d['moire']:
        r=np.random.RandomState(d['cs']+k);y,x=np.mgrid[:N,:N].astype(np.float32)*mm;a,b=r.uniform(.3,2.4,2);im=im*(1+d['moire']*np.sin(a*x+b*y+r.uniform(0,6)))[...,None]
    r_=1/mm/d['res'] if d['res']<8 else 1     # Pixel des Videos in mm -> Faktor
    if r_>1.15:
        n=max(12,int(N/r_));im=cv2.resize(cv2.resize(im,(n,n),interpolation=cv2.INTER_AREA),(N,N),interpolation=cv2.INTER_CUBIC)
    if d['halo']:im=im+(im-cv2.GaussianBlur(im,(0,0),.75*max(1,r_)))*d['halo']
    u=(np.clip(im,0,1)*255).astype(np.uint8)
    if d['chroma']:
        t=cv2.cvtColor(u,cv2.COLOR_RGB2YCrCb);s=max(2,int(N/max(2,2*r_)));t[...,1:]=cv2.resize(cv2.resize(t[...,1:],(s,s),interpolation=cv2.INTER_AREA),(N,N),interpolation=cv2.INTER_LINEAR);u=cv2.cvtColor(t,cv2.COLOR_YCrCb2RGB)
    if d['q']<90:u=cv2.imdecode(cv2.imencode('.jpg',u,[1,d['q']])[1],1)
    return u
def pair(S,N,cx,cy,mm,spp=3,k=0):
    R=np.random.RandomState((S['seed']*7+k+1)%(2**31));o=S['off'];s=S['shift']
    a=G.ren(S['tex'],S['old'],S['L'],S['amb'],S['cam'],N,cx+o[0],cy+o[1],mm,spp,S['seed']*2+1);nw=S['old2'] if S['neg'] else np.vstack([S['old2'],S['new'][None]]);b=G.ren(S['tex'],nw,S['L'],S['amb'],S['cam'],N,cx+o[0]+s[0],cy+o[1]+s[1],mm,spp,S['seed']*2+2)
    a=G.post(S,a,0,R);b=G.post(S,b,1,R);f=lambda i,w:np.ascontiguousarray(i,np.uint8)
    if S['extra']:
        a=overlay(S,np.ascontiguousarray(a),0,cx,cy,mm);b=overlay(S,np.ascontiguousarray(b),1,cx,cy,mm)
    a=degrade(a,S['deg'],mm,0);b=degrade(b,S['deg'],mm,1);return a,b,S['tip']-o-s,S['tail']-o-s
def center(R,t,tl):
    """irgendwo auf dem Dart, denn so findet ihn spaeter auch die App"""
    d=tl-t;L=np.hypot(*d);u=R.uniform(0,min(1,105/max(L,1)));return t+d*u+R.normal(0,9,2)
if __name__=='__main__':
    import time,sys;t0=time.time();T=[];sd=int(sys.argv[1]) if len(sys.argv)>1 else 5000
    for i in range(24):
        S=scene(sd+i);_,_,t,tl=S['deg'],0,S['tip']-S['off']-S['shift'],S['tail']-S['off']-S['shift'];c=center(S['R'],t,tl);a,b,t,tl=pair(S,128,*c,1.25);q=pair(S,96,*(t+S['R'].normal(0,4,2)),.5,k=3)[1]
        g=lambda p:(int((64+(p[0]-c[0])/1.25)*2),int((64-(p[1]-c[1])/1.25)*2));A,B=cv2.resize(a,(256,256)),cv2.resize(b,(256,256));C=B.copy()
        if not S['neg']:cv2.line(C,g(t),g(tl),(255,255,0),1);cv2.circle(C,g(t),4,(0,255,255),1)
        T.append(np.hstack([A,B,C,cv2.resize(q,(256,256))]))
    print((time.time()-t0)/24);cv2.imwrite('/tmp/g2.jpg',np.vstack([np.hstack(T[i:i+2]) for i in range(0,16,2)])[...,::-1])
