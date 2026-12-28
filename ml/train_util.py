import torch
def locate(o,mm):
    p=o[:,0];b,m,_=p.shape;f=p.flatten(1);i=f.argmax(1);cy=(i//m).clamp(2,m-3);cx=(i%m).clamp(2,m-3);r=torch.arange(-2,3);k=torch.arange(b)[:,None,None]
    w=torch.sigmoid(p[k,cy[:,None,None]+r[None,:,None],cx[:,None,None]+r[None,None,:]])+1e-6;w=w/w.sum((1,2),keepdim=True)
    return (cx+(w*r[None,None]).sum((1,2))+.5-m/2)*2*mm,-(cy+(w*r[None,:,None]).sum((1,2))+.5-m/2)*2*mm,torch.sigmoid(f.max(1)[0])
