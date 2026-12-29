import subprocess,sys,numpy as np;sys.path.insert(0,'ml')
from t_lab import reg
U={551:(-50.8,97.2),552:(-48.8,-28),553:None,554:(-50.8,97.4),555:(-48.8,-28),556:(63,2),557:(43.5,171),558:(8.2,101.5),559:(8.5,102.5),560:(23.5,-20.2),561:(-61,107.5)}
A='app/src/main/assets/';r=subprocess.run(['tool/build/install/tool/bin/tool','pair','/tmp/lu',A+'coarse.onnx',A+'fine.onnx'],capture_output=True,text=True,env={**__import__('os').environ,'TRACE':'1'});print(r.stderr[-6000:] if '-v' in sys.argv else '')
g=0
for l,(k,t) in zip(r.stdout.splitlines(),U.items()):
    v=l.split('|')[1:]
    if v[0]=='none':ok=t is None;print(k,'nichts',t);g+=ok;continue
    x,y,c,tx,ty=map(float,v);ok=t is not None and reg(x,y)==reg(*t);g+=ok;print(k,'ok ' if ok else 'FALSCH',(x,y),'soll',t,'fehler',t and round(float(np.hypot(x-t[0],y-t[1])),1),'conf',c,'Ende',(tx,ty),'laenge',round(float(np.hypot(tx-x,ty-y))))
print(g,'von 11')
