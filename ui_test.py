import asyncio,sys,json
from playwright.async_api import async_playwright
W='file:///home/claude/dart/app/src/main/assets/www/'
MOCK='''window.__log=[];window.__said=[];const S={};window.Native=new Proxy({info:()=>'{"version":"1.0","samples":3}',load:k=>S[k]||'',save:(k,v)=>{S[k]=v},tvStart:()=>'{"url":"http://192.168.178.42:8080"}',photo:()=>''},{get:(t,k)=>t[k]||((...a)=>{window.__log.push([k,...a])}),has:()=>true});'''
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=None) if False else await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    for nm,w,h in(('p',412,892),('l',892,412)):
        c=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=1);pg=await c.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
        await pg.add_init_script(MOCK);await pg.goto(W+'index.html');await pg.wait_for_timeout(300);await pg.screenshot(path=f'/tmp/{nm}1.png')
        await pg.click('[data-a=mode][data-v=x01]');await pg.click('[data-a=add]');await pg.fill('#setup input[data-i="1"]','Tom');await pg.screenshot(path=f'/tmp/{nm}2.png');await pg.click('[data-k=start][data-v="301"]');await pg.click('[data-a=start]')
        ev=lambda t,o:pg.evaluate('([t,o])=>onNative(t,o)',[t,o])
        await ev('state',{'s':'ready'});LV=json.load(open('/tmp/live.json'));await ev('live',LV)
        for i,(x,y) in enumerate([(0,103),(3,101),(-2,104)]):await ev('dart',{'id':i+1,'x':x,'y':y,'conf':.9})
        await pg.wait_for_timeout(1900);await ev('takeout',{'seen':True});await ev('dart',{'id':4,'x':0,'y':130,'conf':.9});await ev('takeout',{'seen':True});await ev('dart',{'id':5,'x':1,'y':103,'conf':.9});await ev('live',LV);await pg.wait_for_timeout(400);await pg.screenshot(path=f'/tmp/{nm}3.png');print('Musik',await pg.evaluate('[__ui.music.lv,__ui.music.on]'),await pg.evaluate("__ui.pron('Louis, du brauchst Triple 20, Bullseye. Checkout. Double Out.')"))
        r=await pg.evaluate('[__ui.g.players.map(p=>p.rem),__ui.g.turn,__said]');print(nm,r)
        await pg.click('[data-a=slot][data-v="0"]');await pg.wait_for_timeout(100);await pg.screenshot(path=f'/tmp/{nm}4.png');await pg.click('[data-a=mul][data-v="3"]');await pg.click('[data-a=key][data-v="19"]');r=await pg.evaluate('__ui.g.players[0].rem');assert r==301-180-57,r
        await pg.click('[data-a=undo]');assert await pg.evaluate('__ui.g.players[0].rem')==61;await pg.click('[data-a=undo]');assert await pg.evaluate('__ui.g.players[0].rem')==121
        await pg.evaluate('__ui.dart({n:20,m:3});__ui.dart({n:25,m:1});__ui.dart({n:18,m:2})');await pg.wait_for_timeout(200);await pg.screenshot(path=f'/tmp/{nm}5.png');print(await pg.evaluate('__said.slice(-6)'))
        await pg.click('[data-a=end]');await pg.click('[data-a=go][data-v=stats]');await pg.screenshot(path=f'/tmp/{nm}6.png');await pg.click('#stats [data-a=back]');await pg.click('[data-a=go][data-v=settings]');await pg.screenshot(path=f'/tmp/{nm}7.png');await pg.click('#settings [data-a=tv]');await pg.screenshot(path=f'/tmp/{nm}8.png');await pg.click('[data-a=close]')
        await pg.click('#settings [data-a=back]');await pg.click('[data-a=go][data-v=camera]');await ev('live',LV);await pg.wait_for_timeout(300);await pg.screenshot(path=f'/tmp/{nm}9.png');await pg.click('#camera [data-a=back]')
        await pg.click('[data-a=mode][data-v=cricket]');await pg.click('[data-a=addbot]');await pg.click('[data-a=start]');await pg.evaluate("__ui.dart({n:20,m:3,x:0,y:103});__ui.dart({n:19,m:2,x:-51,y:-157})");await ev('live',LV);await pg.wait_for_timeout(100);await pg.screenshot(path=f'/tmp/{nm}10.png')
        v=await pg.evaluate('JSON.stringify(Dart.view(__ui.g))')
        for m in ['clock','shanghai','halve','killer','highscore','bob','checkout','elimination']:
            await pg.click('#game [data-a=back]');await pg.click('[data-a=leave]');await pg.click(f'[data-a=mode][data-v={m}]');await pg.click('[data-a=start]');await pg.wait_for_timeout(30)
            for _ in range(3):await pg.evaluate("__ui.dart({n:1,m:2})")
        await pg.screenshot(path=f'/tmp/{nm}11.png')
        ov=await pg.evaluate("[...document.querySelectorAll('.screen.on *')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.right>innerWidth+2&&!e.closest('svg')&&!e.closest('.strip')}).map(e=>e.className).slice(0,5)");print('overflow',ov,'errors',errs)
    c=await b.new_context(viewport={'width':1920,'height':1080});pg=await c.new_page();await pg.goto(W+'tv.html')
    s=await pg.evaluate('''()=>{const g=Dart.create({mode:'x01',options:{start:501},players:[{name:'Louis'},{name:'Tom'},{name:'Anna'}]});['T20','T20','20'].forEach(d=>Dart.addDart(g,Dart.parse(d)));Dart.next(g);Dart.next(g);Dart.next(g);g.players[0].rem=121;const c=Dart.center(20,3);Dart.addDart(g,{n:20,m:3,x:c[0],y:c[1]});tvState(JSON.stringify(Dart.view(g)))}''');await pg.wait_for_timeout(200);await pg.screenshot(path='/tmp/tv1.png');await pg.evaluate('s=>tvState(s)',v);await pg.screenshot(path='/tmp/tv2.png');await b.close()
if __name__=="__main__":asyncio.run(main())
