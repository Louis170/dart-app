package de.louis.bullseye

import kotlin.math.*

class Seen(val x: Float, val y: Float, val tailX: Float, val tailY: Float, val conf: Float, val sure: Boolean)

/** The permanent scan: keeps the grid on the board and checks all the time whether something new is sticking in it. */
class Eye(private val finder: BoardFinder, private val net: DartNet, private val emit: Listener, private val later: (() -> Unit) -> Unit = { it() }) {
    interface Listener { fun state(s: String); fun dart(h: Hit, before: Flat, after: Flat); fun takeout(seen: Boolean); fun board(empty: Boolean) {}; fun rings(r: FloatArray) {}; fun grid(h: DoubleArray, w: Int, hh: Int, score: Double) }
    val tr = Tracker(); @Volatile var h: DoubleArray? = null; var expect = true; var count = 0; var scan = true; var lost = 0; val darts = ArrayList<Seen>(); var maybe: Seen? = null; var change = 0.0; var noise = 0f; var trace: ((String) -> Unit)? = null; init { net.trace = { s -> trace?.invoke(s) } }
    private val buf = ArrayList<Flat>(); private val sh = ArrayList<Float>(); private var ref: Flat? = null; private var refD: Flat? = null; private val clean = ArrayList<Flat>(); private var on = 0; private val inBoard = ArrayList<Seen>(); private var body = 0L; private var bodyLen = 0L; private var stillAt = 0L; private var healAt = 0L; private var told: Boolean? = null; private var hitD: Flat? = null; private var st = ""; private var lastScan = 0L; private var lastWarp = 0L; private val hits = ArrayList<Pair<Long, Hit>>(); private var odd = 0L; private var free = 0L; private var pulling = false; private var searching = false; private var found: Triple<Img, DoubleArray, Double>? = null; private var tryAt = 0L; private var dim = 0; private var settle = 0; private var gone = 0L; private var w = 0; private var hh = 0; private var noHit = 0
    val boardEmpty get() = on == 0
    private fun set(s: String) { if (s != st) { st = s; emit.state(s) } }
    fun forget() { buf.clear(); ref = null; refD = null; clean.clear(); on = 0; hits.clear(); darts.clear(); inBoard.clear(); body = 0; bodyLen = 0; stillAt = 0; healAt = 0; told = null; maybe = null; pulling = false; st = ""; odd = 0; free = 0; settle = 0 }
    /** picture after a manual entry is the new starting point */
    /** a new round starts: what is still sticking in the board belongs to the old one */
    fun turn(n: Int) { if (n < count || n == 0) { while (darts.size > n) darts.removeAt(darts.size - 1); hits.clear(); weak.clear(); maybe = null }; count = n }
    /** tells the game whether the board is free, so it can go on by itself */
    private fun tell(e: Boolean) { if (e && refD != null && sized < 6) { val r = Rings.measure(refD!!); if (r != null) { sizes += r; sized++; emit.rings(FloatArray(6) { i -> sizes.map { it[i] }.sorted()[sizes.size / 2] }) } }; if (told != e) { told = e; emit.board(e) } }
    private val sizes = ArrayList<FloatArray>(); private var sized = 0
    fun rearm() { ref = null; refD = null; hits.clear(); maybe = null; odd = 0; settle = 0 }
    fun place(im: Img, H: DoubleArray, score: Double) { tr.bind(Lum(im), H); h = H; lost = 0; gone = 0; emit.grid(H, im.w, im.h, score) }
    /** the user turned the grid (in steps of two fields, so that the colours still match) */
    var twist = 0
    private fun turnBy(H: DoubleArray, k: Int): DoubleArray { val a = k * Math.PI / 5; val c = cos(a); val s = sin(a); return DoubleArray(9) { i -> val r = i / 3 * 3; when (i % 3) { 0 -> H[r] * c - H[r + 1] * s; 1 -> H[r] * s + H[r + 1] * c; else -> H[i] } } }
    fun spin(k: Int) { val o = h ?: return; val n = turnBy(o, k); tr.h = n; h = n; tr.rebind = true; forget() }
    fun search() { sizes.clear(); sized = 0; h = null; tr.h = null; lost = 99; tryAt = 0; searching = false; found = null; forget() }

