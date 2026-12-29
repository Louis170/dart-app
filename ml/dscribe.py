import pickle,numpy as np,cv2,os,collections,re
B='/home/claude/ext2/dartscribe/';O=[20,1,18,4,13,6,10,15,2,17,3,19,7,16,8,11,14,9,12,5];RR={'DoubleOuter':170,'DoubleInner':162,'TrebleOuter':107,'TrebleInner':99}
def Hof(c):
    A=[];P=[];b=c['board_points']
    for q in b['crossings']:
        if q['ring_wire'] not in('DoubleOuter','TrebleOuter'):continue
        n=re.match(r'Between(\d+)And(\d+)',q['radial_wire']);i=O.index(int(n.group(1)));a=np.radians(i*18+9);r=RR[q['ring_wire']];A.append((r*np.sin(a),r*np.cos(a)));P.append((q['position']['x'],q['position']['y']))
    H,_=cv2.findHomography(np.array(A,np.float32),np.array(P,np.float32),0);q=(H@np.vstack([np.array(A).T,np.ones(len(A))]));e=np.linalg.norm((q[:2]/q[2]).T-np.array(P),axis=1);s=np.linalg.norm(np.array(P)-np.mean(P,0),axis=1).mean()/140;return H,np.median(e)/s
def items():
    R=[]
    for f,y in pickle.load(open('/tmp/ds.pkl','rb')):
        d=os.path.dirname(f);ses=f.split('/')[1]
        for c in y['cameras']:
            try:H,e=Hof(c)
            except Exception as x:continue
            for t in y['dart_throws']:
                k=t['throw_number'];a,b=f'{B}{d}/throw-{k-1}-{c["name"]}.jpg',f'{B}{d}/throw-{k}-{c["name"]}.jpg'
                h=t.get('hit') or {};p=h.get('board_position')
                if not p or not os.path.exists(a) or not os.path.exists(b):continue
                x=np.array([p['x'],p['y']])*170
                if np.hypot(*x)>226:continue
                R.append(dict(a=a,b=b,H=H,e=e,t=x,cam=c['name'],ses=ses,src=t['source'],n=k-1))
    return R
if __name__=='__main__':
    R=items();print(len(R),collections.Counter(r['cam'] for r in R),'err mm',np.percentile([r['e'] for r in R],[50,90,99]).round(2));C=collections.Counter((r['ses'][:8],r['cam']) for r in R if r['cam']=='iphone-1');print(C);print('sessions',len({r['ses'] for r in R}),'miss',sum(np.hypot(*r['t'])>170 for r in R))
    from real import warp
    T=[];rs=np.random.RandomState(2)
    for cam in('iphone-1','iphone-1','device-0','device-1','device-2','iphone-1'):
        q=[r for r in R if r['cam']==cam];r=q[rs.randint(len(q))];ia,ib=cv2.imread(r['a']),cv2.imread(r['b']);t=r['t'];w=[warp(i,r['H'],400,1.25) for i in(ia,ib)];p=[warp(i,r['H'],96,.5,*t) for i in(ia,ib)];cv2.circle(w[1],(int(200+t[0]/1.25),int(200-t[1]/1.25)),6,(255,0,255),1);cv2.circle(p[1],(48,48),3,(255,0,255),1);T.append(np.hstack(w+[cv2.resize(i,(400,400)) for i in p]))
    cv2.imwrite('/tmp/ds.jpg',np.vstack([np.hstack(T[i:i+2]) for i in(0,2,4)]))
