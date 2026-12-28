import torch,numpy as np,sys,train_util as U
from net import *
def ev(net,k,kind,files=('t2','t1')):
    r={}
    for f in files:
        z=np.load(f'real/{f}.npz');X=z['X'] if kind=='A' else z['P'].reshape(-1,96,96,6);Y=z['Y'] if kind=='A' else z['Q'].reshape(-1,3);E=[]
        with torch.no_grad():
            for i in range(0,len(X),50):
                a,b,c=U.locate(net(torch.from_numpy(X[i:i+50]).float().div(255).permute(0,3,1,2)),1.6 if kind=='A' else .5);y=Y[i:i+50];E+=list(np.hypot(a.numpy()-y[:,0],b.numpy()-y[:,1]))
        E=np.array(E);r[f]=E;print(f'   real {f}: med {np.median(E):.2f} <2mm {np.mean(E<2):.3f} <3mm {np.mean(E<3):.3f} <5mm {np.mean(E<5):.3f} <15mm {np.mean(E<15):.3f}',flush=True)
    return r
def evC(net):
    for f in('t2','t1'):
        z=np.load(f'real/{f}.npz');X=z['X'];X=X.reshape(len(X),128,2,128,2,6).mean((2,4),dtype=np.float32);Y=z['Y'];E=[]
        with torch.no_grad():
            for i in range(0,len(X),50):
                a,b,c=U.locate(net(torch.from_numpy(X[i:i+50]).div(255).permute(0,3,1,2)),3.2);y=Y[i:i+50];E+=list(np.hypot(a.numpy()-y[:,0],b.numpy()-y[:,1]))
        E=np.array(E);print(f'   real {f}: med {np.median(E):.2f} <5mm {np.mean(E<5):.3f} <8mm {np.mean(E<8):.3f} <15mm {np.mean(E<15):.3f}',flush=True)
if __name__=='__main__':
    k=sys.argv[1];net=Net() if k=='A' else Net((24,48,72,96));net.load_state_dict(torch.load(k+'.pt'));net.eval();ev(net,k,k)
