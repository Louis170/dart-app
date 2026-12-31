import os;os.environ['OMP_NUM_THREADS']='1'
import torch,numpy as np,time,sys,glob,torch.nn.functional as F
from net3 import *;import train_util as U
torch.set_num_threads(1);kind=sys.argv[1];LN=os.environ.get('LN','lv');mins=float(sys.argv[2]);init=sys.argv[3] if len(sys.argv)>3 else '';mm,N=(1.25,128) if kind=='M' else (.5,96);M_=N//2
CH={'M':(32,56,80,112),'F':(24,48,72,96)}[kind];net=Net3(CH,3 if kind=='M' else 2);rs=np.random.RandomState(int(time.time())%99991);torch.manual_seed(int(time.time()))
if init:net.load_state_dict(torch.load(init),strict=False)
net=net.to(memory_format=torch.channels_last);print(sum(p.numel() for p in net.parameters()),flush=True)
gy,gx=torch.meshgrid(torch.arange(M_).float(),torch.arange(M_).float(),indexing='ij');X=(gx+.5-M_/2)*2*mm;Y=-(gy+.5-M_/2)*2*mm
def g2(p,s):return torch.exp(-((X[None]-p[:,0,None,None])**2+(Y[None]-p[:,1,None,None])**2)/(2*s*s))
def targets(y):
    t,e,ok=y[:,:2],y[:,2:4],y[:,4,None,None];h=g2(t,2*mm*(1. if kind=='M' else 1.2))*ok;d=e-t;L=(d**2).sum(1).clamp(min=1e-3)
    u=(((X[None]-t[:,0,None,None])*d[:,0,None,None]+(Y[None]-t[:,1,None,None])*d[:,1,None,None])/L[:,None,None]).clamp(0,1);r2=(X[None]-t[:,0,None,None]-u*d[:,0,None,None])**2+(Y[None]-t[:,1,None,None]-u*d[:,1,None,None])**2;return h,torch.exp(-r2/(2*(2*mm*.9)**2))*ok,g2(e,2*mm*1.6)*ok
exec(open('train2.py').read().split("def rough(x):")[1].join(["def rough(x):",""]).split("def realb(m):")[0])
def jit(x):
    b=len(x);x=x*(1+.5*(torch.rand(b,1,1,1)-.5))*(1+.25*(torch.rand(b,1,3,1,1)-.5)).expand(-1,2,-1,-1,-1).reshape(b,6,1,1);x=torch.cat([x[:,:3],x[:,3:]*(1+.14*(torch.rand(b,1,1,1)-.5))],1);return (((x-.45)*(1+.8*(torch.rand(b,1,1,1)-.4))+.45)+.03*torch.rand(b,1,1,1)*torch.randn_like(x)).clamp(0,1)
def lowres(x):
    if torch.rand(1)<.4:
        k=float(1+torch.rand(1)*1.8);n=int(N/k);x=F.interpolate(F.interpolate(x,size=(n,n),mode='area'),size=(N,N),mode='bicubic',align_corners=False)
        if torch.rand(1)<.5:x=x+(x-F.avg_pool2d(x,3,1,1))*float(torch.rand(1)*1.6)
    return x.clamp(0,1)
def fade(x,y):
    # Spitze und vorderer Barrel verschwimmen mit dem Feld dahinter (schlechtes Video), die wahre Spitze bleibt das Ziel
    b=len(x);t=y[:,:2];d=y[:,2:4]-t;L=d.norm(dim=1).clamp(min=1);u=d/L[:,None];j=torch.arange(N).float();yy,xx=torch.meshgrid(j,j,indexing='ij');PX=(xx+.5-N/2)*mm;PY=-(yy+.5-N/2)*mm
    qx,qy=PX[None]-t[:,0,None,None],PY[None]-t[:,1,None,None];a=qx*u[:,0,None,None]+qy*u[:,1,None,None];p=(qx*u[:,1,None,None]-qy*u[:,0,None,None]).abs()
    R=(torch.rand(b)*torch.minimum(L*.42,torch.full((b,),36.)))[:,None,None];soft=(1+torch.rand(b)*7)[:,None,None];w=torch.sigmoid((R-a)/soft)*torch.sigmoid((a+5)/1.)*torch.sigmoid((7-p)/1.)*(.55+.45*torch.rand(b))[:,None,None];w=w*((torch.rand(b)<.38)&(L>14)&(y[:,4]>0)).float()[:,None,None]
    x=x.clone();x[:,3:]=x[:,3:]*(1-w[:,None])+x[:,:3]*w[:,None];return x
