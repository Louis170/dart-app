import subprocess,json,sys,numpy as np;sys.path.insert(0,'ml')
from t_lab import reg
raw=sys.argv[1];A='app/src/main/assets/';o=subprocess.run(['tool/build/install/tool/bin/tool','seq',raw,'960','960','15',A+'coarse.onnx',A+'fine.onnx'],capture_output=True,text=True).stdout.splitlines()
D=[(float(l.split()[0]),*map(float,l.split()[2:5])) for l in o if ' DART ' in l];M=json.load(open(raw+'.json'));ok=near=miss=0;n=0;extra=0;used=set();lat=[]
for s,(t0,ev) in enumerate(M):
    end=M[s+1][0] if s+1<len(M) else 1e9
    for j,(t,x,y) in enumerate(ev):
        n+=1;c=[d for d in D if t<=d[0]<(ev[j+1][0] if j+1<len(ev) else end)]
        if not c:miss+=1;continue
        e=c[0];used.add(e);lat.append(e[0]-t);good=reg(e[1],e[2])==reg(x,y);ok+=good
print(f'{raw}: Darts {n}, richtig {ok/n:.3f}, falsches Feld {(n-miss-ok)/n:.3f}, nicht bemerkt {miss/n:.3f}, zusätzliche {len(D)-len(used)}, Zeit bis Ansage {np.median(lat):.2f}s');print([l for l in o if 'frames' in l])
