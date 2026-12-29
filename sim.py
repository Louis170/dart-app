"""Echtes Wurfvideo so verfremden, als würde man es mit dem Handy in der Hand vom Bildschirm abfilmen."""
import cv2,numpy as np,sys
def shaky(frames,fps,out,seed=1,amp=1.0,noise=5,flick=.06,moire=.05,cut=None):
    R=np.random.RandomState(seed);f=open(out,'wb');n=0;st=np.zeros(8);v=np.zeros(8);truth=[]
    sc=np.array([26,20,.022,.018,.022,.015,2.2e-5,1.6e-5])*amp   # x,y,rot,scale,shear..,persp
    for k,i in enumerate(frames):
        h,w=i.shape[:2];v=v*.86+R.randn(8)*.13;st=st*.985+v*.35
        if R.rand()<1/(fps*4):st[:2]+=R.randn(2)*1.1          # kurzer Stoß
        s=st*sc;c,q=np.cos(s[2]),np.sin(s[2]);z=1+s[3];T=np.array([[1,0,-w/2],[0,1,-h/2],[0,0,1]]);M=np.array([[z*c,-z*q+s[4],s[0]],[z*q,z*c*(1+s[5]),s[1]],[s[6],s[7],1]]);M=np.linalg.inv(T)@M@T
        j=cv2.warpPerspective(i,M,(w,h),borderMode=cv2.BORDER_REFLECT).astype(np.float32);sp=np.hypot(*(v[:2]*sc[:2]))
        if sp>3:b=int(min(9,sp))|1;K=np.zeros((b,b),np.float32);K[b//2]=1/b;j=cv2.filter2D(j,-1,cv2.warpAffine(K,cv2.getRotationMatrix2D((b//2,b//2),np.degrees(np.arctan2(v[1],v[0])),1),(b,b)))
        y=np.arange(h)[:,None,None];x=np.arange(w)[None,:,None];j=j*(1+flick*np.sin(6.28*(y/h*1.7+n*.37)))*(1+moire*np.sin(x*.21+y*.05+st[0]*3)*np.sin(y*.19+st[1]*3));j=j+cv2.resize(R.randn(h//2,w//2,3).astype(np.float32),(w,h))*noise
        j=np.clip(j,0,255).astype(np.uint8)
        if cut and cut[0]<n/fps<cut[1]:j=cv2.GaussianBlur(cv2.resize(cv2.imread('/tmp/v91.jpg'),(w,h)),(0,0),9)
        f.write(j[...,::-1].tobytes());truth.append(M);n+=1
    np.save(out+'.npy',np.array(truth));return n
if __name__=='__main__':
    c=cv2.VideoCapture('/home/claude/ext/opencv-steel-darts/Darts/Darts_Testvideo_9.mp4');F=[]
    k=0
    while 1:
        o,i=c.read()
        if not o:break
        if k%2==0:F.append(cv2.resize(i,(1280,720),interpolation=cv2.INTER_AREA))
        k+=1
    fps=len(F)/34.6;print(len(F),fps);shaky(F,fps,'/tmp/w1.raw',1,1.);shaky(F,fps,'/tmp/w0.raw',2,.12);shaky(F,fps,'/tmp/w2.raw',3,1.8,noise=8,flick=.1,moire=.09);shaky(F,fps,'/tmp/w3.raw',4,0,noise=5)