    fun frame(im: Img, t: Long) { if (im.w != dim) { dim = im.w; if (h != null) { h = null; tr.h = null; forget() } }; w = im.w; hh = im.h; val l = Lum(im)
        val f = found; if (f != null) { found = null; searching = false; val s = im.w.toDouble() / f.first.w; val small = Lum(f.first); val keep = tr.h; tr.bind(small, f.second); val hs = DoubleArray(9) { if (it < 6) f.second[it] * s else f.second[it] }; tr.h = hs
            if (tr.follow(l, true)) { val r = finder.polish(im, tr.h!!, false); if (r.score > f.third - .12) tr.h = r.h; val old = h; tr.bind(l, tr.h!!); h = tr.h; lost = 0; if (gone > 0 && t - gone > 700 || old == null || turned(old, h!!) > .12) back(); emit.grid(h!!, im.w, im.h, r.score) } else { tr.h = keep; tryAt = t + 150 } }
        if (tr.rebind && tr.h != null) { tr.rebind = false; tr.bind(l, tr.h!!) }
        if (tr.h != null && lost < 90) { if (tr.follow(l, lost > 0)) { h = tr.h; if (lost > 0) { hits.clear(); buf.clear() }; lost = 0; gone = 0 } else { lost++; if (gone == 0L) gone = t } }
        if (h == null || lost > 0) { maybe = null; if (lost > 6 || h == null) set("lost"); if ((h == null || lost > 4) && !searching && t >= tryAt) { searching = true; val c = copy(im); val H0 = h; val s = c.w.toDouble() / im.w; later { var r: BoardFinder.Result? = null; if (H0 != null) { val p = finder.polish(c, DoubleArray(9) { if (it < 6) H0[it] * s else H0[it] }); if (p.score > .72) r = p }; if (r == null) r = finder.find(c)?.let { if (twist == 0) it else BoardFinder.Result(turnBy(it.h, twist), it.score) }; if (r != null && r.score > .6) found = Triple(c, r.h, r.score) else { searching = false; tryAt = t + 400 } } }; return }
        if (!scan) return
        if (t - lastWarp < 45) return; lastWarp = t; look(im, h!!, t) }
    /** view changed a lot (cut in a video, phone moved): compare only with what is visible from now on */
    private fun back() { buf.clear(); hits.clear(); maybe = null; ref = null; refD = null; settle = 0; stillAt = 0; if (on == 0) clean.clear() }
    private var less = false; private var calm = 0; private var lastOdd = 0L
    private fun turned(a: DoubleArray, b: DoubleArray): Double { fun q(h: DoubleArray): DoubleArray { val c = Geo.map(h, 0.0, 0.0); val x = Geo.map(h, 100.0, 0.0); val y = Geo.map(h, 0.0, 100.0); val l = hypot(y[0] - c[0], y[1] - c[1]); return doubleArrayOf((x[0] - c[0]) / l, (x[1] - c[1]) / l) }; val u = q(a); val v = q(b); return hypot(u[0] - v[0], u[1] - v[1]) }
    private fun copy(im: Img): Img { val s = max(1.0, max(im.w, im.h) / 1100.0); val nw = (im.w / s).toInt(); val nh = (im.h / s).toInt(); val b = ByteArray(nw * nh * 3); val o = FloatArray(3); for (y in 0 until nh) for (x in 0 until nw) { im.bil(((x + .5) * s - .5).toFloat(), ((y + .5) * s - .5).toFloat(), o, 0); for (c in 0..2) b[3 * (y * nw + x) + c] = o[c].toInt().toByte() }; return Img.of(b, nw, nh, 3, nw * 3, 0) }

