package de.louis.bullseye

import kotlin.math.*

/** Brightness pyramid of one camera picture, each step half the size. */
class Lum(im: Img) {
    val lv = ArrayList<FloatArray>(); val ws = IntArray(5); val hs = IntArray(5)
    init { var w = im.w; var h = im.h; var a = FloatArray(w * h); for (y in 0 until h) for (x in 0 until w) a[y * w + x] = im.ch(x, y, 0) * .3f + im.ch(x, y, 1) * .59f + im.ch(x, y, 2) * .11f
        lv += a; ws[0] = w; hs[0] = h
        for (k in 1..4) { val nw = w / 2; val nh = h / 2; val b = FloatArray(nw * nh); for (y in 0 until nh) for (x in 0 until nw) { val i = 2 * y * w + 2 * x; b[y * nw + x] = (a[i] + a[i + 1] + a[i + w] + a[i + w + 1]) * .25f }; lv += b; ws[k] = nw; hs[k] = nh; a = b; w = nw; h = nh } }
    /** x, y in full picture pixels (pixel edges) */
    fun at(k: Int, x: Double, y: Double): Float { val s = 1.0 / (1 shl k); val u = x * s - .5; val v = y * s - .5; val w = ws[k]; val h = hs[k]; if (u < 0 || v < 0 || u >= w - 1 || v >= h - 1) return -1f
        val i = u.toInt(); val j = v.toInt(); val fx = (u - i).toFloat(); val fy = (v - j).toFloat(); val a = lv[k]; val q = j * w + i; return (a[q] * (1 - fx) + a[q + 1] * fx) * (1 - fy) + (a[q + w] * (1 - fx) + a[q + w + 1] * fx) * fy }
}

/** One knot: a wire crossing (or number) that ties the grid to the board. */
class Knot(val x: Double, val y: Double, val weight: Double) { var ok = false; var score = 0.0 }

