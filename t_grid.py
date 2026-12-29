import numpy as np,sys
for k in sys.argv[1:]:
    T=np.load(f'/tmp/w{k}.raw.npy');L=open(f'/tmp/g{k}.txt').read().split('\n');E=[];a=np.radians(np.arange(9,360,18));P=np.stack([166*np.sin(a),166*np.cos(a),a*0+1]);pr=lambda H:(lambda q:q[:2]/q[2])(H@P)
    Hs={}
    for l in L:
        if l and 'null' not in l:n,lost,h=l.split('|');Hs[int(n)]=(int(lost),np.array(list(map(float,h.split(',')))).reshape(3,3))
    import json
    # reference: grid from the still video
    R=[l for l in open('/tmp/g3.txt').read().split('\n') if l and 'null' not in l];H3=np.array(list(map(float,R[len(R)//3].split('|')[2].split(',')))).reshape(3,3)
    T3=np.load('/tmp/w3.raw.npy')[0];B=np.linalg.inv(T3)@H3
    for n,(lost,H) in Hs.items():
        if lost:continue
        D=np.linalg.inv(T[n]@B)@H;q=D@P;E.append(np.abs(np.hypot(*(q[:2]/q[2]-P[:2]))).mean())
    E=np.array(E);print(k,'frames',len(E),'mm mean',E.mean().round(2),'p50',np.median(E).round(2),'p95',np.percentile(E,95).round(2),'max',E.max().round(1), 'bad at',[i for i,e in enumerate(E) if e>4][:20])