    private fun mean(n: Int): Flat { val l = buf.takeLast(n + 1); val m = if (l.size <= 2) l else { val q = sh.takeLast(l.size); l.indices.sortedByDescending { q[it] }.take(l.size - 1 - (if (l.size > 4) 1 else 0)).map { l[it] } }; val a = m[0]; if (m.size == 1) return a; val o = ByteArray(a.rgb.size); for (i in o.indices) { var s = 0; for (f in m) s += f.rgb[i].toInt() and 255; o[i] = (s / m.size).toByte() }; val v = BooleanArray(a.n * a.n) { i -> m.all { it.ok == null || it.ok[i] } }; return Flat(a.n, a.mm, o, v) }
    /** where one of the two pictures shows nothing, both get the same content */
    private fun fill(r: Flat, c: Flat): Flat { val o = c.rgb.copyOf(); for (i in 0 until c.n * c.n) if ((c.ok != null && !c.ok[i]) || (r.ok != null && !r.ok[i])) for (q in 0..2) o[3 * i + q] = r.rgb[3 * i + q]; return Flat(c.n, c.mm, o, c.ok) }
    /** b with the local brightness of a, so flicker and shadows do not count as change */
    private fun level(a: Flat, b: Flat): Flat { val g = 8; val n = a.n; val c = n / g; val k = Array(3) { FloatArray(g * g) }; val v = FloatArray(c * c / 4)
        for (q in 0..2) for (j in 0 until g) for (i in 0 until g) { var m = 0; for (y in 0 until c step 2) for (x in 0 until c step 2) { val p = 3 * ((j * c + y) * n + i * c + x) + q; val u = a.rgb[p].toInt() and 255; val w = b.rgb[p].toInt() and 255; if (u > 12 && w > 12) v[m++] = u.toFloat() / w }; k[q][j * g + i] = if (m < 20) 1f else { v.sort(0, m); v[m / 2].coerceIn(.55f, 1.8f) } }
        val o = ByteArray(b.rgb.size); for (y in 0 until n) { val gy = ((y + .5f) / c - .5f).coerceIn(0f, g - 1.001f); val y0 = gy.toInt(); val fy = gy - y0; for (x in 0 until n) { val gx = ((x + .5f) / c - .5f).coerceIn(0f, g - 1.001f); val x0 = gx.toInt(); val fx = gx - x0; for (q in 0..2) { val z = k[q]; val i = y0 * g + x0; val m = (z[i] * (1 - fx) + z[i + 1] * fx) * (1 - fy) + (z[i + g] * (1 - fx) + z[i + g + 1] * fx) * fy; val p = 3 * (y * n + x) + q; o[p] = min(255f, (b.rgb[p].toInt() and 255) * m).toInt().toByte() } } }; return Flat(n, a.mm, o) }
    /** share of clearly different board pixels; small shifts are tolerated */
    fun diff(a: Flat, b0: Flat, lim: Float, map: ArrayList<FloatArray>? = null): Double { val b = level(a, b0); var k = 0; var n = 0; val c = a.n / 2f; val N = a.n
        for (y in 2 until N - 2 step 2) for (x in 2 until N - 2 step 2) { val dx = x - c; val dy = y - c; val rr = (dx * dx + dy * dy) * a.mm * a.mm; if (rr > 225f * 225f) continue; if (rr < 210f * 210f) n++; val i = y * N + x; if ((a.ok != null && !a.ok[i]) || (b0.ok != null && !b0.ok[i])) continue; var d = 0
            for (q in 0..2) { val v = b.rgb[3 * i + q].toInt() and 255; var lo = 255; var hi = 0; for (o in intArrayOf(0, 1, -1, N, -N)) { val u = a.rgb[3 * (i + o) + q].toInt() and 255; if (u < lo) lo = u; if (u > hi) hi = u }; val e = if (v < lo) lo - v else if (v > hi) v - hi else 0; if (e > d) d = e }
            val lum = a.rgb[3 * i + 1].toInt() and 255; if (d > lim * (.5f + .5f * min(1f, lum / 110f))) { k++; map?.add(floatArrayOf((x + .5f - c) * a.mm, -(y + .5f - c) * a.mm)) } }
        return k.toDouble() / n }
    /** is there clearly more change along the line that was found than anywhere else? */
    private fun backed(m: List<FloatArray>, h: Hit): Float { val k = near(m, h); val few = if (h.conf >= .48f) 1 else if (h.conf >= .4f) 4 else 6; if (k < few) return 0f; val l = min(hypot(h.tailX - h.x, h.tailY - h.y), 150f) + 9; val zone = l * 34 + 250; val all = 166000f; return (k / zone) / ((m.size - k) / (all - zone) + 1.2e-4f) }
    private fun near(m: List<FloatArray>, h: Hit): Int { val dx = h.tailX - h.x; val dy = h.tailY - h.y; val l = dx * dx + dy * dy; var k = 0; for (p in m) { val u = if (l < 1) 0f else (((p[0] - h.x) * dx + (p[1] - h.y) * dy) / l).coerceIn(0f, 1.25f); if (hypot(p[0] - h.x - u * dx, p[1] - h.y - u * dy) < 9 + 20 * u) k++ }; return k }
    private fun sharp(f: Flat): Float { var s = 0L; val n = f.n; for (y in 48 until n - 48 step 3) for (x in 48 until n - 48 step 3) { val i = 3 * (y * n + x) + 1; val a = f.rgb[i].toInt() and 255; s += abs(a - (f.rgb[i + 3].toInt() and 255)) + abs(a - (f.rgb[i + 3 * n].toInt() and 255)) }; return s.toFloat() }
    private fun spread(a: Flat, b: Flat): Float { val s = IntArray(256); var n = 0; val g = DartNet.gain(a, b); for (i in 0 until a.n * a.n step 7) { s[min(255, abs((a.rgb[3 * i + 1].toInt() and 255) - ((b.rgb[3 * i + 1].toInt() and 255) * g[1]).toInt()))]++; n++ }; var k = 0; for (i in 0..255) { k += s[i]; if (k > n * .7) return i.toFloat() }; return 255f }

