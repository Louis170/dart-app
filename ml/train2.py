import os;os.environ['OMP_NUM_THREADS']='1'
import torch,numpy as np,time,sys,glob,os,torch.nn.functional as F
from net import *
torch.manual_seed(0);torch.set_num_threads(1);kind=sys.argv[1];mins=float(sys.argv[2]);files=sorted(glob.glob(f"data/{'X' if kind=='A' else 'P'}*.npy"),key=lambda f:int(f[6:-4]))
val=files[0];tr=files[1:];mm=1.6 if kind=='A' else .5;N=256 if kind=='A' else 96
def load(f):
    x=np.load(f);z=np.load('data/Y'+f[6:-4]+'.npz')
    if kind=='A':return x,z['Y']
    q=z['Q'].reshape(-1,3);y=np.zeros((len(q),5),np.float32);y[:,:2]=q[:,:2];y[:,4]=q[:,2]
    t=np.repeat(z['Y'],2,0);d=t[:,2:4]-t[:,:2];y[:,2:4]=y[:,:2]+d;return x.reshape(-1,96,96,6),y
M=N//2;gy,gx=torch.meshgrid(torch.arange(M).float(),torch.arange(M).float(),indexing='ij');X=(gx+.5-M/2)*2*mm;Y=-(gy+.5-M/2)*2*mm
def targets(y):
    t,e=y[:,:2],y[:,2:4];s=2*mm*(1.1 if kind=='A' else 1.3);h=torch.exp(-((X[None]-t[:,0,None,None])**2+(Y[None]-t[:,1,None,None])**2)/(2*s*s))*y[:,4,None,None]
    d=e-t;L=(d**2).sum(1).clamp(min=1e-3);u=((X[None]-t[:,0,None,None])*d[:,0,None,None]+(Y[None]-t[:,1,None,None])*d[:,1,None,None])/L[:,None,None];u=u.clamp(0,1)
    r2=(X[None]-t[:,0,None,None]-u*d[:,0,None,None])**2+(Y[None]-t[:,1,None,None]-u*d[:,1,None,None])**2;w=2*mm*.9;return h,torch.exp(-r2/(2*w*w))*y[:,4,None,None]
def jit(x):
    b=len(x);x=x*(1+.5*(torch.rand(b,1,1,1)-.5))*(1+.25*(torch.rand(b,1,3,1,1)-.5)).expand(-1,2,-1,-1,-1).reshape(b,6,1,1);x[:,3:]=x[:,3:]*(1+.12*(torch.rand(b,1,1,1)-.5));return (((x-.45)*(1+.7*(torch.rand(b,1,1,1)-.4))+.45)+.03*torch.rand(b,1,1,1)*torch.randn_like(x)).clamp(0,1)
