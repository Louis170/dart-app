from dscribe import *;from real import warp
import random
R=items();HO={'2a438b54','c9e75d2b','af4b2f91','045894c8'};te=[r for r in R if r['ses'][:8] in HO and r['cam']=='iphone-1'];tr=[r for r in R if r['ses'][:8] not in HO];random.seed(4);random.shuffle(tr);pickle.dump((tr,te),open('ds_split.pkl','wb'));print(len(tr),len(te),sum(np.hypot(*r['t'])>170 for r in te))
def go(L,name,rep):
    M=[];F=[];Y=[];rs=np.random.RandomState(9)
    for r in L:
        ia,ib=[cv2.imread(r[k])[...,::-1].copy() for k in 'ab'];H=r['H'];p=H@np.array([[0,100,0],[0,0,100],[1,1,1]]);p=p[:2]/p[2];px=max(np.hypot(*(p[:,1]-p[:,0])),np.hypot(*(p[:,2]-p[:,0])))/100   # Pixel pro mm
        sg=max(0,.5*px*1.25-.45);ja,jb=[cv2.GaussianBlur(i,(0,0),sg) if sg>.2 else i for i in(ia,ib)]
        for k in range(rep if r['cam']=='iphone-1' else max(1,rep-2)):
            a_=rs.uniform(0,6.283);c=r['t']+np.array([np.cos(a_),np.sin(a_)])*abs(rs.normal(0,17));M.append(np.dstack([warp(i,H,128,1.25,*c) for i in(ja,jb)]));f=r['t']+np.clip(rs.normal(0,5,2),-17,17);F.append(np.dstack([warp(i,H,96,.5,*f) for i in(ia,ib)]));Y.append([*(r['t']-c),*(r['t']-c),*(r['t']-f),1,1])
    np.save(f'real/M_{name}.npy',np.array(M));np.save(f'real/F_{name}.npy',np.array(F));np.save(f'real/MY_{name}.npy',np.array(Y,np.float32))
go(te,'ti',1);go(tr,'ds',4)
# Louis' Aufnahmen, Spitzen von Hand nachgemessen (nur zum Testen)
U={551:(-50.8,97.2),552:(-48.8,-28),554:(-50.8,97.4),555:(-48.8,-28),556:(63,2),557:(43.5,171),558:(8.2,101.5),559:(8.5,102.5),560:(23.5,-20.2),561:(-61,107.5)}
M=[];F=[];Y=[];rs=np.random.RandomState(5)
for k,t in U.items():
    ia,ib=[cv2.imread(f'/home/claude/user/985031{k}_{q}.jpg')[...,::-1].copy() for q in 'ba'];t=np.array(t);H=np.array([[2,0,400],[0,-2,400],[0,0,1.]])
    for z in range(6):
        a_=rs.uniform(0,6.283);c=t+np.array([np.cos(a_),np.sin(a_)])*rs.uniform(0,45);M.append(np.dstack([warp(cv2.GaussianBlur(i,(0,0),.8),H,128,1.25,*c) for i in(ia,ib)]));f=t+rs.normal(0,4,2);F.append(np.dstack([warp(i,H,96,.5,*f) for i in(ia,ib)]));Y.append([*(t-c),*(t-c),*(t-f),1,1])
np.save('real/M_u.npy',np.array(M));np.save('real/F_u.npy',np.array(F));np.save('real/MY_u.npy',np.array(Y,np.float32))
