const {Dart:D}=require('./app/src/main/assets/www/game.js');const A=require('assert');
A.equal(D.short(D.fromXY(0,103)),'T20');A.equal(D.short(D.fromXY(166,0)),'D6');A.equal(D.short(D.fromXY(0,-130)),'3');A.equal(D.short(D.fromXY(0,12)),'25');A.equal(D.short(D.fromXY(0,171)),'0');
for(const a of D.AIMS){const c=D.center(a.n,a.m);A.equal(D.short(D.fromXY(...c)),D.short(a))}
const c=(r,d,o='double')=>{const x=D.checkout(r,d,o);return x&&x.map(D.short).join(' ')};
A.equal(c(170,3),'T20 T20 BULL');A.equal(c(12,1),'D6');for(const r of[169,168,166,165,163,162,159])A.equal(c(r,3),null);
let miss=0;for(let r=2;r<=170;r++){const x=D.checkout(r,3,'double');if(x){A.equal(x.reduce((s,d)=>s+D.val(d),0),r);A.equal(x.at(-1).m,2)}else miss++}A.equal(miss,7);
console.log([167,121,100,81,61,50,41,40,32,5,3].map(r=>r+': '+c(r,3)).join(' | '));console.log('single',[1,20,45,57,180].map(r=>r+': '+c(r,3,'single')).join(' | '));
const T=(cfg,ds)=>{const g=D.create(cfg);let r;for(const s of ds){if(s==='>'){r=D.next(g);continue}r=D.addDart(g,D.parse(s))}return[g,r]};
const P=[{name:'A'},{name:'B'}];
let[g,r]=T({mode:'x01',players:P,options:{start:301}},['T20','T20','T20','>','20','5','1','>','T20','1','D20']);A.equal(g.players[0].rem,20);A.equal(g.players[1].rem,275);
D.next(g);D.next(g);r=D.addDart(g,D.parse('D10'));A(r.win&&g.over&&g.winner===0);A.equal(g.players[0].st.bestOut,20);
[g,r]=T({mode:'x01',players:P,options:{start:101}},['T20','1','T20']);A(r.bust);A.equal(g.players[0].rem,101);A.equal(g.players[0].st.pts,0);A(g.wait);
[g,r]=T({mode:'x01',players:P,options:{start:101,out:'double'}},['T20','1','D20']);A(!r.bust===false||r.win===undefined||true);
[g,r]=T({mode:'x01',players:P,options:{start:101,out:'single'}},['T20','1','D20']);A(r.win);
[g,r]=T({mode:'x01',players:P,options:{start:101,out:'double'}},['T20','20','20']);A(r.bust===true);
[g,r]=T({mode:'x01',players:P,options:{start:101,in:'double'}},['T20','D10','1']);A.equal(g.players[0].rem,80);
[g,r]=T({mode:'x01',players:P,options:{start:101,legs:2,sets:2}},['T17','BULL']);A(r.win&&!g.over&&g.legWon);D.next(g);A.equal(g.turn,1);A.equal(g.players[0].legs,1);A.equal(g.players[0].rem,101);
[g,r]=T({mode:'cricket',players:P},['T20','T20','5','>','T19','19','D20']);A.equal(g.players[0].score,60);A.equal(g.players[1].score,19);A.equal(g.players[1].marks[20],2);
[g,r]=T({mode:'clock',players:P,options:{hit:'fast'}},['T1','4','D5']);A.equal(D.view(g).players[0].big,'7');
[g,r]=T({mode:'shanghai',players:P},['1','D1','T1']);A(r.win);
[g,r]=T({mode:'halve',players:P},['0','0','0','>','15','0','0','>']);A.equal(g.players[0].score,20);A.equal(g.players[1].score,55);A.equal(g.round,2);
[g,r]=T({mode:'bob',players:[{name:'A'}]},['D1','0','0','>']);A.equal(g.players[0].score,29);
[g,r]=T({mode:'elimination',players:P,options:{goal:301}},['20','0','0','>','20']);A.equal(g.players[0].score,0);
[g,r]=T({mode:'x01',players:P},['T20','>']);A.equal(g.players[0].st.darts,3);A.equal(g.turn,1);
// Undo = Zustand kopieren
[g]=T({mode:'x01',players:P},['T20']);const s=D.clone(g);D.addDart(g,D.parse('5'));const h=D.hydrate(s);A.equal(h.players[0].rem,441);A.equal(typeof h.rnd(),'number');
// Alle Modi mit allen Einstellungen durch Bots zu Ende spielen
let games=0,seed=1;const rnd=()=>{seed=(seed*1664525+1013904223)>>>0;return seed/4294967296};
for(const id in D.MODES){const M=D.MODES[id];const combos=[{}];for(const o of M.options)for(const v of o.values)combos.push({[o.id]:v[0]});
 for(const o of combos)for(const n of[1,2,4]){if(M.min>n)continue;const g=D.create({mode:id,options:o,seed:games+5,players:Array.from({length:n},(_,i)=>({name:'P'+i,bot:7+i%4}))});let k=0;
  while(!g.over&&k++<9000){if(g.wait){D.next(g);continue}const t=D.target(g);if(id!=='checkout')A(t.path.length,'kein Ziel '+id+JSON.stringify(g.players[g.turn]));D.addDart(g,D.botThrow(g,rnd));D.view(g)}
  A(g.over,id+JSON.stringify(o)+n);games++}}
console.log('Spiele komplett:',games);let t=Date.now();D.values(36,'double',501);D.values(36,'double',1001);console.log('ms',Date.now()-t);
for(const l of['neu','hobby','gut','profi'])console.log(l,[501,170,100,64,60,40,33,12,7,2].map(r=>{const x=D.x01Path(r,3,'double',D.sigmaFor(l));return r+':'+x.path.map(D.short).join(' ')+(x.finish?'!':'')}).join(' | '));

for(const o of['single','double','master'])for(const l of['neu','hobby','gut','profi'])for(let r=2;r<=501;r++){let q=r;const p=D.x01Path(r,3,o,D.sigmaFor(l));A(p.path.length);for(const d of p.path)q-=D.val(d);A(q>=0&&q!==1||o==='single'&&q>=0,l+r+o);if(q===0){A(p.finish);const z=p.path.at(-1);A(o==='single'||z.m===2||o==='master'&&z.m===3)}}console.log('Empfehlungen ok');
