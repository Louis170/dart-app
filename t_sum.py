import json,sys;sys.path.insert(0,'ml')
from t_lab import reg
import numpy as np
b=sys.argv[1];M=json.load(open(b+'.raw.json'));L=[l for l in open(b+'.txt').read().split('\n') if l and l[0].isdigit()];D=[(float(l.split()[0]),*map(float,l.split()[2:5])) for l in L if ' DART ' in l];G=[float(l.split()[0]) for l in L if ' GRID ' in l]
n=ok=miss=ex=0;R=[0,0]
for s,(t0,ev) in enumerate(M):
    end=M[s+1][0] if s+1<len(M) else 1e9;g=[round(x-t0,1) for x in G if t0<=x<end]
    for j,(t,x,y) in enumerate(ev):
        c=[d for d in D if t<=d[0]<(ev[j+1][0] if j+1<len(ev) else end)];n+=1;r=np.hypot(x,y)>170;R[1]+=r
        if not c:miss+=1;print(s,'FEHLT',round(t,1),round(x),round(y),reg(x,y),'Gitter',g);continue
        g_=reg(*c[0][1:3])==reg(x,y);ok+=g_;R[0]+=r and g_;ex+=len(c)-1
        if not g_ or len(c)>1:print(s,'FALSCH' if not g_ else 'mehrfach',round(t,1),round(x),round(y),reg(x,y),'->',c)
print(f'{n} Darts, richtig {ok/n:.3f}, bemerkt {1-miss/n:.3f}, zusaetzlich {ex}, schwarzer Ring {R[0]}/{R[1]}')
