# Louis' eigene Wuerfe als Trainingsausschnitte. Label: Spitze sichtbar -> Netz 1.2, unsichtbar -> Geometrie/Korrektur
import json,sys,os,numpy as np,cv2
sys.path.insert(0,'/home/claude/dart');sys.path.insert(0,'/home/claude/dart/ml')
from real import warp
D='/home/claude/user2/';R=json.load(open('/tmp/base.json'));LAB=json.load(open(sys.argv[1]));name=sys.argv[2]   # LAB: k -> [x,y,tailx,taily]
H=np.array([[2,0,480],[0,-2,480],[0,0,1.]]);M=[];F=[];Y=[];rs=np.random.RandomState(3);K=[]
for k,v in LAB.items():
    ia,ib=[cv2.imread(D+k+q)[...,::-1].copy() for q in('_b.jpg','_a.jpg')];ja,jb=[cv2.GaussianBlur(i,(0,0),.85) for i in(ia,ib)];t,e=np.array(v[:2]),np.array(v[2:4]);L=np.hypot(*(e-t))
    for z in range(6):
        c=t+(e-t)*rs.uniform(0,min(1,100/max(L,1)))*(z>1)+rs.normal(0,8,2);f=t+np.clip(rs.normal(0,5,2),-17,17);M.append(np.dstack([warp(i,H,128,1.25,*c) for i in(ja,jb)]));F.append(np.dstack([warp(i,H,96,.5,*f) for i in(ia,ib)]));Y.append([*(t-c),*(e-c),*(t-f),1,1]);K.append(int(k))
np.save(f'real/M_{name}.npy',np.array(M));np.save(f'real/F_{name}.npy',np.array(F));np.save(f'real/MY_{name}.npy',np.array(Y,np.float32));np.save(f'real/K_{name}.npy',K);print(name,len(LAB),len(M))
