"""Ganze Spielablaeufe an Louis' Scheibe, auch in falscher Reihenfolge. python3 sim6.py NAME"""
import sys;sys.path.insert(0,'ml')
import numpy as np,cv2,json
from gen5 import *
FPS=10;W,H_=1280,720
class Film:
    def __init__(s,seed,out):
        s.S=scene(seed,'L');s.R=np.random.RandomState(seed);s.f=open(out,'wb');s.n=0;s.darts=[];s.cmd=[];s.truth=[];s.light=1.;s.base=None;s.p=ldart(s.R);s.shift=np.zeros(2)
        a=np.radians(38);c,q=np.cos(a),np.sin(a);f=1500.;Z=900.;K=np.array([[f,0,W/2],[0,f,H_/2],[0,0,1]]);Rm=np.array([[c,0,0],[0,-1,0],[q,0,0.]]);P=np.stack([Rm[:,0],Rm[:,1],[0,0,Z]],1);s.M=K@P   # Scheibe (mm) -> Bild
        s.A=np.array([[.5,0,-260+.25],[0,-.5,260-.25],[0,0,1]]);s.draw()
    def draw(s):
        N=1040;t=G.ren(s.S['tex'],np.array(s.darts,np.float32).reshape(-1,38),s.S['L'],s.S['amb'],s.S['cam'],N,0,0,.5,4,7);t=np.sqrt(np.clip(t*s.S['exp'],0,2));s.base=cv2.GaussianBlur(np.clip(t,0,1).astype(np.float32)*255,(0,0),1.)
    def emit(s,person=None):
        j=s.R.normal(0,.25,2)+s.shift;T=np.array([[1,0,j[0]],[0,1,j[1]],[0,0,1.]]);im=s.base*s.light
        if person is not None:
            im=im.copy();x,arm=person;c=lambda p:(int(520+2*p[0]),int(520-2*p[1]));cv2.ellipse(im,c((x,-70)),(int(300),int(640)),0,0,360,(70,62,95),-1,cv2.LINE_AA);cv2.ellipse(im,c((x,150)),(150,190),0,0,360,(200,160,135),-1,cv2.LINE_AA)
            if arm is not None:cv2.line(im,c((x,-20)),c(arm),(75,66,100),100,cv2.LINE_AA);cv2.circle(im,c(arm),62,(205,160,138),-1,cv2.LINE_AA)
        o=cv2.warpPerspective(im,T@s.M@s.A,(W,H_),flags=cv2.INTER_AREA,borderValue=(28,28,30));o=o+s.R.normal(0,3,(H_//2,W//2,1)).astype(np.float32).repeat(2,0).repeat(2,1);s.f.write(np.clip(o,0,255).astype(np.uint8).tobytes());s.n+=1
    t=property(lambda s:s.n/FPS)
    def still(s,sec):
        for _ in range(int(sec*FPS)):s.emit()
    def throw(s,xy,wait=1.6):
        p=s.p.copy();p[0:2]=xy;p[2]=0;p[3:6]=G.direction(s.R)*[.6,.6,1];p[6]=s.R.rand()*6;s.darts.append(p);s.draw();s.truth.append((round(s.t,1),[round(float(v)) for v in xy]));s.still(wait)
    def person(s,sec,pull=None,come=1.,go=1.,side=1):
        """kommt herein, steht davor, zieht nach und nach die Darts, geht"""
        n=int(come*FPS)
        for i in range(n):s.emit((side*(420-300*(i+1)/n),None))
        m=int(sec*FPS);k=len(s.darts) if pull is None else pull
        for i in range(m):
            if k and i>=m*.3 and len(s.darts) and i%max(1,int(m*.6/k))==0 and k>0:s.darts.pop();s.draw();k-=1
            a=s.darts[-1][:2] if len(s.darts) else (40*np.sin(i*.9),30*np.cos(i*.7));s.emit((side*(120+18*np.sin(i*.5)),(a[0]+8*np.sin(i),a[1]+8)))
        while k>0 and len(s.darts):s.darts.pop();k-=1
        s.draw()
        for i in range(int(go*FPS)):s.emit((side*(120+300*(i+1)/(go*FPS)),None))
    def c(s,w):s.cmd.append(f'{s.t} {w}')
def normal(m):
    m.still(2)
    for r in range(2):
        for q in([(-60,40),(10,103),(70,-60)] if r==0 else [(0,-90),(-110,-20),(40,130)]):m.throw(q)
        m.person(2.5);m.still(1.5)
def zufrueh(m):
    # vor die Kamera gegangen, bevor der dritte Dart bestaetigt war; danach normale Runde
    m.still(2);m.throw((-60,40));m.throw((10,103));m.throw((70,-60),.5);m.person(2.5,come=.4);m.still(2.5);m.throw((0,-90));m.throw((-110,-20));m.throw((40,130));m.person(2.5);m.still(2)
def dazwischen(m):
    # Person laeuft nach zwei Darts davor, zieht nichts, geht, wirft dritten
    m.still(2);m.throw((-60,40));m.throw((10,103));m.person(3,pull=0);m.still(1.5);m.throw((70,-60));m.person(2.5);m.still(1.5);m.throw((0,-90));m.throw((-110,-20));m.throw((40,130));m.person(2.5);m.still(2)
def zweigezogen(m):
    # nach zwei Darts gezogen, dann neue Runde
    m.still(2);m.throw((-60,40));m.throw((10,103));m.person(2.5);m.still(2);m.throw((0,-90));m.throw((-110,-20));m.throw((40,130));m.person(2.5);m.still(2)
def handweiter(m):
    # Weiter gedrueckt, waehrend Person vor der Scheibe steht und die Darts noch stecken
    m.still(2);m.throw((-60,40));m.throw((10,103));m.throw((70,-60));n=10
    for i in range(n):m.emit((420-30*i,None))
    m.c('next');m.person(2.5,come=.1);m.still(2);m.throw((0,-90));m.throw((-110,-20));m.throw((40,130));m.person(2.5);m.still(2)
def nachtrag(m):
    # ein Dart prallt ab, wird erst nach dem Ziehen als Daneben eingetragen
    m.still(2);m.throw((-60,40));m.throw((10,103));m.still(1);m.c('miss');m.still(.5);m.person(2.5);m.still(2.5);m.throw((0,-90));m.throw((-110,-20));m.throw((40,130));m.person(2.5);m.still(2)
def licht(m):
    # Licht aendert sich und die Scheibe verrutscht beim Ziehen
    m.still(2);m.throw((-60,40));m.throw((10,103));m.throw((70,-60));m.person(2.5);m.light=.8;m.shift=np.array([5.,3.]);m.still(3);m.throw((0,-90));m.throw((-110,-20));m.throw((40,130));m.person(2.5);m.light=1.1;m.still(3);m.throw((20,20));m.still(1)
def runterfallen(m):
    # erster Dart faellt wieder heraus, niemand geht hin
    m.still(2);m.throw((-60,40));m.darts.pop();m.draw();m.still(2);m.throw((10,103));m.throw((70,-60));m.person(2.5);m.still(2)
def beimersten(m):
    # Person steht schon beim Start davor
    m.emit()
    m.person(2.5,come=.1);m.still(2.5);m.throw((0,-90));m.throw((-110,-20));m.throw((40,130));m.person(2.5);m.still(2)
if __name__=='__main__':
    for i,name in enumerate(sys.argv[1:]):
        m=Film(300+i,f'/tmp/g_{name}.raw');globals()[name](m);m.f.close();open(f'/tmp/g_{name}.cmd','w').write('\n'.join(m.cmd));json.dump(m.truth,open(f'/tmp/g_{name}.json','w'));print(name,m.t,m.truth,m.cmd)
