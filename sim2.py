"""Wurffolgen von Scheiben, die nie trainiert wurden: leer(ersetzt durch ersten Dart) -> 1 -> 2 -> 3 Darts, mit Wackeln und Flimmern."""
import sys;sys.path.insert(0,'ml');sys.argv=sys.argv
from real import *;from sim import shaky;from t_lab import reg
import json,random
amp=float(sys.argv[1]);out=sys.argv[2];N=int(sys.argv[3]);src=sys.argv[4]
runs=[];
for f,g in d.groupby('img_folder'):
    if f[:2]!=src:continue
    if src=='d1' and f not in sorted({p[0] for p in pairs if p[0][:2]=='d1'})[::6]:continue
    r=g.sort_values('img_name').to_dict('records');i=0
    while i<len(r)-1:
        j=i
        while j+1<len(r) and len(r[j+1]['xy'])==len(r[j]['xy'])+1 and abs(np.array(r[j]['xy'])-np.array(r[j+1]['xy'])[:len(r[j]['xy'])]).max()<.004:j+=1
        if j>i:runs.append((f,r[i:j+1]))
        i=j+1
random.seed(3);random.shuffle(runs);runs=runs[:N];fps=15;meta=[]
import os
if os.path.exists(out):os.remove(out)
fo=open(out,'wb');n=0
for k,(f,r) in enumerate(runs):
    F=[]
    ev=[]
    for q,a in enumerate(r):
        i=cv2.imread(B+f+'/'+a['img_name']);c=np.zeros((960,960,3),np.uint8);c=cv2.copyMakeBorder(i,80,80,80,80,cv2.BORDER_REPLICATE);
        if q:
            H=cv2.getPerspectiveTransform(BP,(np.array(a['xy'][:4])*800).astype(np.float32));t=np.linalg.inv(H)@np.append(np.array(a['xy'][-1])*800,1);t=t[:2]/t[2];ev.append([n/fps+len(F)/fps,float(t[0]),float(t[1])])
        F+=[c]*int(fps*(2.2 if q==0 else 1.6))
    shaky(F,fps,'/tmp/part.raw',k+10,amp,noise=5,flick=.05,moire=.03);fo.write(open('/tmp/part.raw','rb').read());meta.append([n/fps,ev]);n+=len(F)
    F0=[np.zeros((960,960,3),np.uint8)+40]*int(fps*1.);[fo.write(x.tobytes()) for x in F0];n+=len(F0)
json.dump(meta,open(out+'.json','w'));print(len(runs),'Folgen',sum(len(m[1]) for m in meta),'Darts')
