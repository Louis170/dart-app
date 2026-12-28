import numpy as np,cv2,random,glob
from PIL import Image,ImageDraw,ImageFont
ORDER=[20,1,18,4,13,6,10,15,2,17,3,19,7,16,8,11,14,9,12,5]
FONTS=[f for f in glob.glob('/usr/share/fonts/**/*.ttf',recursive=True) if any(k in f for k in('Sans','Arial','Helv','Lib','Ubuntu')) and 'Mono' not in f] or glob.glob('/usr/share/fonts/**/*.ttf',recursive=True)
TS,TMM=1040,.5
def make(seed):
    R=np.random.RandomState(seed);random.seed(seed);S=2;n=TS*S
    yy,xx=np.mgrid[:n,:n].astype(np.float32);x=(xx-n/2+.5)*TMM/S;y=(n/2-yy-.5)*TMM/S
    r=np.hypot(x,y);a=(np.degrees(np.arctan2(x,y))+9)%360;sec=(a//18).astype(int)%20;odd=sec%2==1
    def c(base,j):return np.clip(np.array(base,float)+R.uniform(-j,j,3),0,255)
    red=c([190,35,35],35) if R.rand()<.8 else c([205,95,50],25);grn=c([20,120,60],35);cream=c([225,210,175],28);blk=c([28,28,28],16)
    img=np.zeros((n,n,3),np.float32);surr=c(random.choice([[25,25,25],[25,25,25],[150,30,30],[30,40,110],[120,85,55],[200,195,185]]),20)
    img[:]=surr;img[r<225.5]=blk
    even=~odd
    m=r<170;img[m&even]=blk;img[m&odd]=cream
    ring=((r>99)&(r<107))|((r>162)&(r<170));img[ring&even]=red;img[ring&odd]=grn;img[r<15.9]=grn;img[r<6.35]=red
    # sisal texture + wear
    ns=R.randn(n//2,n//2).astype(np.float32);ns=cv2.resize(ns,(n,n));nl=cv2.resize(R.randn(14,14).astype(np.float32),(n,n),interpolation=cv2.INTER_CUBIC)
    img*=(1+ns*R.uniform(.02,.09)+nl*R.uniform(0,.08))[...,None]
    for _ in range(R.randint(0,900)):
        q=170*np.sqrt(R.rand());t=R.rand()*6.283;p=(int(n/2+q*np.cos(t)/TMM*S),int(n/2+q*np.sin(t)/TMM*S));cv2.circle(img,p,R.randint(1,4),[float(k) for k in img[p[1],p[0]]*R.uniform(.4,.8)],-1)
    if R.rand()<.25:
        for _ in range(R.randint(3,25)):
            p=R.uniform(-150,150,2);pts=[p]
            for _ in range(4):p=p+R.uniform(-14,14,2);pts.append(p)
            cv2.polylines(img,[(np.array(pts)/TMM*S+n/2).astype(np.int32)],False,(25,25,25),R.randint(1,5),cv2.LINE_AA)
    # numbers and brand text
    im=Image.fromarray(np.clip(img,0,255).astype(np.uint8));wc=tuple(int(k) for k in c([225,225,225],25));f=ImageFont.truetype(random.choice(FONTS),int(R.uniform(24,36)/TMM*S));rn=R.uniform(190,202)
    rot=R.rand()<.5
    for i,k in enumerate(ORDER):
        t=np.radians(i*18);l=Image.new('L',(200,200));ImageDraw.Draw(l).text((100,100),str(k),font=f,fill=255,anchor='mm')
        if rot:l=l.rotate(-i*18+(180 if 5<i<15 else 0),resample=Image.BICUBIC)
        l=l.resize((200*S//2,200*S//2));px=int(n/2+rn*np.sin(t)/TMM*S-l.width/2);py=int(n/2-rn*np.cos(t)/TMM*S-l.height/2);im.paste(wc,(px,py),l)
    img=np.array(im).astype(np.float32)
    if R.rand()<.7:
        w=R.uniform(.5,1.7)/2;wcol=c(random.choice([[190,190,190],[150,150,150],[90,90,90],[215,215,210]]),15);g=np.zeros((n,n),bool)
        for q in(6.35,15.9,99,107,162,170):g|=abs(r-q)<w
        da=np.abs(((a+9)%18)-9);g|=(r>15.9)&(r<R.choice([170,176]))&(np.minimum(a%18,18-a%18)*np.pi/180*r<w)
        if R.rand()<.5:g|=abs(r-R.uniform(178,214))<w
        img[g]=wcol
    if R.rand()<.6:cv2.circle(img,(n//2,n//2),int(R.uniform(218,226)/TMM*S),tuple(float(k) for k in wc),R.randint(2,8),cv2.LINE_AA)
    img=cv2.resize(np.clip(img,0,255).astype(np.uint8),(TS,TS),interpolation=cv2.INTER_AREA)
    # sRGB -> approx linear stored as 8bit sqrt-free (keep gamma 1.6 darkening)
    return img
if __name__=='__main__':
    from multiprocessing import Pool
    with Pool(2) as p:a=p.map(make,range(90))
    np.save('boards.npy',np.array(a))
