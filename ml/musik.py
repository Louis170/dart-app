import numpy as np,scipy.signal as sg,wave,subprocess,base64
SR=44100;BPM=132;B=60/BPM;BARS=8;N=int(round(BARS*4*B*SR));R=np.random.RandomState(4)
f=lambda n:440*2**((n-69)/12)
def lp(x,c,q=.7,t='low'):
    s=sg.butter(2,min(.95,c/(SR/2)),t,output='sos');return sg.sosfilt(s,x)
def saw(fr,n,det=(0,)):
    t=np.arange(n)/SR;o=np.zeros(n)
    for d in det:
        g=fr*2**(d/1200);K=int(min(60,15000/g));ph=R.rand()*6.28
        for k in range(1,K+1):o+=np.sin(6.2832*g*k*t+ph*k)/k
    return o/len(det)*.6
def env(n,a,d,s=0,r=.01):
    t=np.arange(n)/SR;e=np.minimum(t/a,1)*(s+(1-s)*np.exp(-np.maximum(t-a,0)/d));k=int(r*SR);e[-k:]*=np.linspace(1,0,k);return e
def put(o,x,t,g=1):  # wraps around so that the loop is seamless
    i=int(round(t*SR));idx=(np.arange(len(x))+i)%N;np.add.at(o,idx,x*g)
def kick(l=.32,p=52):n=int(l*SR);t=np.arange(n)/SR;return np.tanh(1.6*np.sin(6.2832*(p*t+ (150-p)*.035*(1-np.exp(-t/.035))))*np.exp(-t/.13))
def snare():n=int(.22*SR);t=np.arange(n)/SR;return (lp(R.randn(n),1700,t='high')*np.exp(-t/.07)*.5+np.sin(6.2832*190*t)*np.exp(-t/.05)*.6)
def hat(d=.03):n=int(d*4*SR);t=np.arange(n)/SR;return lp(R.randn(n),7500,t='high')*np.exp(-t/d)
def tom(p):n=int(.4*SR);t=np.arange(n)/SR;return np.sin(6.2832*(p*t+p*.03*(1-np.exp(-t/.05))))*np.exp(-t/.16)
def rev(x,w=.25,T=1.1):
    n=int(T*SR);ir=np.stack([lp(R.randn(n)*np.exp(-np.arange(n)/SR/(T/5)),5000) for _ in(0,1)]);ir/=np.sqrt((ir**2).sum(1,keepdims=True));X=np.fft.rfft(x,axis=-1);return np.stack([x[c]+w*np.fft.irfft(X[c]*np.fft.rfft(np.pad(ir[c],(0,max(0,x.shape[1]-n)))[:x.shape[1]]),x.shape[1]) for c in(0,1)])
def st(o,pan=0):return np.stack([o*np.sqrt((1-pan)/2),o*np.sqrt((1+pan)/2)])*1.2
roots=[45,45,41,41,38,38,40,40]            # Am F Dm E
chord={45:[57,60,64],41:[57,60,65],38:[57,62,65],40:[56,59,64]}
# Ebene 1: Spannung
hb=np.zeros(N);bs=np.zeros(N);tk=np.zeros(N);pad=np.zeros(N);k=kick(.4,46)
for b in range(BARS):
    t=b*4*B
    for q in(0,2):put(hb,k,t+q*B,.95);put(hb,k,t+(q+.42)*B,.6)
    r=roots[b]
    for e in range(8):
        n=int(B/2*SR*.92);x=lp(saw(f(r),n,(-6,5)),260+e*40+b*25)*env(n,.006,.16,.25);put(bs,x,t+e*B/2,.75)
    for e in range(16):put(tk,hat(.012),t+e*B/4,.10+.09*(e%4==0))
    n=int(4*B*SR)
    for c in chord[r]:put(pad,lp(saw(f(c),n,(-9,0,8)),700)*env(n,.25,3,.8,.25),t,.17)
