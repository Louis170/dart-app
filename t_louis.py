# Louis' eigene Wuerfe: Einzelbildpaare aus der App
import sys,os,json,subprocess,numpy as np;sys.path.insert(0,'ml');sys.path.insert(0,'/home/claude/dart')
from t_lab import reg
import cv2
D='/home/claude/user2/'
def keys():return [f[:-5] for f in sorted(os.listdir(D)) if f.endswith('.json') and all(os.path.exists(D+f[:-5]+s) for s in('_a.jpg','_b.jpg')) and int(f[:-5])>985600000]
def run(K,out,A='app/src/main/assets/',tool='tool/build/install/tool/bin/tool',trace=False):
    H='2,0,480,0,-2,480,0,0,1';open('/tmp/ll','w').write('\n'.join(f'{D}{k}_b.jpg|{D}{k}_a.jpg|{H}|{H}' for k in K))
    r=subprocess.run([tool,'pair','/tmp/ll',A+'coarse.onnx',A+'fine.onnx'],capture_output=True,text=True,env={**os.environ,**({'TRACE':'1'} if trace else {})});R={}
    for k,l in zip(K,r.stdout.splitlines()):v=l.split('|')[1:];R[k]=None if v[0]=='none' else list(map(float,v))
    json.dump(R,open(out,'w'));return R
if __name__=='__main__':
    K=keys();R=run(K,sys.argv[1]);J={k:json.load(open(D+k+'.json')) for k in K};n=[0,0,0,0]
    for k in K:
        g=R[k] is not None and reg(*R[k][:2])==reg(J[k]['x'],J[k]['y']);f=J[k]['fixed'];n[2*f]+=1;n[2*f+1]+=g
    print('nicht korrigiert',n[1],'/',n[0],'gleich; korrigiert',n[3],'/',n[2],'jetzt richtig')
