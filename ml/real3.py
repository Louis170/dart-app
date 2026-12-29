# echte Fotos als 128er-Ausschnitte (1,25 mm/Pixel) irgendwo um den Dart
from real import *
def two(t):
    f,a,b,q,n=t[0];R=np.random.RandomState(t[1]);ia=cv2.imread(B+f+'/'+a);ib=cv2.imread(B+f+'/'+b)
    if ia is None or ib is None:return None
    ia,ib=ia[...,::-1].copy(),ib[...,::-1].copy();H=cv2.getPerspectiveTransform(BP,(q[:4]*800).astype(np.float32));t2=np.linalg.inv(H)@np.append(q[-1]*800,1);t2=t2[:2]/t2[2];X=[];Y=[]
    for k in range(3):
        a_=R.uniform(0,6.283);c=t2+np.array([np.cos(a_),np.sin(a_)])*abs(R.normal(0,16));w=[warp(cv2.GaussianBlur(i,(0,0),.55),H,128,1.25,*c) for i in(ia,ib)];X.append(np.dstack(w));Y.append([*(t2-c),*(t2-c),0,0,1,1])
    return X,Y
if __name__=='__main__':
    import random;random.seed(1)
    d2=[p for p in pairs if p[0][:2]=='d2'];sess=sorted({p[0] for p in pairs if p[0][:2]=='d1'});ts=set(sess[::6]);d1v=random.sample([p for p in pairs if p[0] in ts],400);d1=[p for p in pairs if p[0][:2]=='d1' and p[0] not in ts];random.shuffle(d1);print(len(d1));S={'r':d1[:5500]}
    with Pool(1) as p:
        for k,v in S.items():o=[z for z in p.imap(two,[(q,i) for i,q in enumerate(v)],20) if z];np.save(f'real/M_{k}.npy',np.concatenate([z[0] for z in o]));np.save(f'real/MY_{k}.npy',np.concatenate([np.array(z[1],np.float32) for z in o]))