def rough(x):
    # filmed screens, shaky hands, flicker: bands, blur, small misfit between both pictures
    b=len(x);n=x.shape[-1]
    if torch.rand(1)<.5:
        t=torch.arange(n).float()/n;ang=torch.rand(b,2)*6.28;fr=torch.rand(b,2)*14+.5;ph=torch.rand(b,2)*6.28;am=torch.rand(b,2)*.09
        gx_=t[None,None,None,:];gy_=t[None,None,:,None];w=1+am[:,:,None,None]*torch.sin(6.28*fr[:,:,None,None]*(gx_*ang.cos()[:,:,None,None]+gy_*ang.sin()[:,:,None,None])+ph[:,:,None,None]);x=x*w.repeat_interleave(3,1)
    if torch.rand(1)<.5:
        k=int(torch.randint(1,3,(1,)))*2+1;i=int(torch.randint(0,2,(1,)));p=x[:,3*i:3*i+3]
        ker=torch.ones(3,1,1,k)/k if torch.rand(1)<.5 else torch.ones(3,1,k,1)/k;pad=(0,k//2) if ker.shape[-1]>1 else (k//2,0);x=x.clone();x[:,3*i:3*i+3]=F.conv2d(p,ker,padding=pad,groups=3)
    if torch.rand(1)<.5:
        th=torch.zeros(b,2,3);s=(torch.rand(b,1)*2.2/ (n*mm/2));th[:,0,0]=1;th[:,1,1]=1;th[:,:,:2]+=torch.randn(b,2,2)*s[:,:,None]*.5;th[:,:,2]=torch.randn(b,2)*s*.7
        g=F.affine_grid(th,(b,3,n,n),align_corners=False);x=torch.cat([F.grid_sample(x[:,:3],g,align_corners=False,padding_mode='border'),x[:,3:]],1)
    return x.clamp(0,1)
def realb(m):
    global rb
    if rb is None or rb[2]+m>len(rb[0]):
        j=rs.randint(16);X_=np.load(f"real/{'X' if kind=='A' else 'P'}{j}.npy",mmap_mode='r');z=np.load(f'real/L{j}.npz');Yr=z['Y'] if kind=='A' else np.stack([z['Q'][:,0],z['Q'][:,1],z['Q'][:,0],z['Q'][:,1],z['Q'][:,2]],1);pr=rs.permutation(len(X_))[:300];pr.sort();rb=[np.array(X_[pr]),Yr[pr],0];q=rs.permutation(len(pr));rb[0]=rb[0][q];rb[1]=rb[1][q]
    a=rb[2];rb[2]+=m;x,y=rb[0][a:a+m],rb[1][a:a+m].copy();neg=rs.rand(m)<.04;x=x.copy()
    for i in np.where(neg)[0]:x[i,...,3:]=x[i,...,:3];y[i,4]=0
    if rs.rand()<.3:
        dx,dy=rs.randint(-1,2,2);x[...,:3]=np.roll(x[...,:3],(dy,dx),(1,2))
    return x,y
rb=None
def aug(x,y):
    x=torch.from_numpy(x).float().div_(255).permute(0,3,1,2).contiguous();y=torch.from_numpy(y.copy())
    if torch.rand(1)<.5:x=x.flip(3);y[:,0]*=-1;y[:,2]*=-1
    if torch.rand(1)<.3:x=x.flip(2).flip(3);y[:,:4]*=-1
    if torch.rand(1)<.5:x=((x-.5)*(1+.4*(torch.rand(len(x),1,1,1)-.5))+.5+.2*(torch.rand(len(x),1,1,1)-.5)).clamp(0,1)
    if torch.rand(1)<.15:x=x.mean(1,keepdim=True).expand(-1,6,-1,-1)*.0+x.view(-1,2,3,N,N).mean(2,keepdim=True).expand(-1,2,3,N,N).reshape(-1,6,N,N)
    return x,y
def locate(o):
    p=o[:,0];b,m,_=p.shape;f=p.flatten(1);i=f.argmax(1);cy=(i//m).clamp(2,m-3);cx=(i%m).clamp(2,m-3);r=torch.arange(-2,3);k=torch.arange(b)[:,None,None]
    w=torch.sigmoid(p[k,cy[:,None,None]+r[None,:,None],cx[:,None,None]+r[None,None,:]]);w=w+1e-6;w=w/w.sum((1,2),keepdim=True);gx_=(cx+(w*r[None,None]).sum((1,2))+.5-m/2)*2*mm;gy_=-(cy+(w*r[None,:,None]).sum((1,2))+.5-m/2)*2*mm
    return gx_,gy_,torch.sigmoid(f.max(1)[0])
net=Net() if kind=='A' else Net((24,48,72,96));print(sum(p.numel() for p in net.parameters()));ck=f'{kind}.pt'
if len(sys.argv)>3:net.load_state_dict(torch.load(ck))
net=net.to(memory_format=torch.channels_last)
bs=16 if kind=='A' else 32;opt=torch.optim.AdamW(net.parameters(),2e-3,weight_decay=1e-3);T0=time.time();T=mins*60;ema={k:v.clone() for k,v in net.state_dict().items()};n=0;rs=np.random.RandomState(int(T0));vx,vy=load(val);lossm=0;nextv=T/8
def evalu():
    cur={k:v.clone() for k,v in net.state_dict().items()};net.load_state_dict(ema);net.eval();E=[];C=[]
    with torch.no_grad():
        for i in range(0,len(vx),50):
            o=net(torch.from_numpy(vx[i:i+50]).float().div(255).permute(0,3,1,2));a,b,c=locate(o);y=vy[i:i+50];E+=list(np.hypot(a.numpy()-y[:,0],b.numpy()-y[:,1]));C+=list(c.numpy())
    import ev;ev.ev(net,kind,kind)
    E=np.array(E);C=np.array(C);ok=vy[:,4]>0;torch.save(net.state_dict(),kind+'2.pt');net.load_state_dict(cur);net.train();print(f'{time.time()-T0:.0f}s n={n} loss={lossm:.4f} med={np.median(E[ok]):.2f}mm p90={np.percentile(E[ok],90):.2f} <3mm {np.mean(E[ok]<3):.3f} <15mm {np.mean(E[ok]<15):.3f} conf+ {np.mean(C[ok]>.3):.3f} neg {np.mean(C[~ok]>.3) if (~ok).any() else 0:.3f}',flush=True)
while time.time()-T0<T:
    x,y=load(tr[rs.randint(len(tr))]);
    for q in np.array_split(rs.permutation(len(x)),len(x)//bs):
        t=(time.time()-T0)/T
        if t>=1:break
        for g in opt.param_groups:g['lr']=(1.6e-3 if kind=='A' else 8e-4)*min(1,(n+1)/3000)*(.5+.5*np.cos(np.pi*t))+1e-5
        m=len(q)*3//8;xr,yr=realb(m);q=q[:len(q)-m];xb,yb=aug(x[q],y[q]);xc,yc=aug(xr,yr);xb=rough(torch.cat([xb,jit(xc)]));yb=torch.cat([yb,yc]);xb=xb.contiguous(memory_format=torch.channels_last);
        with torch.autocast('cpu',torch.bfloat16):o=net(xb)
        o=o.float();h,ax=targets(yb);has=((yb[:,2:4]-yb[:,:2]).abs().sum(1)>1).float()+(yb[:,4]==0).float()
        p=torch.sigmoid(o[:,0]);wt=(p-h).abs()**2;l=(F.binary_cross_entropy_with_logits(o[:,0],h,reduction='none')*(wt+ (h>.05)*.25)).sum()/len(xb)*.4
        l=l+(F.binary_cross_entropy_with_logits(o[:,1],ax,reduction='none').mean((1,2))*has).sum()/has.sum()*(4 if kind=='A' else 1)
        lp=F.log_softmax(o[:,0].flatten(1),1);hh=h.flatten(1);s=hh.sum(1,keepdim=True);l=l+.15*(-(lp*hh/(s+1e-6)).sum(1)*(s[:,0]>.5)).mean()
        opt.zero_grad();l.backward();torch.nn.utils.clip_grad_norm_(net.parameters(),5);opt.step();n+=len(xb);lossm=.98*lossm+.02*l.item()
        dcy=min(.998,n/bs/(n/bs+20));
        with torch.no_grad():
            for k,v in net.state_dict().items():
                if v.is_floating_point():ema[k].mul_(dcy).add_(v,alpha=1-dcy)
                else:ema[k].copy_(v)
    if time.time()-T0>nextv:evalu();nextv+=T/8
evalu()