    private fun gap(cur: Flat, lim: Float): Double { var b = 1.0; var bi = -1; for (i in clean.indices) { val d = diff(clean[i], cur, lim); if (d < b) { b = d; bi = i } }; if (bi > 0) clean.add(0, clean.removeAt(bi)); return b }
    private fun pure(f: Flat) { if (clean.isEmpty()) clean += f else clean.add(0, f); while (clean.size > 4) clean.removeAt(clean.size - 1) }
    /** the board is free again */
    private fun freed(im: Img, H: DoubleArray, t: Long) { val had = on > 0; val seen = bodyLen > 250; on = 0; pulling = false; free = 0; ref = mean(6); refD = detail(im, H); clean[0] = ref!!; inBoard.clear(); darts.clear(); hits.clear(); weak.clear(); maybe = null; odd = 0; noHit = 0; body = 0; bodyLen = 0; healAt = 0; if (had) emit.takeout(seen); tell(true); set("ready") }

    private fun look(im: Img, H: DoubleArray, t: Long) { val f = Flat.warp(im, H, 320, 1.6f); buf += f; sh += sharp(f); while (buf.size > 7) buf.removeAt(0); while (sh.size > buf.size) sh.removeAt(0); if (buf.size < 4) { if (st == "lost" || st == "") set("busy"); return }
        val cur = mean(4); noise = noise * .9f + .1f * spread(buf[buf.size - 1], buf[buf.size - 2]); val lim = (12 + 1.8f * noise).coerceIn(16f, 48f)
        // is anything moving? Only a quiet picture may become the new reference or free the board
        val mv = diff(buf[0], buf[buf.size - 1], lim * 1.15f); if (mv > .004) stillAt = 0 else if (stillAt == 0L) stillAt = t; val quiet = if (stillAt == 0L) 0L else t - stillAt
        val r = ref; if (r == null) { settle++; if (settle < 6 || quiet < 250) { if (settle > 8) set("busy"); return }
            if (clean.isEmpty()) { ref = mean(6); refD = detail(im, H); clean += ref!!; on = 0; inBoard.clear(); tell(on == 0); set("ready"); return }
            val dn = gap(cur, lim); if (dn < .0012) { freed(im, H, t); return }
            // somebody is standing in front of the board: wait until it can be seen again
            if (dn > BODY + .035 * max(on, inBoard.size) && quiet < 6000) { bump(t); set("busy"); return }
            ref = mean(6); refD = detail(im, H); on = max(on, 1); tell(false); set("ready"); return }
        val map = ArrayList<FloatArray>(); val d = diff(r, cur, lim, map); change = d; trace?.invoke("d=%.4f mv=%.4f noise=%.1f on=%d body=%d".format(d, mv, noise, on, bodyLen))
        if (d < .0006) { // nothing new
            weak.clear(); calm++; if (calm < 4) return; maybe = null; hits.clear(); odd = 0; noHit = 0; body = 0; if (on > 0 && t - lastOdd > 1500) bodyLen = 0; if (t - lastOdd > 2500) { lastOdd = t - 1300; ref = mean(6); refD = detail(im, H); if (on == 0) clean[0] = ref!! }; if (on == 0) tell(true); set("ready"); return }
        calm = 0; lastOdd = t; if (odd == 0L) odd = t; if (on == 0 && d > .004) tell(false)
        // hand or person in front. A dart that was just being confirmed still counts
        if (d > BODY) { bump(t); val q = hits.lastOrNull(); if (q != null && q.second.conf >= .42f && t - q.first < 900 && hitD != null && expect && count < 3 && hits.count { hypot(it.second.x - q.second.x, it.second.y - q.second.y) < 6f } >= 2) { val a = hitD!!; val b = refD!!; note(q.second); emit.dart(q.second, b, a); ref = null; refD = null; settle = 0; tell(false) }
            weak.clear(); maybe = null; hits.clear(); hitD = null
            // something big stays there (lamp, chair, camera moved): start again from this picture
            if (quiet > 6000) { ref = mean(6); refD = detail(im, H); on = max(on, 1); odd = 0 }; set("busy"); return }
        if (d > .025 && mv > .006) bump(t)
        // darts pulled out?
        if (on > 0) { val e = clean[0]; val ma = ArrayList<FloatArray>(); val mb = ArrayList<FloatArray>(); val dn = diff(e, cur, lim, ma); val dr = diff(e, r, lim, mb); val known = inBoard.map { Hit(it.x, it.y, 1f, it.tailX, it.tailY) }.filter { near(mb, it) >= 5 }; val away = known.isNotEmpty() && known.all { near(ma, it) < near(mb, it) * .35f }
            val fr = if (known.isEmpty()) dn < max(.0006, min(.006, dr * .28)) else dn < max(.0008, min(.012, dr * .55)) && away
            if (fr || (dn > .02 && gap(cur, lim) < .0008)) { if (free == 0L) free = t; if (t - free > 260 && quiet > 150) freed(im, H, t); return } else free = 0
            // the darts are gone, but light or board changed a little: look once with the net whether something is still sticking there
            if (quiet > 700 && dn < BODY && (away || (bodyLen > 250 && known.isEmpty())) && t - healAt > 900) { healAt = t; val rest = ArrayList<FloatArray>(); diff(clean[0], cur, lim, rest); val q = net.find(clean[0], fill(clean[0], cur), { x, y -> small(clean[0], x, y, 96, .5f) }, { x, y -> patch(im, H, x, y) }, { x, y -> small(clean[0], x, y, 128, 1.25f) }, { x, y -> Flat.warp(im, H, 128, 1.25f, x, y, 2) }, rest); trace?.invoke("  heal dn=%.4f %s".format(dn, q?.let { "%.0f %.0f %.2f".format(it.x, it.y, it.conf) } ?: "-")); if (q == null || q.conf < .3f || q.cover < .3f) { pure(mean(6)); freed(im, H, t); return } }
            if (pulling) { if (dn > dr * .9) pulling = false; set("busy"); return }; less = dn < dr * .72 && dr > .004 } else less = false
        if (!expect || count >= 3) { if (less && t - odd > 350) pulling = true; set("ready"); return }
        if (mv > .02) { set("busy"); return }
        if (t - lastScan < 110) return; lastScan = t; set("scan")
        val hit = net.find(r, fill(r, cur), { x, y -> net.crop(refD!!, x, y) }, { x, y -> patch(im, H, x, y) }, { x, y -> net.half(refD!!, x, y) }, { x, y -> Flat.warp(im, H, 128, 1.25f, x, y, 2) }, map); trace?.invoke("  scan " + (hit?.let { "%.0f %.0f %.2f b%.2f".format(it.x, it.y, it.conf, backed(map, it)) } ?: "-"))
        val proof = if (hit == null) 0f else backed(map, hit); val want = if (hit != null && hit.conf >= .5f) 2f else 4f
        if (hit == null || proof <= want || hit.conf <= (if (proof >= 30f) .2f else .26f) || (hit.cover < .3f && hit.conf < .52f)) { noHit++; if (less && t - odd > 500) { pulling = true; weak.clear(); set("busy"); return }
            // a dart is clearly there but its point is hidden (tight group): better an uncertain call than none
            if (hit != null && proof >= 40f && hit.cover >= .4f && near(map, hit) >= 8 && hit.conf >= .08f) { if (weak.isNotEmpty() && t - weak.last().first > 700) weak.clear(); weak += Pair(t, hit); if (weak.size >= 7 && t - weak[0].first > 1000 && !less) { val b = weak.maxByOrNull { w -> w.second.conf + .06f * weak.count { hypot(it.second.x - w.second.x, it.second.y - w.second.y) < 7f } }!!.second; take(im, H, Hit(b.x, b.y, min(b.conf, .3f), b.tailX, b.tailY)); return } }
            if (noHit > 3) { hits.clear(); maybe = null }; if (t - odd > 3200 && noHit > 8) { ref = mean(6); refD = detail(im, H); if (on == 0) { pure(ref!!) }; odd = 0; noHit = 0 }; return }
        if (on > 0) { val a = ArrayList<FloatArray>(); val b = ArrayList<FloatArray>(); diff(clean[0], cur, lim, a); diff(clean[0], r, lim, b); if (near(a, hit) < near(b, hit) * .6f) { hits.clear(); maybe = null; if (less && t - odd > 250) { pulling = true; set("busy") }; return } } // a dart left, none came
        noHit = 0; maybe = Seen(hit.x, hit.y, hit.tailX, hit.tailY, hit.conf, false); hits += Pair(t, hit); if (hits.size >= 2 && hitD == null) hitD = detail(im, H); while (hits.isNotEmpty() && t - hits[0].first > 1500) hits.removeAt(0)
        val same = hits.filter { hypot(it.second.x - hit.x, it.second.y - hit.y) < 6f }; val need = if (near(map, hit) < 6) 5 else if (hit.conf > .5f) 3 else if (hit.conf > .25f) 4 else 5
        val wait = if (hit.conf > .5f) 240L else 700L; if (same.size < need || t - same[0].first < wait || same.size * 2 < hits.size) return
        // several looks at the same dart: middle value is steadier than a single one
        val late = same.takeLast(5); val xs = late.map { it.second.x }.sorted(); val ys = late.map { it.second.y }.sorted(); val b = same.maxByOrNull { it.second.conf }!!.second; val fin = Hit(xs[xs.size / 2], ys[ys.size / 2], b.conf, b.tailX, b.tailY)
        if (darts.any { hypot(it.x - fin.x, it.y - fin.y) < 1.2f && d < .004 }) { hits.clear(); return }
        take(im, H, fin) }
    private val weak = ArrayList<Pair<Long, Hit>>()
    private fun take(im: Img, H: DoubleArray, fin: Hit) { val now = detail(im, H); val was = refD!!; ref = mean(4); refD = now; note(fin); tell(false); emit.dart(fin, was, now); set("ready") }
    private fun note(fin: Hit) { on++; count++; hits.clear(); weak.clear(); hitD = null; maybe = null; odd = 0; noHit = 0; bodyLen = 0; body = 0; val q = Seen(fin.x, fin.y, fin.tailX, fin.tailY, fin.conf, true); darts += q; inBoard += q }
    private fun bump(t: Long) { if (body > 0 && t - body < 500) bodyLen += t - body; body = t }
    /** window from the coarse overview picture, good enough to ask whether there is a dart at all */
    private fun small(f: Flat, x: Float, y: Float, n: Int, mm: Float): Flat { val c = f.n / 2.0; val h = doubleArrayOf(1 / f.mm.toDouble(), 0.0, c, 0.0, -1 / f.mm.toDouble(), c, 0.0, 0.0, 1.0); return Flat.warp(Img.of(f.rgb, f.n, f.n, 3, 3 * f.n, 0), h, n, mm, x, y) }
    private val BODY = .06
    private fun detail(im: Img, H: DoubleArray) = Flat.warp(im, H, 960, .5f)
    private fun patch(im: Img, H: DoubleArray, x: Float, y: Float) = Flat.warp(im, H, 96, .5f, round(x / .5f) * .5f, round(y / .5f) * .5f)
}
