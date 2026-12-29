import torch,numpy as np
from net3 import *;import train_util as U
torch.set_num_threads(1);n=Net3((24,48,72,96),2);n.load_state_dict(torch.load('F3.pt'));n.eval();a=np.load('real/F_ds.npy',mmap_mode='r');y=np.load('real/MY_ds.npy');E=[];C=[]
with torch.no_grad():
    for i in range(0,len(a),64):
        with torch.autocast('cpu',torch.bfloat16):o=n(torch.from_numpy(np.ascontiguousarray(a[i:i+64])).float().div_(255).permute(0,3,1,2).contiguous())
        p,q,c=U.locate(o.float(),.5);E+=list(np.hypot(p.numpy()-y[i:i+64,4],q.numpy()-y[i:i+64,5]));C+=list(c.numpy())
E=np.array(E);C=np.array(C);bad=E>7;print(len(E),'weg',bad.mean(),np.percentile(E,[50,80,90,95]));k=~bad;np.save('real/keep_ds.npy',np.where(k)[0]);import pickle;tr,_=pickle.load(open('ds_split.pkl','rb'));r=np.concatenate([[t['src']]*(4 if t['cam']=='iphone-1' else 2) for t in tr]);print({s:bad[r==s].mean() for s in set(r)},len(r))
