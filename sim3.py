"""Ganze Aufnahmen aus nie trainierten Spielabenden mit Darts im schwarzen Ring, als wackeliges Video"""
import sys;sys.path.insert(0,'ml')
from dscribe import *;from sim import shaky;import json,random
HO={'2a438b54','c9e75d2b','af4b2f91','045894c8'};R=[r for r in items() if r['ses'][:8] in HO];G=collections.defaultdict(list)
for r in R:G[(os.path.dirname(r['b']),r['cam'])].append(r)
L=[sorted(v,key=lambda r:r['n']) for v in G.values()];M=[v for v in L if any(np.hypot(*r['t'])>171 for r in v)];O=[v for v in L if v not in M and v[0]['cam']=='iphone-1'] if 0 else [v for v in L if v[0]['cam']=='iphone-1' and not any(np.hypot(*r['t'])>171 for r in v)]
random.seed(7);random.shuffle(M);random.shuffle(O);L=M[:11]+O[:5];print(len(M),len(O));fps=15;fo=open('/tmp/s4.raw','wb');n=0;meta=[]
for k,v in enumerate(L):
    H=v[0]['H'];a=np.radians(np.arange(0,360,10));p=H@np.stack([236*np.sin(a),236*np.cos(a),a*0+1]);p=p[:2]/p[2];c=(p.max(1)+p.min(1))/2;s=790/(p.max(1)-p.min(1)).max();u=(lambda z:z[:2]/z[2])(H@np.array([0,170,1.]))-(lambda z:z[:2]/z[2])(H@np.array([0,0,1.]));th=np.degrees(np.arctan2(u[0],-u[1]));Z=cv2.getRotationMatrix2D((0,0),th,1)[:,:2];q=Z@p;s=790/(q.max(1)-q.min(1)).max();c=(q.max(1)+q.min(1))/2;A=np.hstack([s*Z,np.array([[480-s*c[0]],[480-s*c[1]]])]);print(round(th),v[0]['cam'],len(v));w=lambda f:cv2.warpAffine(cv2.imread(f),A,(960,960),flags=cv2.INTER_AREA if s<1 else cv2.INTER_LINEAR)
    F=[w(v[0]['a'])]*int(fps*1.7);ev=[];last=v[0]['n']
    for r in v:
        if r['n']!=last:break
        last+=1;ev.append([n/fps+len(F)/fps,float(r['t'][0]),float(r['t'][1])]);F+=[w(r['b'])]*int(fps*1.5)
    shaky(F,fps,'/tmp/part.raw',k+50,.6,noise=5,flick=.05,moire=.03);fo.write(open('/tmp/part.raw','rb').read());meta.append([n/fps,ev,v[0]['cam'],v[0]['b'][-70:]]);n+=len(F);fo.write((np.zeros((15,960,960,3),np.uint8)+40).tobytes());n+=15
json.dump([m[:2] for m in meta],open('/tmp/s4.raw.json','w'));print(sum(len(m[1]) for m in meta),'Darts',sum(np.hypot(*e[1:])>170 for m in meta for e in m[1]),'im Ring',n)
f=open('/tmp/s4.raw','rb');I=[]
for m in meta[:12:3]:
    f.seek(int((m[1][-1][0]+1)*15)*960*960*3);i=np.frombuffer(f.read(960*960*3),np.uint8).reshape(960,960,3);I.append(cv2.resize(i,(480,480)))
cv2.imwrite('/tmp/s4.jpg',np.hstack(I)[...,::-1])
