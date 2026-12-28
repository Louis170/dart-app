import sys,subprocess,numpy as np,cv2;sys.path.insert(0,'ml')
from real import *;from t_lab import reg
import random
k=sys.argv[1];random.seed(1);d2=[p for p in pairs if p[0][:2]=='d2'];sess=sorted({p[0] for p in pairs if p[0][:2]=='d1'});ts=set(sess[::6]);L=d2 if k=='t2' else random.sample([p for p in pairs if p[0] in ts],400)
# optional: grid found by the app itself instead of the hand labels
G={};out=[];T=[]
if len(sys.argv)>2:
    fs=sorted({B+p[0]+'/'+n for p in L for n in p[1:2]});open('/tmp/lg','w').write('\n'.join(fs));o=subprocess.run(['tool/build/install/tool/bin/tool','find','/tmp/lg'],capture_output=True,text=True).stdout
    for l in o.splitlines():
        f,_,s,h=l.split('|');G[f]=h if s!='null' and float(s)>.7 else None
for f,a,b,q,n in L:
    if len(sys.argv)>2:
        h=G[B+f+'/'+a]
        if h is None:continue
    H=cv2.getPerspectiveTransform(BP,(q[:4]*800).astype(np.float32));t=np.linalg.inv(H)@np.append(q[-1]*800,1);t=t[:2]/t[2];T.append((t,n));s=','.join(map(str,H.flatten())) if len(sys.argv)<3 else h;out.append(f'{B}{f}/{a}|{B}{f}/{b}|{s}|{s}')
open('/tmp/lp','w').write('\n'.join(out));A='app/src/main/assets/';r=subprocess.run(['tool/build/install/tool/bin/tool','pair','/tmp/lp',A+'coarse.onnx',A+'fine.onnx'],capture_output=True,text=True).stdout.splitlines()
E=[];ok=[];cf=[];bad=[]
for l,(t,n),x in zip(r,T,out):
    v=l.split('|')[1:]
    if v[0]=='none':E.append(999);ok.append(0);cf.append(0);continue
    x,y,c=map(float,v[:3]);e=np.hypot(x-t[0],y-t[1]);E.append(e);ok.append(reg(x,y)==reg(*t));cf.append(c)
    if e>8:bad.append((round(e),round(c,2),l.split('|')[0][-32:]))
E=np.array(E);ok=np.array(ok);cf=np.array(cf);print(f"{k} n={len(E)}/{len(L)} Feld richtig {ok.mean():.3f} med {np.median(E):.2f} <3mm {np.mean(E<3):.3f} <8 {np.mean(E<8):.3f} none {np.mean(E==999):.3f} | conf<.35: {np.mean(cf<.35):.3f}, richtig wenn sicher {ok[cf>=.35].mean():.3f}");print(bad[:12])
