# TV-Seite mit laufendem Kamerabild pruefen
import http.server,threading,json,base64,sys,asyncio,numpy as np,cv2,time;sys.path.insert(0,'ml')
import sim6
m=sim6.Film(311,'/tmp/tv.raw');D=[(-60,40),(10,103),(70,-60)];
for q in D:m.throw(q,.1)
m.f.close();f=open('/tmp/tv.raw','rb');f.seek((m.n-1)*1280*720*3);im=np.frombuffer(f.read(),np.uint8).reshape(720,1280,3)
a=np.radians(np.arange(0,360,15));p=m.M@np.stack([232*np.sin(a),232*np.cos(a),a*0+1]);p=p[:2]/p[2];c=(p.max(1)+p.min(1))/2;s=min(720,(p.max(1)-p.min(1)).max()*1.06);x0,y0=max(0,c[0]-s/2),max(0,min(720-s,c[1]-s/2));cr=cv2.resize(im[int(y0):int(y0+s),int(x0):int(x0+s)],(900,900));H=m.M.copy();H[0]=(H[0]-x0*H[2])/s;H[1]=(H[1]-y0*H[2])/s
C=m.S['cam'];live=json.dumps(dict(H=(H/H[2,2]).flatten().tolist(),k=[],d=[dict(x=x,y=y,tx=x-110,ty=y+15) for x,y in D],jpg=base64.b64encode(cv2.imencode('.jpg',cr[...,::-1],[1,75])[1]).decode()));on=[True];hits=[0]
import subprocess
state=subprocess.run(['node','-e',"global.window=global;require('./app/src/main/assets/www/game.js');const D=window.Dart;const g=D.create({mode:'x01',options:{},players:[{name:'Louis'},{name:'Tatjana'}]});[[-60,40],[10,103]].forEach(q=>D.addDart(g,D.fromXY(q[0],q[1])));console.log(JSON.stringify(D.view(g)))"],capture_output=True,text=True).stdout
class S(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k):super().__init__(*a,directory='app/src/main/assets/www',**k)
    def log_message(s,*a):pass
    def do_GET(s):
        q=s.path.split('?')[0]
        if q in('/state','/live'):
            b=(state if q=='/state' else live if on[0] else '').encode();hits[0]+=q=='/live'
            if q=='/live':time.sleep(.08)
            s.send_response(200);s.send_header('Content-Length',str(len(b)));s.end_headers();s.wfile.write(b)
        else:super().do_GET()
h=http.server.ThreadingHTTPServer(('127.0.0.1',8099),S);threading.Thread(target=h.serve_forever,daemon=True).start()
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for w,hh in((1920,1080),(1280,720)):
            pg=await b.new_page(viewport={'width':w,'height':hh});E=[];pg.on('pageerror',lambda e:E.append(str(e)));on[0]=True;hits[0]=0;await pg.goto('http://127.0.0.1:8099/tv.html');await pg.wait_for_timeout(3000);await pg.screenshot(path=f'/tmp/tv{w}.png');print(w,'Bilder in 3 s',hits[0],E)
            print(await pg.evaluate("[...document.querySelectorAll('#a,#b,#c,#t,.gl,.ps')].filter(e=>{const r=e.getBoundingClientRect();return r.bottom>innerHeight+1||r.right>innerWidth+1}).map(e=>e.id||e.className)"))
        on[0]=False;await pg.wait_for_timeout(5500);await pg.screenshot(path='/tmp/tv_aus.png');print('ohne Kamera',await pg.evaluate("document.body.className"))
asyncio.run(main())
