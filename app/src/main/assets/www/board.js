(function (root) { const D = root.Dart, P = (r, a) => { const t = a * Math.PI / 180; return (r * Math.sin(t)).toFixed(2) + ' ' + (-r * Math.cos(t)).toFixed(2); };
const seg = (r0, r1, a0, a1) => `M${P(r0, a0)}L${P(r1, a0)}A${r1} ${r1} 0 0 1 ${P(r1, a1)}L${P(r0, a1)}A${r0} ${r0} 0 0 0 ${P(r0, a0)}Z`;
root.boardSVG = function (o) { o = o || {}; const goal = o.goal || null, darts = o.darts || []; let s = '<svg class="board" viewBox="-226 -226 452 452" xmlns="http://www.w3.org/2000/svg"><circle r="224" class="bd-rim"/>';
  D.ORDER.forEach((n, i) => { const a = i * 18 - 9, b = a + 18, e = i % 2 ? 'o' : 'e'; [[15.9, 99, 1, 's'], [107, 162, 1, 's'], [99, 107, 3, 'r'], [162, 170, 2, 'r']].forEach(q => { const on = goal && goal.n === n && goal.m === q[2]; s += `<path d="${seg(q[0], q[1], a, b)}" class="bd-${q[3]}${e}${on ? ' bd-goal' : ''}" data-n="${n}" data-m="${q[2]}"/>`; }); const c = P(197, i * 18).split(' '); s += `<text x="${c[0]}" y="${c[1]}" class="bd-num${goal && goal.n === n ? ' on' : ''}">${n}</text>`; });
  s += `<circle r="15.9" class="bd-ro${goal && goal.n === 25 && goal.m === 1 ? ' bd-goal' : ''}" data-n="25" data-m="1"/><circle r="6.35" class="bd-re${goal && goal.n === 25 && goal.m === 2 ? ' bd-goal' : ''}" data-n="25" data-m="2"/>`;
  darts.forEach(d => { if (d.x === undefined || d.x === null) return; s += `<circle cx="${d.x}" cy="${-d.y}" r="${o.dot || 8}" class="bd-dart"/>`; }); return s + '</svg>'; };
root.goalOf = s => { if (!s) return null; const d = D.parse(s); return d.m ? d : null; };
})(window);
