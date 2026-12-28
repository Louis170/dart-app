import yaml,glob,numpy as np,json,collections
E=glob.glob('/home/claude/ext/Khoro*/dataset/')[0];nm=yaml.safe_load(open(E+'data.yaml'))['names'];print(nm[:12])
O=[20,1,18,4,13,6,10,15,2,17,3,19,7,16,8,11,14,9,12,5]
def reg(x,y):
    r=np.hypot(x,y)
    if r<=6.35:return 'D25'
    if r<=15.9:return 'S25'
    if r>170:return 'M'
    n=O[int(((np.degrees(np.arctan2(x,y))+369)%360)//18)%20];return ('T' if 99<=r<=107 else 'D' if r>=162 else 'S')+str(n)
if __name__=='__main__':
    c=collections.Counter();n=0;bad=[]
    for l in open('/tmp/find.txt'):
        f,t,s,h=l.strip().split('|')
        if 'dataset' not in f or h=='null' or float(s)<.75:bad.append((f[-60:-40],s));continue
        H=np.linalg.inv(np.array(eval('['+h+']')).reshape(3,3));import cv2;i=cv2.imread(f)
        for q in open(f.replace('/images/','/labels/').replace('.jpg','.txt')):
            q=q.split();k=nm[int(q[0])];b=list(map(float,q[1:]));
            if len(b)>4:xs,ys=b[0::2],b[1::2];b=[(min(xs)+max(xs))/2,(min(ys)+max(ys))/2,max(xs)-min(xs),max(ys)-min(ys)]
            p=H@np.array([b[0]*i.shape[1],b[1]*i.shape[0],1]);g=reg(*(p[:2]/p[2]));n+=1;c[(k,g)]+=1
            if n<25:print(k,g,(p[:2]/p[2]).round(),np.round(b[2:],2))
    print(n,len(bad),bad[:8])
