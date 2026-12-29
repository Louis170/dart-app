import numpy as np,ctypes,cv2,os
H=os.path.dirname(os.path.abspath(__file__));lib=ctypes.CDLL(H+'/librender.so')
F=ctypes.POINTER(ctypes.c_float);fp=lambda a:a.ctypes.data_as(F)
B=np.load(H+'/boards.npy',mmap_mode='r');ND=33
def ren(tex,darts,L,amb,cam,N,cx,cy,mm,spp,seed):
    d=np.ascontiguousarray(darts,np.float32).reshape(-1,globals()["ND"]);L=np.ascontiguousarray(L,np.float32);out=np.empty((N,N,3),np.float32)
    lib.render(tex.ctypes.data_as(ctypes.c_void_p),1040,ctypes.c_float(.5),fp(d),len(d),fp(L),len(L),fp(np.asarray(amb,np.float32)),fp(np.asarray(cam,np.float32)),N,ctypes.c_float(cx),ctypes.c_float(cy),ctypes.c_float(mm),spp,ctypes.c_uint32(seed),fp(out));return out
def dartset(R):
    p=np.zeros(ND,np.float32);p[7]=R.uniform(20,34);p[8]=R.uniform(40,56);p[9]=R.uniform(28,56);p[10]=R.uniform(30,46);p[11]=R.uniform(2.9,4.1);p[12]=R.uniform(1.9,3.2);p[13]=R.uniform(14,23);p[14]=R.randint(4)
    m=R.rand();base=R.uniform(.35,.8);p[15:18]=[base]*3 if m<.55 else [base*.35]*3 if m<.75 else ([.8,.62,.3] if m<.88 else R.rand(3))
    p[29]=R.uniform(.2,.9);col=lambda:R.rand(3) if R.rand()<.6 else np.array([[.05]*3,[.95]*3,[.8,.05,.08],[.1,.2,.7],[.1,.1,.1]][R.randint(5)])
    p[18:21]=col();p[21:24]=col();p[24:27]=col();p[27]=R.randint(7);p[28]=R.uniform(3,16);p[30:33]=R.uniform(.25,.8);return p
def direction(R):
    # mostly perpendicular, tails tend to sit higher or lower, small sideways
    return np.array([np.tan(np.radians(R.normal(0,7))),np.tan(np.radians(R.normal(6,10))),1.],np.float32)
def point(R,near=None):
    if near is not None and R.rand()<.45:
        return near+R.normal(0,R.choice([4,10,22]),2)
    if R.rand()<.35:
        a=R.rand()*6.2832;r=R.choice([R.uniform(97,109),R.uniform(160,172),R.uniform(0,17)]);return np.array([r*np.cos(a),r*np.sin(a)])
    if R.rand()<.35:return np.array([0,103])+R.normal(0,28,2)
    r=190*np.sqrt(R.rand());a=R.rand()*6.2832;return np.array([r*np.cos(a),r*np.sin(a)])
