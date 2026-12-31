# Ablauf in der Oberflaeche: falsche Reihenfolge, Nachtragen, von allein weiter
import asyncio
from playwright.async_api import async_playwright
from ui_test import W
MOCK='''const S={settings:JSON.stringify({voice:'neu',v13:1})};window.Native=new Proxy({info:()=>'{"version":"1.3.0","samples":3}',load:k=>S[k]||'',save:(k,v)=>{S[k]=v},shelf:()=>'[]',tvStart:()=>'{"url":""}',photo:()=>''},{get:(t,k)=>t[k]||((...a)=>{}),has:()=>true});'''
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();pg=await b.new_page(viewport={'width':412,'height':892});E=[];pg.on('pageerror',lambda e:E.append(str(e)));await pg.add_init_script(MOCK);await pg.goto(W+'index.html');J=pg.evaluate
    await pg.click('[data-a=mode][data-v=x01]');await pg.click('[data-a=add]');await pg.click('[data-a=start]')
    D=lambda x,y,i:J(f"onNative('dart',{{x:{x},y:{y},id:{i},conf:.7,tx:{x-90},ty:{y+10}}})")
    st=lambda:J("({t:__ui.g.turn,d:__ui.g.darts.length,w:__ui.g.wait,r:__ui.g.players.map(p=>p.rem)})")
    await J("onNative('board',{empty:true})");await J("onNative('board',{empty:false})")
    await D(-60,40,1);await D(10,103,2);print('zwei Darts',await st())
    await J("onNative('takeout',{seen:false})");print('heruntergefallen, bleibt dran',await st())
    await J("onNative('takeout',{seen:true})");await J("onNative('board',{empty:true})");print('zu frueh gezogen',await st());await pg.screenshot(path='/tmp/late.png')
    await pg.click('[data-a=late]');print('nachtragen offen',await st());await pg.click('[data-a=key][data-v="5"]');print('nachgetragen',await st());await pg.wait_for_timeout(2300);print('von allein weiter',await st())
    await J("onNative('board',{empty:false})");await D(0,103,3);await D(1,103,4);await D(2,103,5);print('drei Darts',await st());await pg.wait_for_timeout(2300);print('Darts stecken noch, wartet',await st())
    await pg.click('[data-a=slot][data-v="0"]');await J("onNative('takeout',{seen:true})");await J("onNative('board',{empty:true})");print('gezogen waehrend Korrektur offen',await st());await pg.click('[data-a=key][data-v="1"]');await pg.wait_for_timeout(2300);print('nach Korrektur weiter',await st());print(E)
    await J("onNative('rings',{r:[6.8,16.2,97.2,106.8,162,172.4]})");print('Ringe',await J("[Dart.short(Dart.fromXY(0,98)),Dart.short(Dart.fromXY(0,171.5))]"))
asyncio.run(main())
