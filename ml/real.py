import pandas as pd,numpy as np,cv2,os
from multiprocessing import Pool
B='/home/claude/ext/cropped_images/800/';A=np.radians([-9,171,261,81]);BP=np.stack([170*np.sin(A),170*np.cos(A)],1).astype(np.float32)
d=pd.read_pickle('/home/claude/ext/deep-darts/dataset/labels.pkl');pairs=[]
for f,g in d.groupby('img_folder'):
    g=g.sort_values('img_name');r=g.to_dict('records')
    for a,b in zip(r,r[1:]):
        p,q=np.array(a['xy'],float),np.array(b['xy'],float)
        if len(p)<4 or len(q)!=len(p)+1 or abs(p-q[:len(p)]).max()>.004:continue
        pairs.append((f,a['img_name'],b['img_name'],q,len(p)-4))
def warp(i,H,n,mm,cx=0,cy=0):
    # output pixel -> board mm -> picture pixel
    M=np.array([[mm,0,cx+(.5-n/2)*mm],[0,-mm,cy-(.5-n/2)*mm],[0,0,1]]);K=np.array([[1,0,-.5],[0,1,-.5],[0,0,1]])@H@M
    return cv2.warpPerspective(i,K,(n,n),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)
def one(t):
    f,a,b,q,n=t[0];R=np.random.RandomState(t[1]);ia=cv2.imread(B+f+'/'+a);ib=cv2.imread(B+f+'/'+b)
    if ia is None or ib is None:return None
    ia,ib=ia[...,::-1].copy(),ib[...,::-1].copy();H=cv2.getPerspectiveTransform(BP,(q[:4]*800).astype(np.float32));t2=np.linalg.inv(H)@np.append(q[-1]*800,1);t2=t2[:2]/t2[2]
    x=np.dstack([warp(i,H,256,1.6) for i in(ia,ib)]);P=[];Q=[]
    for _ in range(2):
        c=t2+np.clip(R.normal(0,5.5,2),-17,17);P.append(np.dstack([warp(i,H,96,.5,*c) for i in(ia,ib)]));Q.append([*(t2-c),1])
    return x,[*t2,*t2,1],P,Q,n
if __name__=='__main__':
    print(len(pairs),pd.Series([p[0][:2] for p in pairs]).value_counts().to_dict())
    import random;random.seed(1)
    d2=[p for p in pairs if p[0][:2]=='d2'];sess=sorted({p[0] for p in pairs if p[0][:2]=='d1'});ts=set(sess[::6]);d1v=random.sample([p for p in pairs if p[0] in ts],400);d1=[p for p in pairs if p[0][:2]=='d1' and p[0] not in ts];random.shuffle(d1)
    S={'t2':d2,'t1':d1v};S.update({f'r{i}':d1[i*500:(i+1)*500] for i in range(len(d1)//500)});print({k:len(v) for k,v in S.items()})
    os.makedirs('real',exist_ok=True)
    with Pool(2) as p:
        for k,v in S.items():
            o=[z for z in p.map(one,[(q,i) for i,q in enumerate(v)],20) if z];np.savez(f'real/{k}.npz',X=np.array([z[0] for z in o]),Y=np.array([z[1] for z in o],np.float32),P=np.array([z[2] for z in o]),Q=np.array([z[3] for z in o],np.float32),n=[z[4] for z in o],f=[q[0] for q in v[:len(o)]])