def scene(seed):
    R=np.random.RandomState(seed);S={'R':R,'seed':seed}
    S['tex']=np.array(B[R.randint(len(B))])
    az=np.radians(np.clip(R.normal(0,33),-68,68));el=np.radians(np.clip(R.normal(0,20),-50,50));D=R.uniform(450,2600)
    S['cam']=[D*np.sin(az)*np.cos(el),D*np.sin(el),D*np.cos(az)*np.cos(el),0]
    ppb=R.uniform(480,1300)          # pixels the 451mm board takes in the camera picture
    S['cam'][3]=451/ppb/D*R.uniform(.45,1.1)
    L=[]
    if R.rand()<.4:
        c=R.uniform(.5,1.1);L.append([0,0,R.uniform(60,300),c,c*R.uniform(.92,1),c*R.uniform(.8,1),R.uniform(270,400),1])
    for _ in range(R.randint(1,4) if len(L)==0 else R.randint(0,2)):
        t=R.uniform(.25,1.);L.append([R.uniform(-1500,1500),R.uniform(-200,2000),R.uniform(300,2500),t,t*R.uniform(.85,1),t*R.uniform(.65,1.05),R.choice([15,60,250]),0])
    S['L']=np.array(L);S['amb']=R.uniform(.08,.55)*np.array([1,R.uniform(.9,1.05),R.uniform(.8,1.1)])
    sets=[dartset(R) for _ in range(2)];n=R.choice([0,1,2,3],p=[.34,.3,.3,.06]);ds=[];near=None
    mine=sets[0]
    for i in range(n+1):
        p=(mine if R.rand()<.85 else sets[1]).copy();q=point(R,near);near=q if near is None else near
        p[0:2]=q;p[2]=0;p[3:6]=direction(R);p[6]=R.rand()*6.28
        dep=R.uniform(0,9);p[7]=max(8,p[7]-dep);ds.append(p)
    S['old']=np.array(ds[:-1]).reshape(-1,globals()["ND"]);S['new']=ds[-1]
    old2=S['old'].copy()
    if len(old2):
        for k in range(len(old2)):
            j=R.uniform(0,.05) if R.rand()<.3 else R.uniform(0,.006);old2[k,3:5]+=R.normal(0,1,2)*j
    S['old2']=old2;S['neg']=R.rand()<.06
    S['shift']=R.normal(0,R.choice([.15,.5,1.2]),2);S['off']=R.normal(0,1.2,2)
    p=S['new'];S['tip']=np.array(p[0:2]);d=p[3:6]/np.linalg.norm(p[3:6]);tail=np.array([p[0],p[1],0])+d*(p[7]+p[8]+p[9]+p[10])
    C=np.array(S['cam'][:3]);pr=lambda X:(C+(X-C)*(C[2]/(C[2]-X[2])))[:2];S['tail']=pr(tail)
    g=R.uniform(.75,1.4);S['light2']=1+R.normal(0,.05)
    S['post']=dict(g=g,wb=R.uniform(.85,1.15,3),con=R.uniform(.8,1.35),noise=R.uniform(.003,.03),sharp=R.uniform(0,1.),wbd=1+R.normal(0,.02,3))
    lin=S['L'];tot=(np.minimum(lin[:,3],1.5)).sum()*.6+S['amb'].mean();S['exp']=R.uniform(.55,1.25)/max(tot,.15)
    return S
def post(S,im,which,R):
    p=S['post'];im=np.sqrt(np.clip(im*S['exp']*(S['light2'] if which else 1),0,4)).astype(np.float32)
    im=im*p['wb'].astype(np.float32)*(p['wbd'].astype(np.float32) if which else 1)
    im=np.clip((im-.4)*p['con']+.4,0,1)
    if p['sharp']>.3:
        b=cv2.GaussianBlur(im,(0,0),1.);im=im+(im-b)*p['sharp']
    N=im.shape[0];ns=R.randn(N,N,3).astype(np.float32);
    if R.rand()<.5:ns=cv2.GaussianBlur(ns,(0,0),.8)*2
    im=im+ns*p['noise']
    if R.rand()<.5: # soft shadow of a player
        a=R.uniform(-1,1,3);yy,xx=np.mgrid[-1:1:N*1j,-1:1:N*1j];m=1-R.uniform(0,.25)/(1+np.exp(-6*(a[0]*xx+a[1]*yy+a[2])));im=im*m[...,None].astype(np.float32)
    return (np.clip(im,0,1)*255).astype(np.uint8)
def pair(S,N,cx,cy,mm,spp=3,k=0):
    R=np.random.RandomState((S['seed']*7+k+1)%(2**31));o=S['off'];s=S['shift']
    a=ren(S['tex'],S['old'],S['L'],S['amb'],S['cam'],N,cx+o[0],cy+o[1],mm,spp,S['seed']*2+1)
    nw=S['old2'] if S['neg'] else np.vstack([S['old2'],S['new'][None]])
    b=ren(S['tex'],nw,S['L'],S['amb'],S['cam'],N,cx+o[0]+s[0],cy+o[1]+s[1],mm,spp,S['seed']*2+2)
    a=post(S,a,0,R);b=post(S,b,1,R)
    if R.rand()<.6:
        q=int(R.uniform(45,95));f=lambda i:cv2.imdecode(cv2.imencode('.jpg',i,[1,q])[1],1);a,b=f(a),f(b)
    t=S['tip']-o-s;tl=S['tail']-o-s
    return a,b,t,tl    # t in board mm as seen in picture b
if __name__=='__main__':
    import time;t=time.time();rows=[]
    for i in range(12):
        S=scene(i+100);a,b,tp,tl=pair(S,320,0,0,1.25);f=lambda q:(int(160+q[0]/1.25),int(160-q[1]/1.25));c=b.copy()
        cv2.line(c,f(tp),f(tl),(255,255,0),1);cv2.circle(c,f(tp),4,(0,255,255),1);p=pair(S,96,*tp,.5,k=5)[1];rows.append(np.hstack([a,c,cv2.resize(p,(320,320))]))
    print((time.time()-t)/12);cv2.imwrite('/tmp/g.jpg',np.vstack([np.hstack(rows[i:i+2]) for i in range(0,12,2)])[...,::-1])
