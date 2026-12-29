# nie trainierte Spielabende aus dartscribe: ist= iphone / dev, ring = nur Darts im schwarzen Ring
import sys,os,subprocess,numpy as np;sys.path.insert(0,'ml')
from dscribe import *;from t_lab import reg
HO={'2a438b54','c9e75d2b','af4b2f91','045894c8'};R=[r for r in items() if r['ses'][:8] in HO];k=sys.argv[1]
L=[r for r in R if r['cam']=='iphone-1'] if k=='ist' else [r for r in R if np.hypot(*r['t'])>170] if k=='ring' else [r for r in R if r['cam']!='iphone-1'][::5]
f=lambda H:','.join(map(str,(H/H[2,2]).flatten()));open('/tmp/ld','w').write('\n'.join(f"{r['a']}|{r['b']}|{f(r['H'])}|{f(r['H'])}" for r in L))
A='app/src/main/assets/';o=subprocess.run(['tool/build/install/tool/bin/tool','pair','/tmp/ld',A+'coarse.onnx',A+'fine.onnx'],capture_output=True,text=True).stdout.splitlines()
E=[];ok=[];no=0;bad=[]
for l,r in zip(o,L):
    v=l.split('|')[1:]
    if v[0]=='none':no+=1;ok.append(0);bad.append(('none',r['t'].round().tolist(),r['cam'],r['b'][-75:]));continue
    x,y,c=map(float,v[:3]);e=float(np.hypot(x-r['t'][0],y-r['t'][1]));E.append(e);g=reg(x,y)==reg(*r['t']);ok.append(g)
    if not g:bad.append((round(e,1),r['t'].round().tolist(),(x,y),round(c,2),r['cam'],r['src'],r['b'][-60:]))
E=np.array(E);print(f"{k} n={len(L)} Feld richtig {np.mean(ok):.3f} nichts {no/len(L):.3f} med {np.median(E):.2f} <3 {np.mean(E<3):.3f} <8 {np.mean(E<8):.3f}")
if '-v' in sys.argv:[print(b) for b in bad]
