import glob,subprocess,cv2,numpy as np,json,sys
E='/home/claude/ext/';fx=[glob.glob(E+'Khoro*/tests/fixtures/')[0]+f'board{i}.png' for i in range(12)]
u={}
for f in sorted(glob.glob(E+'Khoro*/dataset/*/images/*.jpg')):u.setdefault(f.split('/')[-1].split('_jpg')[0],f)
ph=list(u.values())
L=(ph if len(sys.argv)>1 else fx[:3]+ph[2::15])+[E+'opencv-steel-darts/frame1_R.jpg',E+'opencv-steel-darts/frame1.jpg','/tmp/v8.png','/tmp/v12.png',E+'opencv-steel-darts/Bilder/IMG_20170423_164848.jpg',E+'opencv-steel-darts/Bilder/calibration_image.jpg',E+'deep-darts/d1_pred.JPG',E+'deep-darts/d2_pred.JPG']
open('/tmp/l','w').write('\n'.join(L));o=subprocess.run(['tool/build/install/tool/bin/tool','find','/tmp/l'],capture_output=True,text=True).stdout
T=[];sc=[]
open('/tmp/find.txt','w').write(o)
for l in o.splitlines():
    f,t,s,h=l.split('|');i=cv2.imread(f);
    if h!='null':
        H=np.array(eval('['+h+']')).reshape(3,3);k=max(i.shape)/640
        for r in(6.35,15.9,99,107,162,170):
            a=np.radians(np.arange(0,361,6));p=H@np.array([r*np.sin(a),r*np.cos(a),a*0+1]);cv2.polylines(i,[(p[:2]/p[2]).T.astype(np.int32)],False,(255,0,255),max(1,int(k)),cv2.LINE_AA)
        for q,c in((0,(0,255,255)),(90,(255,255,0))):
            a=np.radians(q);p=H@np.array([[16*np.sin(a),190*np.sin(a)],[16*np.cos(a),190*np.cos(a)],[1,1]]);p=(p[:2]/p[2]).T.astype(int);cv2.line(i,tuple(map(int,p[0])),tuple(map(int,p[1])),c,max(2,int(2*k)))
    s='-' if s=='null' else f'{float(s):.2f}';sc.append((s,int(t)));i=cv2.resize(i,(320,240));cv2.putText(i,s,(4,20),0,.6,(0,0,255),2);T.append(i)
while len(T)%6:T.append(T[0]*0)
cv2.imwrite('/tmp/F.jpg',np.vstack([np.hstack(T[i:i+6]) for i in range(0,len(T),6)]));print(sc)
