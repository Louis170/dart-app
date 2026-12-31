"""Szenen wie bei Louis (echte Scheibe, seine Darts, seine Kamera) und allgemein getarnte Spitzen: Spitze oder Barrel in der Farbe des Feldes dahinter"""
import os,sys,ctypes,json
import numpy as np,cv2
import gen2,gen as G
from gen2 import pair as pair2,center,scene as scene2,point
G.lib=ctypes.CDLL(G.H+'/librender5.so');G.ND=38;ND=38
_o=gen2.dartset
def dset(R):
    gen2.ND=36;p=np.zeros(38,np.float32);p[:36]=_o(R);p[36]=R.uniform(1.4,3.2);p[37]=R.uniform(.05,.75);return p
G.dartset=dset
BL=np.load(G.H+'/louis_boards.npy') if os.path.exists(G.H+'/louis_boards.npy') else None
def ldart(R):
    p=dset(R);p[7]=R.uniform(8,20);p[8]=R.uniform(44,54);p[9]=R.uniform(30,42);p[10]=R.uniform(34,46);p[11]=R.uniform(2.9,3.7);p[12]=R.uniform(2.2,3.3);p[13]=R.uniform(15,21);p[14]=R.choice([0,2,3])
    b=R.uniform(.55,1.0);p[15:18]=b*np.array([1,.96,.9]);p[29]=R.uniform(.3,.8);w=R.uniform(.75,.95);p[18:21]=[w,w*.97,w*.92];g=R.uniform(.45,.7);p[21:24]=[g]*3;p[24:27]=[g*R.uniform(.6,1.3)]*3;p[27]=R.choice([1,3,7]);p[28]=R.uniform(1,5);p[30:33]=R.uniform(.03,.2);p[33]=1;p[35]=R.uniform(.9,1.3);p[36]=R.uniform(1.5,2.3);p[37]=R.uniform(.45,.85);return p
def tarn(R,p,tex):
    """Farbe des Feldes unter und vor der Spitze"""
    q=p[:2]+R.normal(0,2,2)-p[3:5]/max(p[5],.2)*0;u,w=int(np.clip(520+2*q[0],3,1036)),int(np.clip(520-2*q[1],3,1036));c=tex[w-2:w+3,u-2:u+3].reshape(-1,3).mean(0)/255.
    p[30:33]=np.clip(c*R.uniform(.8,1.2),0.01,1)
    if R.rand()<.25:p[15:18]=np.clip(c*R.uniform(.8,1.5),.01,1)
def scene(seed,kind=None):
    r=np.random.RandomState(seed+5);kind=kind or ('L' if r.rand()<.55 and BL is not None else 'A')
    if kind=='L':
        G.dartset=ldart;S=G.scene(seed);G.dartset=dset;R=S['R'];S['tex']=np.ascontiguousarray(BL[R.randint(len(BL))]);az,el,D=np.radians(R.uniform(22,52)),np.radians(R.normal(3,8)),R.uniform(480,1800);S['cam']=[D*np.sin(az)*np.cos(el),D*np.sin(el),D*np.cos(az)*np.cos(el),451/R.uniform(700,1300)/D*R.uniform(.5,1.1)]
        k=R.uniform(.7,1.2);S['L']=np.array([[R.uniform(-900,900),R.uniform(200,1600),R.uniform(500,2000),t,t,t*R.uniform(.9,1),R.choice([60,250]),0] for t in [R.uniform(.05,.45)]]);S['amb']=k*np.array([1,1,1.]);S['exp']=1/(k+S['L'][0][3]*.6)*R.uniform(.7,1.35)
        S['post'].update(con=R.uniform(.9,1.15),wb=R.uniform(.94,1.06,3),noise=R.uniform(.003,.014))
        for q in list(S['old'])+[S['new']]:q[3:5]=[np.tan(np.radians(R.normal(0,8))),np.tan(np.radians(R.normal(3,9)))]
        o=S['old'].copy();
        if len(o):o[:,3:5]+=R.normal(0,.004,(len(o),2))
        S['old2']=o;S['deg']=dict(res=9,chroma=R.rand()<.4,bloom=0,halo=R.uniform(0,.8) if R.rand()<.5 else 0,q=int(R.uniform(60,95)),wash=0,moire=0,cs=1);S['neg']=R.rand()<.05;S['extra']=[]
    else:
        S=scene2(seed);R=S['R']
        if R.rand()<.7:
            for q in [S['new']]+([x for x in S['old']] if len(S['old']) else []):tarn(R,q,S['tex'])
            S['deg']['res']=max(S['deg']['res'],R.uniform(.8,2))
    p=S['new'];d=p[3:6]/np.linalg.norm(p[3:6]);X=np.array([p[0],p[1],0])+d*(p[7]+p[8]+p[9]+p[10]);C=np.array(S['cam'][:3]);S['tip']=np.array(p[:2]);S['tail']=(C+(X-C)*(C[2]/(C[2]-X[2])))[:2];S['kind']=kind;return S
K=1000
def soft(S,a,b,mm):
    if S['kind']!='L':return a,b
    s=(S['seed']%97)/97*.5+.25;s=s/mm*.9
    return [cv2.GaussianBlur(i,(0,0),s) if s>.25 else i for i in(a,b)]
def job(j):
    if os.path.exists(f'd2/Y{j}.npz'):return
    M=np.empty((K,128,128,6),np.uint8);F=np.empty((K,96,96,6),np.uint8);Y=np.empty((K,8),np.float32)
    for i in range(K):
        S=scene(5000000+j*K+i);R=S['R'];o=S['off']+S['shift'];t,tl=S['tip']-o,S['tail']-o;c=center(R,t,tl);a,b,t,tl=pair2(S,128,*c,1.25,3);a,b=soft(S,a,b,1.25);M[i]=np.dstack([a,b]);f=t+np.clip(R.normal(0,5,2),-17,17);a,b,_,_=pair2(S,96,*f,.5,4,k=3);a,b=soft(S,a,b,.5);F[i]=np.dstack([a,b]);Y[i]=[*(t-c),*(tl-c),*(t-f),0 if S['neg'] else 1,0]
    np.save(f'd2/M{j}.npy',M);np.save(f'd2/F{j}.npy',F);np.savez(f'd2/Y{j}.npz',Y=Y)
if __name__=='__main__':
    cv2.setNumThreads(1)
    if sys.argv[1]=='v':
        T=[]
        for i in range(16):
            S=scene(77100+i,'L' if i<8 else 'A');o=S['off']+S['shift'];t,tl=S['tip']-o,S['tail']-o;c=center(S['R'],t,tl);a,b,t,tl=pair2(S,128,*c,1.25,3);_,q,_,_=pair2(S,96,*t,.5,3,k=3);q=np.ascontiguousarray(cv2.resize(q,(256,256)));cv2.circle(q,(128,128),6,(255,0,255),1);b=np.ascontiguousarray(b).copy();g=lambda p:(int(64+(p[0]-c[0])/1.25),int(64-(p[1]-c[1])/1.25));cv2.circle(b,g(t),4,(255,0,255),1);cv2.circle(b,g(tl),4,(255,255,0),1);T.append(np.hstack([cv2.resize(b,(256,256)),q]))
        cv2.imwrite('/tmp/g5.jpg',np.vstack([np.hstack(T[i:i+4]) for i in(0,4,8,12)])[...,::-1]);sys.exit()
    from multiprocessing import Pool
    with Pool(2) as p:
        for _ in p.imap(job,range(int(sys.argv[1]),int(sys.argv[2]))):print('.',end='',flush=True)
