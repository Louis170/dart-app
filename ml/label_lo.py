import sys,json,numpy as np,cv2;sys.path.insert(0,'/home/claude/dart')
from t_l2 import *
N7=json.load(open(sys.argv[1]));B0=json.load(open('/tmp/base.json'));P=json.load(open('/tmp/prop.json'));tr={};te={};skip=[];mv=[]
def bright(k,q):
    b=cv2.imread(D+k+'_b.jpg');u,w=int(480+2*q[0]),int(480-2*q[1]);c=b[max(0,w-3):w+4,max(0,u-3):u+4];return c.size and c.reshape(-1,3).mean(0).max()>80
for k in J:
    v=N7[k];b=B0[k]
    if v is None:skip.append(k);continue
    e=np.array([v[0]-v[3],v[1]-v[4]]);l=np.hypot(*e)
    if l<20:skip.append(k);continue
    e/=l;x=np.array(v[:2])
    if b and k in P and np.hypot(b[0]-v[0],b[1]-v[1])<14 and not bright(k,x):
        q=np.array(b[:2])+np.array([b[0]-b[3],b[1]-b[4]])/max(1e-6,np.hypot(b[0]-b[3],b[1]-b[4]))*P[k];d=(q-x)@e
        if abs(d)<4:x=x+e*d*.5
    g=user(k);f=J[k]['fixed']
    if reg2(*x)!=g:
        S=[s for s in (np.arange(-4,7.1,.2) if f else np.arange(-1.6,1.7,.2)) if reg2(*(x+e*s))==g];S.sort(key=abs)
        if S:x=x+e*(S[0]+np.sign(S[0])*.5);mv.append(round(float(S[0]),1))
        else:skip.append(k);continue
    (te if int(k)>=985870000 else tr)[k]=[*x.tolist(),v[3],v[4]]
print('train',len(tr),'test',len(te),'ausgelassen',len(skip),'davon korrigiert',sum(J[k]['fixed'] for k in skip),'verschoben',len(mv),np.percentile(np.abs(mv),[50,90]))
json.dump(tr,open('/tmp/lab_tr.json','w'));json.dump(te,open('/tmp/lab_te.json','w'));json.dump({**tr,**te},open('/tmp/lab_al.json','w'))