def sym(x,y):
    y=y.clone();k=int(torch.randint(0,4,(1,)))
    if k:
        x=torch.rot90(x,k,(2,3))
        for _ in range(k):y[:,[0,1,2,3]]=torch.stack([-y[:,1],y[:,0],-y[:,3],y[:,2]],1)
    if torch.rand(1)<.5:x=x.flip(3);y[:,0]*=-1;y[:,2]*=-1
    return x,y
T=lambda a:torch.from_numpy(np.ascontiguousarray(a)).float().div_(255).permute(0,3,1,2).contiguous()
def pick(y):return y[:,[0,1,2,3,6]] if kind=='M' else np.stack([y[:,4],y[:,5],y[:,2]-y[:,0]+y[:,4],y[:,3]-y[:,1]+y[:,5],y[:,6]],1)
KP=np.load('real/keep_ds.npy');LO=np.load(f'real/{kind}_{LN}.npy',mmap_mode='r');LY=pick(np.load(f'real/MY_{LN}.npy'));RL=[('ds',np.load(f'real/{kind}_ds.npy',mmap_mode='r'),pick(np.load('real/MY_ds.npy')))]
if kind=='M' and os.path.exists('real/M_r.npy'):RL.append(('r',np.load('real/M_r.npy',mmap_mode='r'),pick(np.load('real/MY_r.npy'))))
if kind=='F':
    P=[np.load(f'real/P{i}.npy',mmap_mode='r') for i in range(16)];Q=[np.load(f'real/L{i}.npz')['Q'] for i in range(16)]
def real(m,w):
    if w=='r' and kind=='F':j=rs.randint(16);i=np.sort(rs.randint(0,len(P[j]),m));q=Q[j][i];return P[j][i],np.stack([q[:,0],q[:,1],q[:,0],q[:,1],q[:,2]],1).astype(np.float32)
    for n,a,y in RL:
        if n==w:i=np.sort(KP[rs.randint(0,len(KP),m)] if n=='ds' else rs.randint(0,len(a),m));return a[i],y[i].copy()
    return real(m,'ds')
bs=48;opt=torch.optim.AdamW(net.parameters(),2e-3,weight_decay=1e-3);T0=time.time();TT=mins*60;ema={k:v.clone() for k,v in net.state_dict().items()};n=0;lm=0;nx=TT/6;lr0=3e-3 if not init else (1.5e-3 if kind=="M" else .8e-3)
def ev():
    cur={k:v.clone() for k,v in net.state_dict().items()};net.load_state_dict(ema);net.eval();S=[f'{time.time()-T0:.0f}s n={n} loss={lm:.3f}']
    for w in('syn','t2','t1','u','lt'):
        if w=='syn':a=np.load(f'd2/{kind}0.npy',mmap_mode='r')[:600];y=pick(np.load('d2/Y0.npz')['Y'][:600])
        elif kind=='F' and w in('t2','t1'):z=np.load(f'real/{w}.npz');a=z['P'].reshape(-1,96,96,6)[::2];y=z['Q'].reshape(-1,3)[::2];y=np.stack([y[:,0],y[:,1],y[:,0],y[:,1],y[:,2]],1)
        else:
            if not os.path.exists(f'real/{kind}_{w}.npy'):continue
            a=np.load(f'real/{kind}_{w}.npy',mmap_mode='r');y=pick(np.load(f'real/MY_{w}.npy'))
        E=[];C=[]
        with torch.no_grad():
            for i in range(0,len(a),64):
                with torch.autocast('cpu',torch.bfloat16):o=net(T(a[i:i+64]))
                p,q,c=U.locate(o.float(),mm);E+=list(np.hypot(p.numpy()-y[i:i+64,0],q.numpy()-y[i:i+64,1]));C+=list(c.numpy())
        E=np.array(E);C=np.array(C);k=(y[:,4]>0)&(abs(y[:,:2]).max(1)<N*mm/2-3);S.append(f'{w}: med {np.median(E[k]):.2f} <3 {np.mean(E[k]<3):.3f} <8 {np.mean(E[k]<8):.3f}'+(f' neg>.3 {np.mean(C[y[:,4]==0]>.3):.2f}' if w=='syn' else ''))
    torch.save(net.state_dict(),f'{kind}3.pt');net.load_state_dict(cur);net.train();print(' | '.join(S),flush=True)