A=rev(st(hb,0)+st(bs,0)+st(pad,0),.22)+st(tk,.35)
# Ebene 2: Action, liegt taktgenau darueber
dr=np.zeros(N);b2=np.zeros(N);os_=np.zeros(N);br=np.zeros(N);K=kick(.3,55);S=snare()
for b in range(BARS):
    t=b*4*B;r=roots[b]
    for q in range(4):put(dr,K,t+q*B,1.);
    put(dr,K,t+2.75*B,.7)
    for q in(1,3):put(dr,S,t+q*B,.85)
    for e in range(8):put(dr,hat(.045 if e%2 else .02),t+e*B/2,.32)
    if b%4==3:
        for i,p in enumerate((180,150,120,95)):put(dr,tom(p),t+(3+i/4)*B,.8)
        for i in range(4):put(dr,S,t+(3+i/4)*B,.35+.12*i)
    for e in range(16):
        n=int(B/4*SR*.9);o=12 if e%4==2 else 0;x=np.tanh(1.8*lp(saw(f(r+o),n,(-7,7)),900+500*np.sin(e/16*3.14)))*env(n,.003,.09,.2);put(b2,x,t+e*B/4,.42)
    ch=chord[r]
    for e in range(16):
        n=int(B/4*SR*.85);c=ch[[0,1,2,1][e%4]]+12;x=lp(saw(f(c),n,(-10,0,10)),3200)*env(n,.004,.08,.15);put(os_,x,t+e*B/4,.26+.08*(e%4==0))
    for q,l in((0,.75),(1.5,.4),(2.5,.9)) if b%2==0 else((0,.5),(.75,.5),(1.5,1.)):
        n=int(l*B*SR)
        for c in ch+[r+12]:put(br,lp(saw(f(c),n,(-8,8)),2400)*env(n,.012,.35,.45,.04),t+q*B,.21)
C=rev(st(b2,0)+st(os_,-.3)+st(br,.18),.28)+st(dr,0)
duck=np.ones(N)
for q in range(BARS*4):i=int(q*B*SR);L=int(.16*SR);j=(np.arange(L)+i)%N;duck[j]=np.minimum(duck[j],.55+.45*np.linspace(0,1,L))
A=A*(.8+.2*duck)
def oneshot(L):return np.zeros(int(L*SR))
def ap(o,x,t,g=1):i=int(t*SR);n=min(len(x),len(o)-i);o[i:i+n]+=x[:n]*g
w=oneshot(4.4)
for t,cs,l in((0,(57,61,64),.2),(.22,(57,61,64),.2),(.44,(59,62,66),.2),(.66,(61,64,69),.62),(1.32,(62,66,69),.35),(1.7,(64,68,71),.35),(2.08,(57,61,64,69,73),2.1)):
    n=int(l*SR)
    for c in cs:ap(w,lp(saw(f(c),n,(-8,0,8)),3000)*env(n,.01,.9,.5,.08),t,.24)
    ap(w,kick(.35,50),t,.8)
for i in range(10):ap(w,S,1.7+i*.038,.2+.05*i)
ap(w,lp(R.randn(int(2*SR)),4000,t='high')*np.exp(-np.arange(int(2*SR))/SR/.7),2.08,.45);W=rev(st(w),.3)
h=oneshot(3.)
for t,c in((0,57),(.11,60),(.22,64),(.33,69),(.44,72),(.55,76)):n=int(.5*SR);ap(h,lp(saw(f(c),n,(-8,8)),4000)*env(n,.005,.2,.2),t,.4)
n=int(1.6*SR)
for c in(57,64,69,73,76):ap(h,lp(saw(f(c),n,(-9,0,9)),3500)*env(n,.01,.7,.4,.1),.7,.23)
ap(h,kick(.5,45),.7,1.);ap(h,lp(R.randn(n),4000,t='high')*np.exp(-np.arange(n)/SR/.5),.7,.45);H=rev(st(h),.3)
def out(n,x,peak):
    x=np.tanh(x/np.abs(x).max()*1.5)/np.tanh(1.5)*peak;d=(x.T*32767).astype(np.int16);w=wave.open(n+'.wav','wb');w.setparams((2,2,SR,0,'NONE',''));w.writeframes(d.tobytes());w.close();subprocess.run(['ffmpeg','-v','error','-y','-i',n+'.wav','-c:a','libvorbis','-q:a','2.5',n+'.ogg'],check=True);print(n,len(d)/SR,round(float(np.sqrt((x**2).mean())),3),abs(x[:,0]-x[:,-1]).max().round(3))
out('tense',A,.8);out('action',C,.8);out('win',W,.9);out('high',H,.9)
o='window.MUSIC={bpm:%d,loop:%r,'%(BPM,N/SR)+','.join(f'{n}:"{base64.b64encode(open(n+".ogg","rb").read()).decode()}"' for n in('tense','action','win','high'))+'};';open('/home/claude/dart/app/src/main/assets/www/music.js','w').write(o);print(len(o))
import cv2
rows=[]
for n in('tense','action','win','high'):
    a=np.frombuffer(wave.open(n+'.wav').readframes(10**8),np.int16)[::2]/32768;_,_,s=sg.stft(a,SR,nperseg=2048);s=20*np.log10(np.abs(s[:500])+1e-5);rows.append(cv2.resize(np.clip((s[::-1]+95)*3,0,255).astype(np.uint8),(1200,200)))
cv2.imwrite('m.png',cv2.applyColorMap(np.vstack(rows),cv2.COLORMAP_INFERNO))
