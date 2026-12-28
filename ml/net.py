import torch,torch.nn as nn,torch.nn.functional as F
def cb(i,o,s=1):return nn.Sequential(nn.Conv2d(i,o,3,s,1,bias=False),nn.BatchNorm2d(o),nn.ReLU(True))
class RB(nn.Module):
    def __init__(s,c):super().__init__();s.a=cb(c,c);s.b=nn.Sequential(nn.Conv2d(c,c,3,1,1,bias=False),nn.BatchNorm2d(c))
    def forward(s,x):return F.relu(x+s.b(s.a(x)))
class Net(nn.Module):
    """in: 6 channels (before, after) 0..1. out: 2 maps at half size: tip logits, dart line logits"""
    def __init__(s,ch=(24,40,64,96,96)):
        super().__init__();s.s=cb(9,ch[0],2);s.d=nn.ModuleList();s.u=nn.ModuleList();s.m=nn.ModuleList()
        s.r0=RB(ch[0])
        for a,b in zip(ch,ch[1:]):s.d.append(nn.Sequential(cb(a,b,2),RB(b)));s.u.append(nn.Conv2d(b,a,1));s.m.append(cb(a,a))
        s.r1=RB(ch[-1]);s.o=nn.Conv2d(ch[0],2,1);nn.init.constant_(s.o.bias,-4)
    def forward(s,x):
        a,b=x[:,:3],x[:,3:];x=torch.cat([a-.5,b-.5,(b-a)*3],1);f=[s.r0(s.s(x))]
        for d in s.d:f.append(d(f[-1]))
        y=s.r1(f[-1])
        for i in range(len(s.d)-1,-1,-1):y=s.m[i](F.interpolate(s.u[i](y),scale_factor=2.,mode='nearest')+f[i])
        return s.o(y)