/** Keeps the grid glued to the board: every knot is searched again in every picture, then the grid is fitted through all of them. */
class Tracker {
    val knots = ArrayList<Knot>(); private class Lvl(val mm: Double, val half: Int, val r: Int) { lateinit var t: Array<FloatArray>; lateinit var v: BooleanArray }
    private val lv = listOf(Lvl(5.0, 4, 6), Lvl(2.4, 5, 4), Lvl(1.2, 6, 3)); var h: DoubleArray? = null; var quality = 0.0; var rebind = false
    init { for (i in 0 until 20) { val a = Math.toRadians(i * 18 + 9.0); knots += Knot(166 * sin(a), 166 * cos(a), 1.0); knots += Knot(103 * sin(a), 103 * cos(a), 1.0) }; knots += Knot(0.0, 0.0, 1.0)
        for (i in 0 until 20) { val a = Math.toRadians(i * 18.0); knots += Knot(166 * sin(a), 166 * cos(a), .5); knots += Knot(197 * sin(a), 197 * cos(a), .6) } }
    private fun pick(l: Lum, H: DoubleArray, mm: Double): Int { val p = Geo.map(H, 0.0, 0.0); val q = Geo.map(H, 0.0, 40.0); val r = Geo.map(H, 40.0, 0.0); val s = min(hypot(q[0] - p[0], q[1] - p[1]), hypot(r[0] - p[0], r[1] - p[1])) / 40 * mm; return max(0, min(4, floor(ln(max(1.0, s)) / ln(2.0) + .2).toInt())) }
    private fun norm(a: FloatArray): Boolean { var m = 0f; for (v in a) { if (v < 0) return false; m += v }; m /= a.size; var s = 0f; for (i in a.indices) { a[i] -= m; s += a[i] * a[i] }; s = sqrt(s); if (s < 2.5f * sqrt(a.size.toFloat())) return false; for (i in a.indices) a[i] /= s; return true }
    /** remember how every knot looks right now */
    fun bind(l: Lum, H: DoubleArray) { h = H; quality = 1.0
        for (g in lv) { val k = pick(l, H, g.mm); val n = 2 * g.half + 1; g.v = BooleanArray(knots.size); g.t = Array(knots.size) { i -> val a = FloatArray(n * n); for (y in 0 until n) for (x in 0 until n) { val p = Geo.map(H, knots[i].x + (x - g.half) * g.mm, knots[i].y - (y - g.half) * g.mm); a[y * n + x] = l.at(k, p[0], p[1]) }; g.v[i] = norm(a); a } } }
    /** follow the board into the next picture. false = lost */
    fun follow(l: Lum, wide: Boolean = false): Boolean { var H = h ?: return false
        for ((li, g) in lv.withIndex()) for (rep in 0 until (if (li == 0) (if (wide) 4 else 2) else if (li == 1) 2 else 2)) {
            val k = pick(l, H, g.mm); val n = 2 * g.half + 1; val R = g.r; val w = n + 2 * R; val a = FloatArray(w * w); val c = FloatArray(n * n); val sc = FloatArray((2 * R + 1) * (2 * R + 1)); val m = 2 * R + 1; val ps = ArrayList<DoubleArray>(); val vote = DoubleArray(m * m)
            for ((i, kn) in knots.withIndex()) { kn.ok = false; kn.score = 0.0; if (!g.v[i]) continue; var bad = false
                for (y in 0 until w) for (x in 0 until w) { val px = kn.x + (x - g.half - R) * g.mm; val py = kn.y - (y - g.half - R) * g.mm; val q = H[6] * px + H[7] * py + H[8]; val v = l.at(k, (H[0] * px + H[1] * py + H[2]) / q, (H[3] * px + H[4] * py + H[5]) / q); if (v < 0) bad = true; a[y * w + x] = v }
                if (bad && li > 0) continue; val t = g.t[i]; var bi = -1; var bs = -2f
                for (dy in 0 until m) for (dx in 0 until m) { for (y in 0 until n) System.arraycopy(a, (y + dy) * w + dx, c, y * n, n); var s = -1f; if (norm(c)) { s = 0f; for (j in c.indices) s += c[j] * t[j] }; sc[dy * m + dx] = s; if (li == 0) vote[dy * m + dx] += max(0f, s).toDouble() * kn.weight; if (s > bs) { bs = s; bi = dy * m + dx } }
                if (li == 0 && rep < (if (wide) 3 else 1)) continue
                if (bs < .5f) continue; val bx = bi % m; val by = bi / m; if (bx == 0 || by == 0 || bx == m - 1 || by == m - 1) continue
                fun par(p: Float, q: Float, r: Float): Float { val d = p - 2 * q + r; return if (abs(d) < 1e-6f) 0f else (.5f * (p - r) / d).coerceIn(-.5f, .5f) }
                val ox = par(sc[bi - 1], bs, sc[bi + 1]); val oy = par(sc[bi - m], bs, sc[bi + m]); val p = Geo.map(H, kn.x + (bx + ox - R) * g.mm, kn.y - (by + oy - R) * g.mm); ps += doubleArrayOf(kn.x, kn.y, p[0], p[1], kn.weight * (bs - .4), i.toDouble(), bs.toDouble()) }
            if (li == 0 && rep < (if (wide) 3 else 1)) { // everything together moves: common shift first
                var b = 0; for (j in vote.indices) if (vote[j] > vote[b]) b = j; val sx = (b % m - R) * g.mm; val sy = -(b / m - R) * g.mm; H = shift(H, sx, sy); continue }
            val f = fit(ps, H, li == 0) ?: return fail(); H = f
            if (li == 2) { var o = 0; for (p in ps) { val q = Geo.map(H, p[0], p[1]); val e = hypot(q[0] - p[2], q[1] - p[3]) / px(H); if (e < 1.8) { o++; knots[p[5].toInt()].ok = true; knots[p[5].toInt()].score = p[6] } }; quality = o.toDouble() / g.v.count { it }; if (o < 14 || quality < .3) return fail() } }
        if (!sane(H)) return fail(); h = H; return true }
    private fun fail(): Boolean { quality = 0.0; return false }
    private fun px(H: DoubleArray): Double { val a = Geo.map(H, -60.0, 0.0); val b = Geo.map(H, 60.0, 0.0); val c = Geo.map(H, 0.0, -60.0); val d = Geo.map(H, 0.0, 60.0); return max(.05, max(hypot(a[0] - b[0], a[1] - b[1]), hypot(c[0] - d[0], c[1] - d[1])) / 120) }
    private fun sane(H: DoubleArray): Boolean { val q = Geo.CAL.map { Geo.map(H, it[0], it[1]) }; var a = 0.0; for (i in 0..3) { val p = q[i]; val r = q[(i + 1) % 4]; a += p[0] * r[1] - p[1] * r[0] }; return a > 0 && a.isFinite() && sqrt(a / 2) > 40 }
    private fun shift(H: DoubleArray, x: Double, y: Double): DoubleArray { val r = doubleArrayOf(H[0], H[1], H[0] * x + H[1] * y + H[2], H[3], H[4], H[3] * x + H[4] * y + H[5], H[6], H[7], H[6] * x + H[7] * y + H[8]); return DoubleArray(9) { r[it] / r[8] } }
    /** weighted grid fit, wrong knots (covered by darts or hands) lose their influence */
    private fun fit(ps: List<DoubleArray>, H0: DoubleArray, affine: Boolean): DoubleArray? { if (ps.size < (if (affine) 6 else 10)) return null; var H = H0; val w = DoubleArray(ps.size) { ps[it][4] }; val c = Geo.map(H0, 0.0, 0.0); val s = px(H0) * 170
        for (it in 0 until 7) { val n = 8; val A = Array(n) { DoubleArray(n + 1) }
            for ((i, p) in ps.withIndex()) { if (w[i] <= 0) continue; val x = p[0] / 170; val y = p[1] / 170; val u = (p[2] - c[0]) / s; val v = (p[3] - c[1]) / s; val r1 = doubleArrayOf(x, y, 1.0, 0.0, 0.0, 0.0, -u * x, -u * y, u); val r2 = doubleArrayOf(0.0, 0.0, 0.0, x, y, 1.0, -v * x, -v * y, v); for (r in arrayOf(r1, r2)) for (a in 0 until n) for (b in 0..n) A[a][b] += w[i] * r[a] * r[b] }
            // stay close to the last perspective when little is visible
            val hn = doubleArrayOf(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, H0[6] * 170, H0[7] * 170); val lam = if (affine) 1e4 else .02; for (a in 6..7) { A[a][a] += lam; A[a][8] += lam * hn[a] }
            for (i in 0 until n) { var k = i; for (j in i until n) if (abs(A[j][i]) > abs(A[k][i])) k = j; val t = A[i]; A[i] = A[k]; A[k] = t; if (abs(A[i][i]) < 1e-9) return null; for (j in 0 until n) if (j != i) { val f = A[j][i] / A[i][i]; if (f != 0.0) for (q in i..n) A[j][q] -= f * A[i][q] } }
            val z = DoubleArray(8) { A[it][8] / A[it][it] }; val a = z[6] / 170; val b = z[7] / 170; H = doubleArrayOf(z[0] * s / 170 + c[0] * a, z[1] * s / 170 + c[0] * b, z[2] * s + c[0], z[3] * s / 170 + c[1] * a, z[4] * s / 170 + c[1] * b, z[5] * s + c[1], a, b, 1.0)
            val e = DoubleArray(ps.size) { i -> val q = Geo.map(H, ps[i][0], ps[i][1]); hypot(q[0] - ps[i][2], q[1] - ps[i][3]) / px(H) }; val so = e.sorted(); val md = max(.35, so[so.size / 2] * 1.5); val lim = md * (if (affine) 3.0 else 2.6); for (i in w.indices) { val r = e[i] / lim; w[i] = if (r >= 1) 0.0 else ps[i][4] * (1 - r * r) * (1 - r * r) } }
        return H }
}
