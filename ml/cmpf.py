import torch,numpy as np,sys
from net3 import *;import train_util as U
torch.set_num_threads(1)
for f in sys.argv[1:]:
    n=Net3((24,48,72,96),2);n.load_state_dict(torch.load(f));n.eval();S=[f]
    for w in('t2','t1','ti','u','syn'):
        if w in('t2','t1'):z=np.load(f'real/{w}.npz');a=z['P'].reshape(-1,96,96,6);y=z['Q'].reshape(-1,3)
        elif w=='syn':a=np.load('d2/F0.npy',mmap_mode='r')[:600];q=np.load('d2/Y0.npz')['Y'][:600];y=np.stack([q[:,4],q[:,5],q[:,6]],1)
        else:a=np.load(f'real/F_{w}.npy',mmap_mode='r');q=np.load(f'real/MY_{w}.npy');y=np.stack([q[:,4],q[:,5],q[:,6]],1)
        E=[];C=[]
        with torch.no_grad():
            for i in range(0,len(a),64):
                x=torch.from_numpy(np.ascontiguousarray(a[i:i+64])).float().div_(255).permute(0,3,1,2).contiguous();o=(n(x)+n(x.flip(3)).flip(3))/2
                p,q,c=U.locate(o,.5);E+=list(np.hypot(p.numpy()-y[i:i+64,0],q.numpy()-y[i:i+64,1]));C+=list(c.numpy())
        E=np.array(E);C=np.array(C);k=y[:,2]>0;S.append(f'{w}: med {np.median(E[k]):.2f} <2 {np.mean(E[k]<2):.3f} <3 {np.mean(E[k]<3):.3f} <8 {np.mean(E[k]<8):.3f} conf {np.median(C[k]):.2f}'+(f' neg {np.percentile(C[~k],[50,90]).round(2)}' if w=='syn' else ''))
    print('\n   '.join(S))
