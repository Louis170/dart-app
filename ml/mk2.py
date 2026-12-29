import os;os.environ['OMP_NUM_THREADS']='1'
import numpy as np,sys
from multiprocessing import Pool
from gen2 import *
cv2.setNumThreads(1);K=1000
def job(j):
    if os.path.exists(f'd2/Y{j}.npz'):return
    M=np.empty((K,128,128,6),np.uint8);F=np.empty((K,96,96,6),np.uint8);Y=np.empty((K,8),np.float32)
    for i in range(K):
        S=scene(900000+j*K+i);R=S['R'];o=S['off']+S['shift'];t,tl=S['tip']-o,S['tail']-o;c=center(R,t,tl);a,b,t,tl=pair(S,128,*c,1.25,3);M[i]=np.dstack([a,b]);f=t+np.clip(R.normal(0,5,2),-17,17);a,b,_,_=pair(S,96,*f,.5,3,k=3);F[i]=np.dstack([a,b]);Y[i]=[*(t-c),*(tl-c),*(t-f),0 if S['neg'] else 1,0]
    np.save(f'd2/M{j}.npy',M);np.save(f'd2/F{j}.npy',F);np.savez(f'd2/Y{j}.npz',Y=Y)
if __name__=='__main__':
    with Pool(2) as p:
        for _ in p.imap(job,range(int(sys.argv[1]),int(sys.argv[2]))):print('.',end='',flush=True)
