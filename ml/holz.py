import numpy as np,cv2
R=np.random.RandomState(7)
def fbm(h,w,sx,sy,o=4):
    a=np.zeros((h,w),np.float32);g=1
    for k in range(o):
        n=R.randn(max(3,int(h/sy*2**k)+3),max(3,int(w/sx*2**k)+3)).astype(np.float32);a+=g*cv2.resize(n,(w,h),interpolation=cv2.INTER_CUBIC);g*=.55
    return a
def plank(h,w,base,ring=.16):
    y,x=np.mgrid[:h,:w].astype(np.float32);cy=R.uniform(-.8,1.8)*h;warp=fbm(h,w,w/1.6,h/1.2,3)*h*.16
    d=np.abs(y+warp-cy)+((x-R.uniform(0,w))/w)**2*h*R.uniform(.2,1.1)
    if R.rand()<.55:
        kx,ky=R.uniform(.1,.9)*w,R.uniform(.25,.75)*h;q=np.exp(-(((x-kx)/(h*.55))**2+((y-ky)/(h*.28))**2));d+=q*h*.9
    v=np.sin(d*ring+fbm(h,w,w/3,h/3,2)*.8);v=np.sign(v)*np.abs(v)**.7*.5
    f=fbm(h,w,90,1.6,2)*.13+fbm(h,w,240,h/2,2)*.16
    p=(R.rand(h,w)<.004).astype(np.float32);p=cv2.GaussianBlur(p,(0,0),sigmaX=9,sigmaY=.6)*9
    l=1+.20*v+f*.55-p*.35;img=np.array(base,np.float32)[None,None]*l[...,None]**np.array([1.,1.15,1.35],np.float32)*R.uniform(.84,1.14)
    e=np.minimum(np.arange(h),np.arange(h)[::-1]);k=np.clip(e/3.,0,1)[:,None,None];img*=.35+.65*k;img[2:4]*=1.25
    return img
def wall(h,w,n,base):
    ph=h//n;o=[]
    for i in range(n):
        c=int(R.uniform(.25,.75)*w);a=plank(ph,w,base);b=plank(ph,w,base);r=np.where(np.arange(w)[None,:,None]<c,a,b);r[:,c-1:c+1]*=.3
        for s in(-9,9):
            for yy in(ph*.25,ph*.75):cv2.circle(r,(c+s,int(yy)),2,(20,13,10),-1,cv2.LINE_AA)
        o.append(r)
    return np.vstack(o)
def tile(img,e=48): # seamless left-right
    a=np.linspace(0,1,e)[None,:,None];l=img[:,:e].copy();r=img[:,-e:].copy();o=img[:,:-e].copy();o[:,:e]=l*a+r*(1-a);return o
sv=lambda n,i,q:cv2.imwrite(n,np.clip(i,0,255).astype(np.uint8)[...,::-1],[cv2.IMWRITE_WEBP_QUALITY,q])
sv('wood-wall.webp',tile(wall(540,848,5,(74,40,24))),62)
sv('wood-plank.webp',tile(plank(120,848,(118,66,36),.2)),66)
sv('wood-dark.webp',tile(plank(120,848,(62,33,22),.18)),62)