while time.time()-T0<TT:
    fs=[f for f in glob.glob(f'd2/Y*.npz') if f!='d2/Y0.npz'];f=fs[rs.randint(len(fs))]
    try:y=pick(np.load(f)['Y']);x=np.load(f.replace('Y',kind).replace('npz','npy'))
    except Exception as e:time.sleep(2);continue
    for q in np.array_split(rs.permutation(len(x)),len(x)//22):
        t=(time.time()-T0)/TT
        if t>=1:break
        for g in opt.param_groups:g['lr']=lr0*min(1,(n+1)/8000)*(.5+.5*np.cos(np.pi*t))+1e-5
        a,b=real(7,'ds');c,d=real(9,'r');li=np.sort(rs.randint(0,len(LO),12));xb=torch.cat([fade(T(x[q]),torch.from_numpy(y[q].astype(np.float32))),lowres(jit(T(np.concatenate([a,c])))),jit(fade(T(LO[li]),torch.from_numpy(LY[li])))]);yb=torch.from_numpy(np.concatenate([y[q],b,d,LY[li]]).astype(np.float32));neg=torch.rand(len(yb))<.03;xb[neg,3:]=xb[neg,:3];yb[neg,4]=0
        xb,yb=sym(rough(xb),yb);xb=xb.contiguous(memory_format=torch.channels_last)
        with torch.autocast('cpu',torch.bfloat16):o=net(xb)
        o=o.float();h,ax,tl=targets(yb);has=((yb[:,2:4]-yb[:,:2]).abs().sum(1)>1).float()+(yb[:,4]==0).float();p=torch.sigmoid(o[:,0]);l=(F.binary_cross_entropy_with_logits(o[:,0],h,reduction='none')*((p-h)**2+(h>.05)*.25)).sum()/len(xb)*.4
        l=l+(F.binary_cross_entropy_with_logits(o[:,1],ax,reduction='none').mean((1,2))*has).sum()/has.sum()*3
        if o.shape[1]>2:l=l+(F.binary_cross_entropy_with_logits(o[:,2],tl,reduction='none').mean((1,2))*has).sum()/has.sum()*3
        lp=F.log_softmax(o[:,0].flatten(1),1);hh=h.flatten(1);s=hh.sum(1,keepdim=True);l=l+.2*(-(lp*hh/(s+1e-6)).sum(1)*(s[:,0]>.5)).mean()
        opt.zero_grad();l.backward();torch.nn.utils.clip_grad_norm_(net.parameters(),5);opt.step();n+=len(xb);lm=.98*lm+.02*l.item();dc=min(.998,n/bs/(n/bs+20))
        with torch.no_grad():
            for k,v in net.state_dict().items():
                if v.is_floating_point():ema[k].mul_(dc).add_(v,alpha=1-dc)
                else:ema[k].copy_(v)
    if time.time()-T0>nx:ev();nx+=TT/6
ev()
