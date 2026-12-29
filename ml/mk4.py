# Zusatz: Blick fast von vorn, dunkle Darts und Sternfluegel, dicht beieinander, Kamera zwischen den Bildern leicht versetzt
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np
import gen2
from gen2 import *
cv2.setNumThreads(1);K=1000;_d=gen2.dartset;_p=gen2.point
def dset(R):
    p=_d(R)
    if R.rand()<.65:
        p[18:21]=[R.uniform(.02,.2)]*3;p[21:24]=np.clip(R.uniform(.02,.16)*np.array([1,.9,.7])*R.uniform(.8,1.3,3),0,1);p[24:27]=np.clip(R.uniform(.05,.5)*np.array([1,.8,.5]),0,1);p[33]=1
    return p
G.dartset=dset
G.point=lambda R,near=None:near+R.normal(0,R.choice([4,9,18]),2) if near is not None and R.rand()<.65 else _p(R)
def sc(seed):
    S=scene(seed);R=S['R'];az,el=np.radians(R.normal(0,15)),np.radians(R.normal(0,13));D=R.uniform(700,2600);S['cam']=[D*np.sin(az)*np.cos(el),D*np.sin(el),D*np.cos(az)*np.cos(el),451/R.uniform(500,1300)/D*R.uniform(.45,1.1)]
    S['cam2']=list(np.array(S['cam'])+np.r_[R.normal(0,D*R.choice([0,.01,.035]),3),0]);p=S['new'];d=p[3:6]/np.linalg.norm(p[3:6]);X=np.array([p[0],p[1],0])+d*(p[7]+p[8]+p[9]+p[10]);C=np.array(S['cam2'][:3]);S['tail']=(C+(X-C)*(C[2]/(C[2]-X[2])))[:2]
    S['neg']=R.rand()<.06;S['deg']['res']=max(S['deg']['res'],.9);return S
_r=G.ren;N_=[0]
def job(j):
    if os.path.exists(f'd2/Y{j}.npz'):return
    M=np.empty((K,128,128,6),np.uint8);F=np.empty((K,96,96,6),np.uint8);Y=np.empty((K,8),np.float32)
    for i in range(K):
        S=sc(3000000+j*K+i);n=[0]
        def ren(*a,**k):
            n[0]+=1
            if n[0]%2==0:a=list(a);a[4]=S['cam2']
            return _r(*a,**k)
        G.ren=ren;R=S['R'];o=S['off']+S['shift'];t,tl=S['tip']-o,S['tail']-o;c=center(R,t,tl);a,b,t,tl=pair(S,128,*c,1.25,3);M[i]=np.dstack([a,b]);f=t+np.clip(R.normal(0,5,2),-17,17);a,b,_,_=pair(S,96,*f,.5,3,k=3);F[i]=np.dstack([a,b]);Y[i]=[*(t-c),*(tl-c),*(t-f),0 if S['neg'] else 1,0]
    np.save(f'd2/M{j}.npy',M);np.save(f'd2/F{j}.npy',F);np.savez(f'd2/Y{j}.npz',Y=Y)
if __name__=='__main__':
    if sys.argv[1]=='v':
        T=[]
        for i in range(12):
            S=sc(77000+i);n=[0]
            def ren(*a,**k):
                n[0]+=1
                if n[0]%2==0:a=list(a);a[4]=S['cam2']
                return _r(*a,**k)
            G.ren=ren;o=S['off']+S['shift'];t,tl=S['tip']-o,S['tail']-o;c=center(S['R'],t,tl);a,b,t,tl=pair(S,128,*c,1.25,3);b=np.ascontiguousarray(b).copy();g=lambda p:(int(64+(p[0]-c[0])/1.25),int(64-(p[1]-c[1])/1.25));cv2.circle(b,g(t),4,(255,0,255),1);cv2.circle(b,g(tl),4,(255,255,0),1);T.append(cv2.resize(np.hstack([a,b]),(400,200)))
        cv2.imwrite('/tmp/m4.jpg',np.vstack([np.hstack(T[i:i+4]) for i in(0,4,8)])[...,::-1]);sys.exit()
    for j in range(int(sys.argv[1]),int(sys.argv[2])):job(j);print('.',end='',flush=True)
