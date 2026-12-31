/* Spiellogik, ohne Oberfläche. Ein Dart ist {n:0..20|25, m:0..3, x, y} (x,y in mm ab Mitte, optional). */
(function (root) {
'use strict';
const ORDER = [20,1,18,4,13,6,10,15,2,17,3,19,7,16,8,11,14,9,12,5];
const R = { bull: 6.35, outer: 15.9, t0: 99, t1: 107, d0: 162, d1: 170 };
const val = d => d.n * d.m;
function fromXY(x, y) {
  const r = Math.hypot(x, y); let n = 0, m = 0;
  if (r <= R.bull) { n = 25; m = 2; } else if (r <= R.outer) { n = 25; m = 1; }
  else if (r <= R.d1) {
    const a = (Math.atan2(x, y) * 180 / Math.PI + 369) % 360; n = ORDER[Math.floor(a / 18) % 20];
    m = r >= R.t0 && r <= R.t1 ? 3 : r >= R.d0 ? 2 : 1;
  }
  return { n, m, x: Math.round(x * 10) / 10, y: Math.round(y * 10) / 10 };
}
function center(n, m) {
  if (!m) return [0, 200]; if (n === 25) return m === 2 ? [0, 0] : [0, 11];
  const a = ORDER.indexOf(n) * 18 * Math.PI / 180, r = m === 3 ? 103 : m === 2 ? 166 : 134.5;
  return [r * Math.sin(a), r * Math.cos(a)];
}
const short = d => !d || !d.m ? '0' : d.n === 25 ? (d.m === 2 ? 'BULL' : '25') : (d.m === 3 ? 'T' : d.m === 2 ? 'D' : '') + d.n;
const spoken = d => !d || !d.m ? 'Daneben' : d.n === 25 ? (d.m === 2 ? 'Bullseye' : 'Single Bull') : (d.m === 3 ? 'Triple ' : d.m === 2 ? 'Doppel ' : '') + d.n;
const parse = s => s === 'BULL' ? { n: 25, m: 2 } : s === '25' ? { n: 25, m: 1 } : s === '0' ? { n: 0, m: 0 } : s[0] === 'T' ? { n: +s.slice(1), m: 3 } : s[0] === 'D' ? { n: +s.slice(1), m: 2 } : { n: +s, m: 1 };

/* ---------- beste Ziele ---------- */
const AIMS = []; for (let n = 1; n <= 20; n++) for (let m = 1; m <= 3; m++) AIMS.push({ n, m }); AIMS.push({ n: 25, m: 1 }, { n: 25, m: 2 });
let seed = 12345; const srand = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };
const gauss = rnd => Math.sqrt(-2 * Math.log(1 - rnd())) * Math.cos(2 * Math.PI * rnd());
const distCache = {}, valueCache = {};
function dists(sigma) { // Trefferverteilung je Ziel bei gegebener Streuung
  if (distCache[sigma]) return distCache[sigma];
  seed = 777; const N = 1500, pts = []; for (let i = 0; i < N; i++) pts.push([gauss(srand) * sigma, gauss(srand) * sigma]);
  return distCache[sigma] = AIMS.map(a => {
    const c = center(a.n, a.m), h = {};
    for (const p of pts) { const d = fromXY(c[0] + p[0], c[1] + p[1]), k = d.n * 4 + d.m; h[k] = (h[k] || 0) + 1 / N; }
    return Object.entries(h).map(([k, p]) => ({ n: k >> 2, m: k & 3, p }));
  });
}
const outOk = (d, out) => out === 'single' || d.m === 2 || (out === 'master' && d.m === 3);
const minLeft = out => out === 'single' ? 1 : 2;
function values(sigma, out, upto) { // erwartete Zahl Darts bis zum Checkout
  const key = sigma + out, D = dists(sigma); const T = valueCache[key] || (valueCache[key] = { V: [0], A: [null] });
  for (let r = T.V.length; r <= upto; r++) {
    let best = Infinity, ba = null;
    if (r >= minLeft(out)) D.forEach((h, i) => {
      const left = r - val(AIMS[i]); if (!(left >= minLeft(out) || (left === 0 && outOk(AIMS[i], out)))) return;
      if (sigma >= 25 && AIMS[i].m === 3 && (AIMS[i].n < 14 || r <= 60)) return; if (r > 180 && sigma < 60 && AIMS[i].n < 19) return;
      let stay = 0, e = 1;
      for (const o of h) {
        const q = r - o.n * o.m;
        if (o.m && q === 0 && outOk(o, out)) continue;
        if (!o.m || q < minLeft(out)) { stay += o.p; if (o.m) e += o.p * .7; } else e += o.p * T.V[q];
      }
      if (stay < .9999) { const v = e / (1 - stay); if (v < best - 1e-9) { best = v; ba = AIMS[i]; } }
    });
    T.V[r] = best === Infinity ? 1e4 : best; T.A[r] = ba;
  }
  return T;
}
const FAV = { 16: 0, 20: 0, 18: 1, 12: 1, 8: 1, 10: 2, 14: 2, 4: 2, 6: 3, 2: 4, 1: 6 };
const dcost = n => n === 25 ? 15 : n in FAV ? FAV[n] : 5;
const scost = d => d.n === 25 ? (d.m === 2 ? 14 : 8) : d.m === 3 ? 10 + (20 - d.n) * .55 : d.m === 2 ? 16 : 2 + (20 - d.n) * .1;
const coCache = {};
function checkout(r, darts, out) { // klassischer Checkout-Weg
  const key = r + '/' + darts + out; if (key in coCache) return coCache[key];
  let best = null, bc = Infinity;
  if (r <= (out === 'double' ? 170 : 180)) {
    const go = (rem, left, path, cost) => {
      if (cost >= bc) return;
      for (const a of AIMS) {
        const q = rem - val(a);
        if (q === 0 && outOk(a, out)) { const c = cost + (a.m === 2 ? 8 + dcost(a.n) : a.m === 1 ? scost(a) : 4 + scost(a)); if (c < bc) { bc = c; best = path.concat(a); } }
        else if (q >= minLeft(out) && left > 1 && q <= (left - 1) * 60) go(q, left - 1, path.concat(a), cost + scost(a) + 11);
      }
    };
    go(r, darts, [], 0);
  }
  return coCache[key] = best;
}
function x01Path(r, darts, out, sigma) { // sigma 0 = klassisch
  if (sigma <= 14) { const c = checkout(r, darts, out); if (c) return { path: c, finish: true }; sigma = Math.max(8, sigma); }
  const T = values(sigma, out, r), path = []; let q = r;
  for (let i = 0; i < darts && q > 0; i++) { const a = T.A[q]; if (!a) break; path.push(a); q -= val(a); if (q === 0) return { path, finish: true }; if (q < 0) break; }
  return { path, finish: false };
}
const SIG = [[12, 60], [20, 48], [30, 36], [40, 28], [50, 22], [60, 18], [75, 13], [90, 9], [105, 7]];
function sigmaFor(level, avg) {
  if (level === 'profi') return 0; if (level === 'gut') return 18; if (level === 'hobby') return 30; if (level === 'neu') return 48;
  if (!avg) return 36; let b = SIG[0]; for (const s of SIG) if (Math.abs(s[0] - avg) < Math.abs(b[0] - avg)) b = s; return b[1];
}

/* ---------- Spielmodi ---------- */
const S = (n, m) => ({ n, m });
const opt = (id, label, values, def) => ({ id, label, values, def });
const MODES = {
  x01: { name: 'X01', sub: '301, 501 und mehr', info: 'Vom Startwert genau auf 0 herunterspielen.',
    options: [opt('start', 'Startwert', [[101, '101'], [170, '170'], [201, '201'], [301, '301'], [501, '501'], [701, '701'], [1001, '1001']], 501),
      opt('out', 'Checkout', [['single', 'Single Out'], ['double', 'Double Out'], ['master', 'Master Out']], 'double'),
      opt('in', 'Einstieg', [['single', 'Single In'], ['double', 'Double In'], ['master', 'Master In']], 'single'),
      opt('legs', 'Legs pro Satz', [[1, '1'], [2, '2'], [3, '3'], [4, '4'], [5, '5']], 1), opt('sets', 'Sätze zum Sieg', [[1, '1'], [2, '2'], [3, '3'], [4, '4'], [5, '5']], 1)],
    init(p, g) { p.rem = g.o.start; p.open = g.o.in === 'single'; },
    startTurn(g, p) { p.back = p.rem; p.wasOpen = p.open; },
    dart(g, p, d) {
      if (!p.open) { if (d.m === 2 || (g.o.in === 'master' && d.m === 3)) p.open = true; else return { pts: 0 }; }
      const q = p.rem - val(d);
      if (q === 0 && outOk(d, g.o.out)) { p.rem = 0; return { pts: val(d), win: true }; }
      if (q < minLeft(g.o.out)) { p.rem = p.back; p.open = p.wasOpen; return { pts: 0, bust: true, end: true }; }
      p.rem = q; return { pts: val(d) };
    },
    target(g, p) {
      if (!p.open) { const f = S(16, 2); return { path: [f], text: g.o.in === 'double' ? 'Doppel zum Einstieg' : 'Doppel oder Triple zum Einstieg' }; }
      const r = x01Path(p.rem, 3 - g.darts.length, g.o.out, sigmaFor(p.level, avg3(p))); return { path: r.path, finish: r.finish, text: r.finish ? 'Checkout' : 'Bestes Ziel' };
    },
    big: p => p.rem, rank: p => p.rem },
  cricket: { name: 'Cricket', sub: '15 bis 20 und Bull', info: 'Jede Zahl dreimal treffen, danach mit offenen Zahlen punkten.',
    options: [opt('variant', 'Variante', [['normal', 'Standard'], ['cut', 'Cut Throat'], ['none', 'Ohne Punkte']], 'normal')],
    nums: [20, 19, 18, 17, 16, 15, 25],
    init(p) { p.marks = {}; this.nums.forEach(n => p.marks[n] = 0); p.score = 0; },
    dart(g, p, d) {
      if (!(d.n in p.marks) || !d.m) return { pts: 0, count: 0 };
      const old = p.marks[d.n], neu = old + d.m; p.marks[d.n] = Math.min(3, neu); const extra = Math.max(0, neu - Math.max(3, old)); let pts = 0;
      if (extra && g.o.variant !== 'none') {
        const open = g.players.filter(q => q !== p && q.marks[d.n] < 3);
        if (g.o.variant === 'cut') open.forEach(q => { q.score += extra * d.n; }); else if (open.length) { pts = extra * d.n; p.score += pts; }
      }
      const closed = this.nums.every(n => p.marks[n] >= 3);
      const best = g.o.variant === 'none' || g.players.every(q => q === p || (g.o.variant === 'cut' ? p.score <= q.score : p.score >= q.score));
      return { pts, win: closed && best, count: d.m, closedNow: old < 3 && neu >= 3 };
    },
    target(g, p) {
      const others = g.players.filter(q => q !== p), lead = others.length ? Math.max(...others.map(q => q.score)) : 0, mine = this.nums.filter(n => p.marks[n] < 3);
      const sc = this.nums.filter(n => p.marks[n] >= 3 && others.some(q => q.marks[n] < 3)); let n;
      if (g.o.variant === 'normal' && sc.length && (p.score < lead || !mine.length)) n = sc[0]; else n = mine[0] || sc[0] || 20;
      return { path: [S(n, n === 25 ? 2 : 3)], text: p.marks[n] >= 3 ? 'Punkte holen' : 'Zahl schließen' };
    },
    big: p => p.score, rank: (p, g) => g.o.variant === 'cut' ? p.score : -p.score },
  clock: { name: 'Around the Clock', sub: 'Von 1 bis 20', info: 'Alle Zahlen der Reihe nach treffen.',
    options: [opt('hit', 'Was zählt', [['any', 'Alle Felder'], ['fast', 'Doppel und Triple überspringen'], ['double', 'Nur Doppel'], ['triple', 'Nur Triple']], 'any'),
      opt('dir', 'Richtung', [['up', '1 bis 20'], ['down', '20 bis 1']], 'up'), opt('bull', 'Bull am Ende', [[1, 'Ja'], [0, 'Nein']], 1)],
    init(p) { p.pos = 0; }, len: g => 20 + g.o.bull, num: (g, i) => i >= 20 ? 25 : g.o.dir === 'up' ? i + 1 : 20 - i,
    dart(g, p, d) {
      const n = this.num(g, p.pos), h = g.o.hit; let ok = d.n === n && d.m > 0;
      if (h === 'double') ok = ok && d.m === 2; if (h === 'triple') ok = ok && (d.m === 3 || (n === 25 && d.m === 2));
      if (!ok) return { pts: 0, count: 0 };
      const step = h === 'fast' && n !== 25 ? d.m : 1; p.pos = p.pos < 20 ? Math.min(20, p.pos + step) : p.pos + 1;
      return { pts: 0, count: 1, win: p.pos >= this.len(g) };
    },
    target(g, p) { const n = this.num(g, p.pos), h = g.o.hit; return { path: [S(n, h === 'double' ? 2 : h === 'triple' ? (n === 25 ? 2 : 3) : h === 'fast' && n !== 25 ? 3 : 1)], text: 'Nächste Zahl' }; },
    big(p, g) { const n = this.num(g, Math.min(p.pos, this.len(g) - 1)); return n === 25 ? 'Bull' : n; }, rank: p => -p.pos },
  shanghai: { name: 'Shanghai', sub: 'Single, Doppel, Triple', info: 'Jede Runde eine Zahl. Single, Doppel und Triple in einer Aufnahme gewinnt sofort.',
    options: [opt('rounds', 'Runden', [[7, '7'], [10, '10'], [20, '20']], 7)], rounds: g => g.o.rounds,
    init(p) { p.score = 0; },
    dart(g, p, d) { if (d.n !== g.round || !d.m) return { pts: 0, count: 0 }; p.score += val(d); const ms = new Set(g.darts.concat(d).filter(q => q.n === g.round).map(q => q.m)); return { pts: val(d), count: 1, win: ms.has(1) && ms.has(2) && ms.has(3), shanghai: true }; },
    target(g) { const had = new Set(g.darts.filter(q => q.n === g.round).map(q => q.m)); const alive = g.darts.every(q => q.n === g.round && q.m) && had.size === g.darts.length; const m = alive ? [3, 2, 1].find(k => !had.has(k)) : 3; return { path: [S(g.round, m || 3)], text: 'Zahl dieser Runde' }; },
    big: p => p.score, rank: p => -p.score },
  halve: { name: 'Halve It', sub: 'Triff oder halbiere', info: 'Jede Runde ein Ziel. Ohne Treffer halbieren sich deine Punkte.', options: [],
    goals: [15, 16, 'D', 17, 18, 'T', 19, 20, 25], rounds() { return this.goals.length; },
    init(p) { p.score = 40; }, startTurn(g, p) { p.hits = 0; },
    ok(goal, d) { return d.m > 0 && (goal === 'D' ? d.m === 2 : goal === 'T' ? d.m === 3 : d.n === goal); },
    dart(g, p, d) { if (!this.ok(this.goals[g.round - 1], d)) return { pts: 0, count: 0 }; p.hits++; p.score += val(d); return { pts: val(d), count: 1 }; },
    endTurn(g, p) { if (!p.hits) { p.score = Math.floor(p.score / 2); return 'Halbiert. ' + p.score; } },
    target(g) { const q = this.goals[g.round - 1]; return { path: [q === 'D' ? S(20, 2) : q === 'T' ? S(20, 3) : S(q, q === 25 ? 1 : 3)], text: q === 'D' ? 'Beliebiges Doppel' : q === 'T' ? 'Beliebiges Triple' : 'Ziel dieser Runde' }; },
    big: p => p.score, rank: p => -p.score },
  killer: { name: 'Killer', sub: 'Party ab 2 Spielern', info: 'Triff dein eigenes Doppel, dann bist du Killer und nimmst den anderen Leben.', min: 2,
    options: [opt('lives', 'Leben', [[3, '3'], [5, '5'], [7, '7']], 3), opt('field', 'Feld', [['double', 'Nur Doppel'], ['any', 'Ganze Zahl']], 'double')],
    init(p, g, i) { p.lives = g.o.lives; p.killer = false; p.num = g.nums[i]; },
    dart(g, p, d) {
      if (!d.m || (g.o.field === 'double' && d.m !== 2)) return { pts: 0 }; const q = g.players.find(z => z.num === d.n && !z.out); if (!q) return { pts: 0 };
      if (q === p) { if (p.killer) return { pts: 0 }; p.killer = true; return { pts: 0, say: p.name + ' ist Killer' }; }
      if (!p.killer) return { pts: 0 }; q.lives--; let say = q.name + ' verliert ein Leben'; if (q.lives <= 0) { q.out = true; say = q.name + ' ist raus'; }
      return { pts: 0, say, win: g.players.filter(z => !z.out).length === 1 };
    },
    target(g, p) { const m = g.o.field === 'double' ? 2 : 1; if (!p.killer) return { path: [S(p.num, m)], text: 'Werde Killer' }; const v = g.players.filter(z => z !== p && !z.out).sort((a, b) => (b.killer - a.killer) || (a.lives - b.lives))[0]; return v ? { path: [S(v.num, m)], text: 'Angriff auf ' + v.name } : { path: [] }; },
    big: p => '♥'.repeat(Math.max(0, p.lives)) || 'Raus', rank: p => -p.lives },
  highscore: { name: 'High Score', sub: 'So viele Punkte wie möglich', info: 'Wer nach allen Runden die meisten Punkte hat, gewinnt.',
    options: [opt('rounds', 'Runden', [[5, '5'], [8, '8'], [10, '10'], [15, '15']], 8)], rounds: g => g.o.rounds,
    init(p) { p.score = 0; }, dart(g, p, d) { p.score += val(d); return { pts: val(d) }; },
    target(g, p) { const s = sigmaFor(p.level, avg3(p)) || 8, D = dists(s); let b = 0, bi = 0; D.forEach((h, i) => { if (AIMS[i].n < 19 && s < 60) return; const e = h.reduce((a, o) => a + o.p * o.n * o.m, 0); if (e > b + 1e-9) { b = e; bi = i; } }); return { path: [AIMS[bi]], text: 'Bestes Ziel' }; },
    big: p => p.score, rank: p => -p.score },
  bob: { name: "Bob's 27", sub: 'Doppel-Training', info: 'Start mit 27 Punkten. Jede Runde drei Darts auf ein Doppel, ohne Treffer wird abgezogen.', options: [], rounds: () => 21,
    init(p) { p.score = 27; }, startTurn(g, p) { p.hits = 0; }, num: g => g.round === 21 ? 25 : g.round,
    dart(g, p, d) { const n = this.num(g); if (d.n === n && d.m === 2) { p.hits++; p.score += 2 * n; return { pts: 2 * n, count: 1 }; } return { pts: 0, count: 0 }; },
    endTurn(g, p) { if (!p.hits) { p.score -= 2 * this.num(g); if (p.score <= 0) { p.score = 0; p.out = true; return 'Keine Punkte mehr, ' + p.name + ' ist raus'; } } },
    target(g) { return { path: [S(this.num(g), 2)], text: 'Doppel dieser Runde' }; }, big: p => p.score, rank: p => -p.score },
  checkout: { name: 'Checkout-Training', sub: 'Zufällige Restwerte', info: 'Jede Runde ein neuer Restwert, drei Darts zum Auschecken.',
    options: [opt('max', 'Höchster Rest', [[40, '40'], [60, '60'], [100, '100'], [170, '170']], 60), opt('out', 'Checkout', [['single', 'Single Out'], ['double', 'Double Out'], ['master', 'Master Out']], 'double'), opt('rounds', 'Runden', [[5, '5'], [10, '10'], [20, '20']], 10)], rounds: g => g.o.rounds,
    init(p) { p.score = 0; p.rem = 0; }, startTurn(g, p) { let r; do r = 2 + Math.floor(g.rnd() * (g.o.max - 1)); while (!checkout(r, 3, g.o.out)); p.rem = r; },
    dart(g, p, d) { const q = p.rem - val(d); if (q === 0 && outOk(d, g.o.out)) { p.rem = 0; p.score++; return { pts: 0, end: true, count: 1, say: 'Checkout!' }; } if (q < minLeft(g.o.out)) return { pts: 0, bust: true, end: true }; p.rem = q; return { pts: 0 }; },
    target(g, p) { const r = x01Path(p.rem, 3 - g.darts.length, g.o.out, 0); return { path: r.path, finish: r.finish, text: r.finish ? 'Checkout' : 'Nicht mehr möglich' }; },
    big: p => p.rem, extra: p => p.score + ' geschafft', rank: p => -p.score },
  elimination: { name: 'Elimination', sub: 'Wirf die anderen zurück', info: 'Genau auf den Zielwert hochspielen. Triffst du den Stand eines Gegners, fällt er auf 0.', min: 2,
    options: [opt('goal', 'Ziel', [[101, '101'], [201, '201'], [301, '301'], [501, '501']], 301)],
    init(p) { p.score = 0; }, startTurn(g, p) { p.back = p.score; },
    dart(g, p, d) { const q = p.score + val(d); if (q > g.o.goal) { p.score = p.back; return { pts: 0, bust: true, end: true }; } p.score = q; if (q === g.o.goal) return { pts: val(d), win: true }; const k = q > 0 && val(d) ? g.players.filter(z => z !== p && z.score === q) : []; k.forEach(z => z.score = 0); return { pts: val(d), say: k.length ? k.map(z => z.name).join(' und ') + ' zurück auf null' : undefined }; },
    target(g, p) {
      const left = g.o.goal - p.score, hits = AIMS.filter(a => val(a) === left).sort((a, b) => a.m - b.m)[0]; if (hits) return { path: [hits], finish: true, text: 'Zum Sieg' };
      const vs = g.players.filter(z => z !== p && z.score > p.score).sort((a, b) => b.score - a.score); for (const z of vs) { const a = AIMS.filter(a => val(a) === z.score - p.score).sort((a, b) => a.m - b.m)[0]; if (a) return { path: [a], text: z.name + ' zurückwerfen' }; }
      const a = AIMS.filter(a => val(a) < left).sort((a, b) => val(b) - val(a) || a.m - b.m)[0]; return { path: a ? [a] : [], text: 'Bestes Ziel' };
    }, big: p => p.score, rank: p => -p.score }
};
const avg3 = p => p.st && p.st.darts >= 9 ? p.st.pts / p.st.darts * 3 : (p.histAvg || 0);

/* ---------- Ablauf ---------- */
function create(cfg) {
  const M = MODES[cfg.mode], o = {}; (M.options || []).forEach(q => o[q.id] = cfg.options && cfg.options[q.id] !== undefined ? cfg.options[q.id] : q.def); if (cfg.options && cfg.options.start) o.start = cfg.options.start;
  let s = cfg.seed || (Date.now() & 0x7fffffff); const g = { mode: cfg.mode, o, round: 1, turn: 0, darts: [], over: false, legStart: 0, leg: 1, set: 1, events: [], rs: s, log: [] };
  Object.defineProperty(g, 'rnd', { value() { g.rs = (g.rs * 1103515245 + 12345) & 0x7fffffff; return g.rs / 0x7fffffff; }, enumerable: false });
  const pool = ORDER.slice(); g.nums = cfg.players.map(() => pool.splice(Math.floor(g.rnd() * pool.length), 1)[0]);
  g.players = cfg.players.map((p, i) => ({ name: p.name, bot: p.bot || 0, level: p.level || 'auto', phrase: p.phrase || '', histAvg: p.histAvg || 0, legs: 0, sets: 0, out: false,
    st: { darts: 0, pts: 0, t180: 0, t140: 0, t100: 0, best: 0, bestOut: 0, dbl: 0, legsWon: 0, f9d: 0, f9p: 0, legDarts: 0, bestLeg: 0 } }));
  g.players.forEach((p, i) => M.init(p, g, i)); if (M.startTurn) M.startTurn(g, g.players[0]); return g;
}
const clone = g => JSON.stringify(g);
function restore(g, s) { const q = JSON.parse(s); Object.keys(g).forEach(k => delete g[k]); Object.assign(g, q); return g; }
function hydrate(s) { const q = JSON.parse(s); Object.defineProperty(q, 'rnd', { value() { q.rs = (q.rs * 1103515245 + 12345) & 0x7fffffff; return q.rs / 0x7fffffff; }, enumerable: false }); return q; }
/* Dart eintragen. Ergebnis: {pts,bust,win,end,say,turnFull} */
function addDart(g, d) {
  if (g.over || g.wait) return null; const M = MODES[g.mode], p = g.players[g.turn], before = p.rem, r = M.dart(g, p, d);
  g.darts.push({ n: d.n, m: d.m, x: d.x, y: d.y, id: d.id, pts: r.pts }); p.st.darts++; p.st.legDarts++; p.st.pts += r.pts; if (p.st.legDarts <= 9) { p.st.f9d++; p.st.f9p += r.pts; }
  if (d.m === 2) p.st.dbl++;
  if (r.bust) { p.st.pts -= g.darts.slice(0, -1).reduce((a, q) => a + (q.pts || 0), 0); }
  g.bust = !!r.bust; g.turnPts = r.bust ? 0 : g.darts.reduce((a, q) => a + (q.pts || 0), 0);
  if (r.win) { if (g.mode === 'x01') { const co = p.back; p.st.bestOut = Math.max(p.st.bestOut, co); } winLeg(g, g.turn, r); }
  else if (r.end || g.darts.length >= 3) { g.wait = true; r.turnFull = true; }
  if (g.wait || g.over || g.legWon) scoreStats(g, p);
  return r;
}
function scoreStats(g, p) { const t = g.turnPts; if (t === 180) p.st.t180++; else if (t >= 140) p.st.t140++; else if (t >= 100) p.st.t100++; p.st.best = Math.max(p.st.best, t); }
function winLeg(g, i, r) {
  const p = g.players[i]; if (g.mode === 'x01') {
    p.legs++; p.st.legsWon++; p.st.bestLeg = p.st.bestLeg ? Math.min(p.st.bestLeg, p.st.legDarts) : p.st.legDarts;
    if (p.legs >= g.o.legs) { p.sets++; if (p.sets < g.o.sets) { g.setWon = true; } } if (p.sets < g.o.sets) { g.legWon = i; g.wait = true; g.legWon = i + 1; return; }
  }
  g.over = true; g.winner = i; g.wait = false;
}
/* Aufnahme beenden, nächster Spieler. */
function next(g) {
  if (g.over) return {}; const M = MODES[g.mode], p = g.players[g.turn]; let say;
  if (g.legWon) {
    const w = g.legWon - 1, set = g.setWon; g.legWon = 0; g.setWon = false; g.leg++; if (set) { g.set++; g.leg = 1; g.players.forEach(q => q.legs = 0); }
    g.legStart = (g.legStart + 1) % g.players.length; g.players.forEach((q, i) => { q.st.legDarts = 0; M.init(q, g, i); }); g.turn = g.legStart; g.round = 1; g.darts = []; g.wait = false; g.bust = false; g.turnPts = 0; if (M.startTurn) M.startTurn(g, g.players[g.turn]); return { newLeg: true, w };
  }
  while (g.darts.length < 3 && !g.wait) { p.st.darts++; p.st.legDarts++; g.darts.push({ n: 0, m: 0, pts: 0 }); }
  if (M.endTurn) say = M.endTurn(g, p);
  g.log.push({ p: g.turn, r: g.round, d: g.darts.map(short), t: g.turnPts || 0 }); if (g.log.length > 60) g.log.shift();
  const n = g.players.length; let i = g.turn, wrapped = false;
  if (g.players.every(q => q.out)) return finish(g, say);
  do { i++; if (i >= n) { i = 0; } if (i === g.legStart) wrapped = true; } while (g.players[i].out);
  if (wrapped) { g.round++; if (M.rounds && g.round > M.rounds(g)) { g.round--; return finish(g, say); } }
  g.turn = i; g.darts = []; g.wait = false; g.bust = false; g.turnPts = 0; if (M.startTurn) M.startTurn(g, g.players[i]); return { say };
}
function finish(g, say) { const M = MODES[g.mode]; g.over = true; g.wait = false; let b = 0; g.players.forEach((q, i) => { if (M.rank(q, g) < M.rank(g.players[b], g)) b = i; }); const same = g.players.filter(q => M.rank(q, g) === M.rank(g.players[b], g)); g.winner = b; g.draw = same.length > 1; return { say, over: true }; }
function target(g) { if (g.over || g.wait) return { path: [] }; const M = MODES[g.mode]; return M.target(g, g.players[g.turn]); }
/* Bot wirft auf das empfohlene Feld. Stufe 1..10 */
function botThrow(g, rnd) { rnd = rnd || Math.random; const p = g.players[g.turn], sg = [0, 60, 50, 42, 35, 29, 24, 19, 15, 11, 7.5][p.bot], keep = p.level; p.level = p.bot >= 9 ? 'profi' : p.bot >= 6 ? 'gut' : p.bot >= 4 ? 'hobby' : 'neu'; const t = target(g).path[0] || S(20, 3); p.level = keep; const c = center(t.n, t.m); return fromXY(c[0] + gauss(rnd) * sg, c[1] + gauss(rnd) * sg); }
function view(g) {
  const M = MODES[g.mode], t = target(g); return { mode: g.mode, name: g.mode === 'x01' ? '' + g.o.start : M.name, round: g.round, rounds: M.rounds ? M.rounds(g) : 0, leg: g.leg, set: g.set, legsTo: g.o.legs || 1, setsTo: g.o.sets || 1, out: g.o.out || '', over: g.over, winner: g.winner, draw: !!g.draw, wait: !!g.wait, bust: !!g.bust, legWon: g.legWon || 0, turn: g.turn, turnPts: g.turnPts || 0,
    darts: g.darts.map(d => ({ s: short(d), x: d.x, y: d.y, n: d.n, m: d.m })), goal: t.path.map(short), goalText: t.text || '', finish: !!t.finish,
    players: g.players.map(p => ({ name: p.name, bot: p.bot, big: String(M.big(p, g)), extra: M.extra ? M.extra(p, g) : '', legs: p.legs, sets: p.sets, out: p.out, killer: !!p.killer, num: g.mode === 'killer' ? p.num : 0, marks: p.marks || null, avg: p.st.darts ? +(p.st.pts / p.st.darts * 3).toFixed(1) : 0, f9: p.st.f9d ? +(p.st.f9p / p.st.f9d * 3).toFixed(1) : 0, darts: p.st.darts, t180: p.st.t180, t140: p.st.t140, t100: p.st.t100, best: p.st.best, bestOut: p.st.bestOut })), log: g.log.slice(-8) };
}
/* Wie spannend ist es gerade? 0 ruhig, 1 gespannt, 2 Action */
function excite(g) {
  if (g.over) return 0; const M = MODES[g.mode], p = g.players[g.turn], left = 3 - g.darts.length, many = g.players.length > 1;
  if (g.mode === 'x01') { if (g.legWon) return 0; const low = Math.min(...g.players.map(q => q.open ? q.rem : 999)); if (!g.wait && p.open && p.rem <= 100) { const c = checkout(p.rem, left, g.o.out); if (c) return c.length === 1 ? 2 : 1; } return low <= 40 ? 1 : 0; }
  if (g.mode === 'cricket') { const m = Math.min(...g.players.map(q => M.nums.reduce((a, n) => a + 3 - q.marks[n], 0))); return m <= 3 ? 2 : m <= 7 ? 1 : 0; }
  if (g.mode === 'clock') { const m = Math.min(...g.players.map(q => M.len(g) - q.pos)); return m <= 1 ? 2 : m <= 4 ? 1 : 0; }
  if (g.mode === 'killer') { const al = g.players.filter(q => !q.out), one = al.some(q => q.lives === 1); return one && al.length === 2 ? 2 : one || al.length === 2 ? 1 : 0; }
  if (g.mode === 'checkout') { const t = target(g); return t.finish ? (t.path.length === 1 ? 2 : 1) : 0; }
  if (g.mode === 'elimination') { const m = g.o.goal - Math.max(...g.players.map(q => q.score)); return m <= 60 ? 2 : m <= 120 ? 1 : 0; }
  if (g.mode === 'shanghai' && new Set(g.darts.filter(q => q.n === g.round).map(q => q.m)).size === 2 && !g.wait) return 2;
  const r = M.rounds ? M.rounds(g) - g.round : 9; return r === 0 && many ? 2 : r <= 1 ? 1 : 0;
}
const fromSpoken = t => { if (t === 'Bullseye') return { n: 25, m: 2 }; if (t === 'Single Bull') return { n: 25, m: 1 }; const q = /^(Triple |Doppel )?(\d+)$/.exec(t); return q ? { n: +q[2], m: q[1] === 'Triple ' ? 3 : q[1] ? 2 : 1 } : { n: 0, m: 0 }; };
root.Dart = { excite, fromSpoken, ORDER, R, MODES, AIMS, val, fromXY, center, short, spoken, parse, checkout, x01Path, values, sigmaFor, create, addDart, next, target, view, botThrow, clone, hydrate, avg3 };
})(typeof window !== 'undefined' ? window : module.exports);
