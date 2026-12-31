# spielt viele Zufallsspiele mit dem Stadion-Moderator und prueft, dass es jeden Clip gibt
import asyncio,os,collections
from playwright.async_api import async_playwright
from ui_test import W
import sys;sys.path.insert(0,'/home/claude/voice2');from phr import Q
A=set(Q)
MOCK='''window.__said=[];window.__clips=[];const S={settings:JSON.stringify({voice:'sprecher',v13:1})};window.Native=new Proxy({info:()=>'{"version":"1.2.0","samples":3}',load:k=>S[k]||'',save:(k,v)=>{S[k]=v},tvStart:()=>'{"url":"http://192.168.178.42:8080"}',photo:()=>'',shelf:()=>%SHELF%,clipsOf:(d,j,f,r)=>{(window.__c=window.__c||[]).push(j)}},{get:(t,k)=>t[k]||((...a)=>{}),has:()=>true});'''
import json
MOCK=MOCK.replace('%SHELF%',json.dumps(json.dumps(sorted(A))))
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();pg=await b.new_page(viewport={'width':412,'height':892});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));await pg.add_init_script(MOCK);await pg.goto(W+'index.html');C=[]
    await pg.click('[data-a=go][data-v=settings]');await pg.wait_for_timeout(200);await pg.screenshot(path='/tmp/st1.png');await pg.click('[data-a=voice][data-v=sprecher]');await pg.click('#settings [data-a=back]');first=True
    for m in ['x01','x01','x01','cricket','clock','shanghai','halve','killer','highscore','bob','checkout','elimination']:
        await pg.click(f'[data-a=mode][data-v={m}]')
        if first:
            await pg.click('[data-a=add]');first=False;await pg.fill('#setup input[data-i="1"]','Tatjana')
        await pg.click('[data-a=start]')
        await pg.evaluate('''()=>{for(let i=0;i<400&&!__ui.g.over;i++){const r=Math.random(),g=__ui.g;if(g.wait){onNative('takeout',{});continue}const t=Dart.target(g).path[0];const d=r<.45&&t?t:r<.5?{n:25,m:2}:r<.55?{n:25,m:1}:r<.6?{n:0,m:0}:{n:1+Math.floor(Math.random()*20),m:1+Math.floor(Math.random()*3)};__ui.dart({n:d.n,m:d.m})}}''')
        C+=await pg.evaluate('(()=>{const c=window.__c||[];window.__c=[];return c.map(JSON.parse)})()');await pg.wait_for_timeout(100)
        await pg.click('[data-a=end]') if await pg.evaluate('__ui.g.over') else [await pg.click('#game [data-a=back]'),await pg.click('[data-a=leave]')]
    ks=collections.Counter(k for c in C for k,_ in c);print('Ansagen',len(C),'fehlende Clips',[k for k in ks if k and k not in A],'frei gesprochen',ks[''],collections.Counter(t for c in C for k,t in c if not k).most_common(12));print(errs);[print(' + '.join(k or f'"{t}"' for k,t in c)) for c in C[:26]]
asyncio.run(main())
