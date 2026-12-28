import numpy as np,sys
from multiprocessing import Pool
from gen import *
K=500
def job(j):
    X=np.empty((K,256,256,6),np.uint8);Y=np.empty((K,5),np.float32);P=np.empty((K,2,96,96,6),np.uint8);Q=np.empty((K,2,3),np.float32)
    for i in range(K):
        S=scene(j*K+i+1000);a,b,t,tl=pair(S,256,0,0,1.6,2);X[i]=np.dstack([a,b]);ok=0 if S['neg'] else 1;Y[i]=[*t,*tl,ok]
        for q in range(2):
            c=t+np.clip(S['R'].normal(0,5.5,2),-17,17);a,b,t2,_=pair(S,96,*c,.5,3,k=q+3);P[i,q]=np.dstack([a,b]);Q[i,q]=[*(t2-c),ok]
    np.save(f'data/X{j}.npy',X);np.save(f'data/P{j}.npy',P);np.savez(f'data/Y{j}.npz',Y=Y,Q=Q)
if __name__=='__main__':
    import torch
    with Pool(2) as p:
        for _ in p.imap(job,range(int(sys.argv[1]),int(sys.argv[2]))):print('.',end='',flush=True)
