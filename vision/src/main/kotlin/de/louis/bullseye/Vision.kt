package de.louis.bullseye

import kotlin.math.*

/** Rotated view on an RGBA/RGB byte buffer without copying. */
class Img(val b: ByteArray, val w: Int, val h: Int, private val off: Int, private val sx: Int, private val sy: Int) {
    fun ch(x: Int, y: Int, c: Int): Int = b[off + x * sx + y * sy + c].toInt() and 255
    fun bil(x: Float, y: Float, out: FloatArray, o: Int) {
        val x0 = floor(x).toInt().coerceIn(0, w - 2); val y0 = floor(y).toInt().coerceIn(0, h - 2)
        val fx = (x - x0).coerceIn(0f, 1f); val fy = (y - y0).coerceIn(0f, 1f); val p = off + x0 * sx + y0 * sy
        for (c in 0..2) { val a = b[p + c].toInt() and 255; val d = b[p + sx + c].toInt() and 255; val e = b[p + sy + c].toInt() and 255; val f = b[p + sx + sy + c].toInt() and 255
            out[o + c] = (a * (1 - fx) + d * fx) * (1 - fy) + (e * (1 - fx) + f * fx) * fy }
    }
    companion object {
        /** rot = degrees clockwise the picture must be turned to be upright */
        fun of(b: ByteArray, w: Int, h: Int, ps: Int, rs: Int, rot: Int): Img = when (rot) {
            90 -> Img(b, h, w, (h - 1) * rs, -rs, ps)
            180 -> Img(b, w, h, (h - 1) * rs + (w - 1) * ps, -ps, -rs)
            270 -> Img(b, h, w, (w - 1) * ps, rs, -ps)
            else -> Img(b, w, h, 0, ps, rs)
        }
    }
}

object Geo {
    /** homography from 4 point pairs, h33 = 1 */
    fun solve(p: Array<DoubleArray>, q: Array<DoubleArray>): DoubleArray? {
        val a = Array(8) { DoubleArray(9) }
        for (i in 0..3) { val (x, y) = p[i]; val (u, v) = q[i]
            a[2 * i] = doubleArrayOf(x, y, 1.0, 0.0, 0.0, 0.0, -u * x, -u * y, u); a[2 * i + 1] = doubleArrayOf(0.0, 0.0, 0.0, x, y, 1.0, -v * x, -v * y, v) }
        for (i in 0..7) { var k = i; for (j in i..7) if (abs(a[j][i]) > abs(a[k][i])) k = j
            val t = a[i]; a[i] = a[k]; a[k] = t; if (abs(a[i][i]) < 1e-12) return null
            for (j in 0..7) if (j != i) { val f = a[j][i] / a[i][i]; for (c in i..8) a[j][c] -= f * a[i][c] } }
        return DoubleArray(9) { if (it == 8) 1.0 else a[it][8] / a[it][it] }
    }
    fun map(h: DoubleArray, x: Double, y: Double): DoubleArray { val w = h[6] * x + h[7] * y + h[8]; return doubleArrayOf((h[0] * x + h[1] * y + h[2]) / w, (h[3] * x + h[4] * y + h[5]) / w) }
    val CAL = Array(4) { val a = Math.toRadians(it * 90 + 9.0); doubleArrayOf(170 * sin(a), 170 * cos(a)) }
    fun norm(h: DoubleArray, w: Int, hh: Int) = DoubleArray(9) { if (it < 3) h[it] / w else if (it < 6) h[it] / hh else h[it] }
    fun denorm(h: DoubleArray, w: Int, hh: Int) = DoubleArray(9) { if (it < 3) h[it] * w else if (it < 6) h[it] * hh else h[it] }
}

/** Finds the dartboard and fits the digital grid (all H map board mm to image pixels). */
class BoardFinder {
    class Result(val h: DoubleArray, val score: Double)
    private class Maps(val w: Int, val h: Int, val l: FloatArray, val c: FloatArray)
    private val order = 20

    private fun maps(im: Img, tw: Int): Pair<Maps, Double> {
        val f = im.w.toDouble() / tw; val th = (im.h / f).toInt(); val lum = FloatArray(tw * th); val chr = FloatArray(tw * th); val n = max(1, f.toInt())
        for (y in 0 until th) for (x in 0 until tw) { var r = 0; var g = 0; var b = 0; var k = 0; val x0 = (x * f).toInt(); val y0 = (y * f).toInt(); val st = max(1, n / 3)
            var j = 0; while (j < n) { var i = 0; while (i < n) { val xx = min(im.w - 1, x0 + i); val yy = min(im.h - 1, y0 + j); r += im.ch(xx, yy, 0); g += im.ch(xx, yy, 1); b += im.ch(xx, yy, 2); k++; i += st }; j += st }
            val rr = r.toFloat() / k; val gg = g.toFloat() / k; val bb = b.toFloat() / k; lum[y * tw + x] = 0.3f * rr + 0.59f * gg + 0.11f * bb
            chr[y * tw + x] = ((rr - gg) / (rr + gg + bb + 40f) * 5f).coerceIn(-1f, 1f) }
        // local contrast normalisation
        val rad = tw / 7; val m = box(lum, tw, th, rad); val sq = FloatArray(lum.size) { lum[it] * lum[it] }; val m2 = box(sq, tw, th, rad)
        val l = FloatArray(lum.size) { val sd = sqrt(max(0f, m2[it] - m[it] * m[it])) + 6f; ((lum[it] - m[it]) / sd).coerceIn(-1.3f, 1.3f) }
        return Pair(Maps(tw, th, l, chr), f)
    }
    private fun box(a: FloatArray, w: Int, h: Int, r: Int): FloatArray {
        val s = DoubleArray((w + 1) * (h + 1)); for (y in 0 until h) { var q = 0.0; for (x in 0 until w) { q += a[y * w + x]; s[(y + 1) * (w + 1) + x + 1] = s[y * (w + 1) + x + 1] + q } }
        val o = FloatArray(a.size); for (y in 0 until h) { val y0 = max(0, y - r); val y1 = min(h, y + r + 1); for (x in 0 until w) { val x0 = max(0, x - r); val x1 = min(w, x + r + 1)
            o[y * w + x] = ((s[y1 * (w + 1) + x1] - s[y0 * (w + 1) + x1] - s[y1 * (w + 1) + x0] + s[y0 * (w + 1) + x0]) / ((y1 - y0) * (x1 - x0))).toFloat() } }
        return o
    }
    // template: x, y, expected luminance, expected chroma
    private val coarse: Array<FloatArray>; private val fine: Array<FloatArray>
    init {
        val c = ArrayList<FloatArray>(); val f = ArrayList<FloatArray>()
        fun p(r: Double, deg: Double, l: Float, k: Float) = floatArrayOf((r * sin(Math.toRadians(deg))).toFloat(), (r * cos(Math.toRadians(deg))).toFloat(), l, k)
        for (i in 0 until order) { val e = i % 2 == 0; val d = i * 18.0; val s = if (e) -1f else 1f; val q = if (e) 1f else -1f
            for (r in doubleArrayOf(62.0, 80.0, 122.0, 135.0, 148.0)) c += p(r, d, s, 0f); c += p(103.0, d, 0f, q * .8f); c += p(166.0, d, 0f, q); c += p(181.0, d, -.8f, 0f)
            for (o in doubleArrayOf(-7.3, -4.0, 0.0, 4.0, 7.3)) { for (r in doubleArrayOf(55.0, 72.0, 90.0, 95.5, 110.5, 118.0, 135.0, 150.0, 158.5)) f += p(r, d + o, s, 0f); for (r in doubleArrayOf(101.0, 103.0, 105.0, 164.0, 166.0, 168.0)) f += p(r, d + o, 0f, q * 1.3f); f += p(173.5, d + o, -1f, 0f); f += p(178.0, d + o, -.6f, 0f) } }
        for (a in 0 until 12) { f += p(3.5, a * 30.0, 0f, 1.2f); f += p(9.0, a * 30.0, 0f, -1.2f); f += p(13.0, a * 30.0, 0f, -1.2f) }
        coarse = c.toTypedArray(); fine = f.toTypedArray()
    }
    private fun score(m: Maps, h: DoubleArray, t: Array<FloatArray>): Double {
        var s = 0.0; var n = 0.0
        for (p in t) { val w = h[6] * p[0] + h[7] * p[1] + h[8]; val x = (h[0] * p[0] + h[1] * p[1] + h[2]) / w - .5; val y = (h[3] * p[0] + h[4] * p[1] + h[5]) / w - .5
            n += abs(p[2]) + abs(p[3]); if (x < 0 || y < 0 || x >= m.w - 1 || y >= m.h - 1 || w <= 0) { s -= .3; continue }
            val x0 = x.toInt(); val y0 = y.toInt(); val fx = x - x0; val fy = y - y0; val i = y0 * m.w + x0
            fun g(a: FloatArray) = (a[i] * (1 - fx) + a[i + 1] * fx) * (1 - fy) + (a[i + m.w] * (1 - fx) + a[i + m.w + 1] * fx) * fy
            if (p[2] != 0f) s += p[2] * g(m.l); if (p[3] != 0f) s += p[3] * (g(m.c) * 1.6).coerceIn(-1.0, 1.0) }
        return s / n
    }
    private fun refine(m: Maps, h0: DoubleArray, t: Array<FloatArray>, steps: DoubleArray, iters: Int): Result {
        val q = Array(4) { Geo.map(h0, Geo.CAL[it][0], Geo.CAL[it][1]) }; var best = score(m, h0, t); var bh = h0
        // moves: move, scale x/y, shear, rotate, single corners
        val mv = ArrayList<Array<DoubleArray>>(); fun add(f: (Int) -> DoubleArray) { mv += Array(4) { f(it) } }
        val cx = q.sumOf { it[0] } / 4; val cy = q.sumOf { it[1] } / 4; val rad = q.maxOf { hypot(it[0] - cx, it[1] - cy) }
        add { doubleArrayOf(1.0, 0.0) }; add { doubleArrayOf(0.0, 1.0) }; add { doubleArrayOf((q[it][0] - cx) / rad, 0.0) }; add { doubleArrayOf(0.0, (q[it][1] - cy) / rad) }; add { doubleArrayOf((q[it][0] - cx) / rad, (q[it][1] - cy) / rad) }
        add { doubleArrayOf((q[it][1] - cy) / rad, 0.0) }; add { doubleArrayOf(0.0, (q[it][0] - cx) / rad) }; add { doubleArrayOf(-(q[it][1] - cy) / rad, (q[it][0] - cx) / rad) }
        for (k in 0..3) { add { i -> doubleArrayOf(if (i == k) 1.0 else 0.0, 0.0) }; add { i -> doubleArrayOf(0.0, if (i == k) 1.0 else 0.0) } }
        for (st in steps) for (it in 0 until iters) { var any = false
            for (d in mv) for (sg in intArrayOf(1, -1)) { val z = Array(4) { doubleArrayOf(q[it][0] + sg * st * d[it][0], q[it][1] + sg * st * d[it][1]) }; val h = Geo.solve(Geo.CAL, z) ?: continue; val s = score(m, h, t)
                if (s > best + 1e-7) { best = s; bh = h; for (i in 0..3) q[i] = z[i]; any = true } }
            if (!any) break }
        return Result(bh, best)
    }
    fun find(im: Img): Result? {
        val (m, f) = maps(im, 320 * im.w / max(im.w, im.h)); val bl = Maps(m.w, m.h, box(m.l, m.w, m.h, 1), box(m.c, m.w, m.h, 1))
        var b = pass(bl, false); if (b == null || b.score < .72) { val c = pass(bl, true); if (c != null && (b == null || c.score > b.score)) b = c }
        if (b == null || b.score < .4) return null; val r = polish(im, scale(b.h, f)); return if (r.score < .5) null else r
    }
    private fun pass(bl: Maps, steep: Boolean): Result? {
        val top = ArrayList<Result>(); val big = min(bl.w, bl.h); var s = (if (steep) .25 else .13) * big / 170
        while (s < (if (steep) .62 else .56) * big / 170) { val st = max(2.0, 11 * s)
            for (a in if (steep) doubleArrayOf(.7, .56, .43) else doubleArrayOf(1.0, .84, .68, .52)) for (e in if (steep) doubleArrayOf(1.0) else doubleArrayOf(1.0, .84)) for (sh in if (steep) doubleArrayOf(-.3, -.15, 0.0, .15, .3) else doubleArrayOf(0.0, -.16, .16)) for (px in if (steep) doubleArrayOf(-.0024, -.0012, .0012, .0024) else doubleArrayOf(0.0)) { if (!steep && sh != 0.0 && a == 1.0) continue
                val R = 170 * s; var y = R * e * .8; while (y < bl.h - R * e * .8) { var x = R * a * .8; while (x < bl.w - R * a * .8) {
                    val h = doubleArrayOf(s * a + x * px, 0.0, x, s * sh + y * px, -s * e, y, px, 0.0, 1.0); val c = quick(bl, h); if (c > .2) top += Result(h, c); x += st }; y += st } }
            s *= 1.09 }
        if (top.isEmpty()) return null; top.sortByDescending { it.score }
        val seeds = ArrayList<Result>(); for (c in top) { if (seeds.size >= 24) break; if (seeds.none { val dx = it.h[2] - c.h[2]; val dy = it.h[5] - c.h[5]; hypot(dx, dy) < 8 * it.h[4].absoluteValue && abs(it.h[0] / c.h[0] - 1) < .1 && abs(it.h[3] - c.h[3]) < .05 * abs(it.h[4]) && abs(it.h[4] / c.h[4] - 1) < .1 && it.h[6] == c.h[6] }) seeds += c }
        var best: Result? = null; val small = big / 60.0
        for (q in seeds) for (px in if (steep) doubleArrayOf(0.0) else doubleArrayOf(0.0, .0009, -.0009)) { val h = q.h.copyOf(); h[6] += px; h[0] += h[2] * px; h[3] += h[5] * px; val r = refine(bl, h, coarse, doubleArrayOf(small, small / 2, small / 4), 5).let { refine(bl, it.h, fine, doubleArrayOf(small / 3, small / 8), 6) }; if (best == null || r.score > best.score) best = r }
        return best
    }
    private fun scale(h: DoubleArray, f: Double) = DoubleArray(9) { if (it < 6) h[it] * f else h[it] }
    private fun quick(m: Maps, h: DoubleArray): Double { // affine shortcut with early exit
        var s = 0.0; var k = 0; var n = 0.0
        for (p in coarse) { val w = 1 + h[6] * p[0]; if (w < .3) return 0.0; val x = ((h[0] * p[0] + h[1] * p[1] + h[2]) / w).toInt(); val y = ((h[3] * p[0] + h[4] * p[1] + h[5]) / w).toInt(); n += abs(p[2]) + abs(p[3]); k++
            if (x >= 0 && y >= 0 && x < m.w && y < m.h) { val i = y * m.w + x; s += p[2] * m.l[i] + p[3] * (m.c[i] * 1.6f).coerceIn(-1f, 1f) }
            if (k == 40 && s < .1 * n) return 0.0 }
        return s / n
    }
    /** precise fit at higher resolution; also used to follow small camera shifts */
    fun polish(im: Img, h: DoubleArray, wide: Boolean = true): Result {
        val tw = min(im.w, (900.0 * im.w / max(im.w, im.h)).toInt()); val (m, f) = maps(im, tw); val u = tw / 900.0 * (if (im.h > im.w) 900.0 / tw * im.w / im.h else 1.0)
        val r = refine(m, scale(h, 1 / f), fine, if (wide) doubleArrayOf(6 * u, 3 * u, 1.5 * u, .7 * u, .3 * u, .12 * u) else doubleArrayOf(2 * u, .8 * u, .3 * u, .12 * u), 8); return Result(scale(r.h, f), r.score)
    }
}

/** Board seen from the front, RGB bytes. n pixels, mm per pixel. */
class Flat(val n: Int, val mm: Float, val rgb: ByteArray) {
    fun lum(i: Int) = ((rgb[3 * i].toInt() and 255) * 77 + (rgb[3 * i + 1].toInt() and 255) * 151 + (rgb[3 * i + 2].toInt() and 255) * 28) shr 8
    companion object {
        fun warp(im: Img, h: DoubleArray, n: Int, mm: Float, cx: Float = 0f, cy: Float = 0f, ss: Int = 1): Flat {
            val o = ByteArray(n * n * 3); val t = FloatArray(3); val a = FloatArray(3); val k = 1f / (ss * ss)
            for (y in 0 until n) for (x in 0 until n) { a[0] = 0f; a[1] = 0f; a[2] = 0f
                for (j in 0 until ss) for (i in 0 until ss) { val px = cx + (x + (i + .5f) / ss - n * .5f) * mm; val py = cy - (y + (j + .5f) / ss - n * .5f) * mm
                    val w = h[6] * px + h[7] * py + h[8]; val u = ((h[0] * px + h[1] * py + h[2]) / w - .5).toFloat(); val v = ((h[3] * px + h[4] * py + h[5]) / w - .5).toFloat()
                    if (u >= -1 && v >= -1 && u <= im.w && v <= im.h) { im.bil(u, v, t, 0); a[0] += t[0]; a[1] += t[1]; a[2] += t[2] } }
                val q = 3 * (y * n + x); o[q] = (a[0] * k + .5f).toInt().toByte(); o[q + 1] = (a[1] * k + .5f).toInt().toByte(); o[q + 2] = (a[2] * k + .5f).toInt().toByte() }
            return Flat(n, mm, o)
        }
    }
}

interface Brain { /** 6 x n x n floats in, 2 x n/2 x n/2 out */ fun coarse(x: FloatArray): FloatArray; fun fine(x: FloatArray): FloatArray }

class Hit(val x: Float, val y: Float, val conf: Float, val tailX: Float, val tailY: Float)

class DartNet(private val brain: Brain) {
    private fun input(a: Flat, b: Flat): FloatArray { val m = a.n * a.n; val x = FloatArray(6 * m); val g = gain(a, b)
        for (i in 0 until m) for (c in 0..2) { x[c * m + i] = (a.rgb[3 * i + c].toInt() and 255) / 255f; x[(c + 3) * m + i] = min(1f, (b.rgb[3 * i + c].toInt() and 255) / 255f * g[c]) }; return x }
    private fun sig(v: Float) = 1f / (1f + exp(-v))
    private fun peak(o: FloatArray, m: Int, mm: Float): FloatArray { var bi = 0; for (i in 0 until m * m) if (o[i] > o[bi]) bi = i
        val cy = (bi / m).coerceIn(2, m - 3); val cx = (bi % m).coerceIn(2, m - 3); var s = 1e-6f; var sx = 0f; var sy = 0f
        for (j in -2..2) for (i in -2..2) { val w = sig(o[(cy + j) * m + cx + i]); s += w; sx += w * i; sy += w * j }
        return floatArrayOf((cx + sx / s + .5f - m / 2f) * 2 * mm, -(cy + sy / s + .5f - m / 2f) * 2 * mm, sig(o[bi])) }
    private fun fine(da: Flat, db: Flat, cx: Float, cy: Float): FloatArray { val ca = crop(da, cx, cy); val cb = crop(db, cx, cy); val x = input(ca, cb); val f = brain.fine(x); val n = 96; val z = FloatArray(x.size); for (c in 0..5) for (y in 0 until n) for (i in 0 until n) z[(c * n + y) * n + i] = x[(c * n + y) * n + n - 1 - i]
        val g = brain.fine(z); val m = 48; val o = FloatArray(m * m); for (y in 0 until m) for (i in 0 until m) o[y * m + i] = (f[y * m + i] + g[y * m + m - 1 - i]) / 2; val q = peak(o, m, .5f); return floatArrayOf(round(cx / .5f) * .5f + q[0], round(cy / .5f) * .5f + q[1], q[2]) }
    /** before / after at 256 px and 0.5 mm detail pictures (800 px). */
    fun find(a: Flat, b: Flat, da: Flat, db: Flat): Hit? {
        val o = brain.coarse(input(a, b)); val m = a.n / 2; val work = o.copyOf(m * m); var best: FloatArray? = null; var bs = 0f; var cs = 0f
        for (k in 0..2) { val p = peak(work, m, a.mm); if (p[2] < (if (k == 0) .04f else .1f)) break
            var q = fine(da, db, p[0], p[1]); if (hypot(q[0] - p[0], q[1] - p[1]) > 7f) { val r = fine(da, db, q[0], q[1]); if (r[2] > q[2] * .6f) q = r }
            val s = sqrt(p[2]) * q[2]; if (s > bs) { bs = s; best = q; cs = p[2] }
            val ix = (p[0] / (2 * a.mm) + m / 2f).toInt(); val iy = (-p[1] / (2 * a.mm) + m / 2f).toInt(); for (y in iy - 5..iy + 5) for (x in ix - 5..ix + 5) if (x in 0 until m && y in 0 until m) work[y * m + x] = -20f }
        val t = best ?: return null; if (t[2] < .05f) return null; val conf = min(1f, max(t[2], 0f) * (.5f + .5f * min(1f, cs * 2)))
        // straight line through all pixels of the dart; if the tip is hidden, the estimate is pulled onto it
        val line = line(o, m, a.mm, t[0], t[1]); var x = t[0]; var y = t[1]
        if (line != null && t[2] < .25f) { val dx = line[2]; val dy = line[3]; val u = (x - line[0]) * dx + (y - line[1]) * dy; val lx = line[0] + u * dx; val ly = line[1] + u * dy; if (hypot(lx - x, ly - y) < 8) { x = (x + lx) / 2; y = (y + ly) / 2 } }
        return Hit(x, y, conf, line?.get(4) ?: x, line?.get(5) ?: y)
    }
    private fun line(o: FloatArray, m: Int, mm: Float, tx: Float, ty: Float): FloatArray? { var s = 0f; var mx = 0f; var my = 0f; val k = m * m; val pts = ArrayList<FloatArray>()
        for (i in 0 until k) { val w = sig(o[k + i]); if (w < .35f) continue; val x = (i % m + .5f - m / 2f) * 2 * mm; val y = -(i / m + .5f - m / 2f) * 2 * mm; pts += floatArrayOf(x, y, w); s += w; mx += w * x; my += w * y }
        if (pts.size < 5) return null; mx /= s; my /= s; var a = 0f; var b = 0f; var c = 0f; for (p in pts) { val x = p[0] - mx; val y = p[1] - my; a += p[2] * x * x; b += p[2] * x * y; c += p[2] * y * y }
        val th = .5f * atan2(2 * b, a - c); var dx = cos(th); var dy = sin(th); if ((mx - tx) * dx + (my - ty) * dy < 0) { dx = -dx; dy = -dy }; val e = pts.maxOf { (it[0] - mx) * dx + (it[1] - my) * dy }; return floatArrayOf(mx, my, dx, dy, mx + e * dx, my + e * dy) }
    private fun crop(d: Flat, cx: Float, cy: Float): Flat { val n = 96; val o = ByteArray(n * n * 3); val x0 = round(cx / d.mm).toInt() + d.n / 2 - n / 2; val y0 = -round(cy / d.mm).toInt() + d.n / 2 - n / 2
        for (y in 0 until n) for (x in 0 until n) { val u = (x + x0).coerceIn(0, d.n - 1); val v = (y + y0).coerceIn(0, d.n - 1); for (c in 0..2) o[3 * (y * n + x) + c] = d.rgb[3 * (v * d.n + u) + c] }; return Flat(n, d.mm, o) }
    companion object { /** brightness change between two pictures (median ratio) */
        fun gain(a: Flat, b: Flat): FloatArray { val g = FloatArray(3); val m = a.n * a.n; val st = max(1, m / 2500); for (c in 0..2) { val r = ArrayList<Float>(); var i = 0; while (i < m) { val p = a.rgb[3 * i + c].toInt() and 255; val q = b.rgb[3 * i + c].toInt() and 255; if (p in 25..240 && q in 15..245) r += p.toFloat() / q; i += st }; r.sort(); g[c] = if (r.size < 30) 1f else r[r.size / 2].coerceIn(.6f, 1.6f) }; return g } }
}

/** Watches the board: calm picture, new dart, darts pulled out. */
class Watcher(private val net: DartNet, private val emit: Listener) {
    interface Listener { fun state(s: String); fun dart(h: Hit, before: Flat, after: Flat); fun takeout() }
    var h: DoubleArray? = null; var expect = true; var count = 0
    private var last: Flat? = null; private var ref: Flat? = null; private var refD: Flat? = null; private var empty: Flat? = null; private var calmSince = 0L; private var st = ""; private var on = 0; private var big = false; private var tried: Flat? = null; private var tries = 0; private var pulling = false
    private fun set(s: String) { if (s != st) { st = s; emit.state(s) } }
    fun reset(full: Boolean = true) { last = null; ref = null; refD = null; tried = null; pulling = false; st = ""; if (full) { empty = null; on = 0 } }
    val boardEmpty get() = on == 0
    /** share of board pixels that differ clearly */
    fun diff(a: Flat, b: Flat, lim: Int = 26): Double { val g = DartNet.gain(a, b); var k = 0; var n = 0; val c = a.n / 2f
        for (y in 2 until a.n - 2 step 2) for (x in 2 until a.n - 2 step 2) { val dx = x - c; val dy = y - c; if (dx * dx + dy * dy > c * c * 1.05f) continue; n++; val i = y * a.n + x; var d = 0f
            // tolerant against tiny shifts: smallest difference to neighbours
            for (q in 0..2) { val v = (b.rgb[3 * i + q].toInt() and 255) * g[q]; var m = 999f; for (o in intArrayOf(0, 1, -1, a.n, -a.n)) m = min(m, abs((a.rgb[3 * (i + o) + q].toInt() and 255) - v)); d = max(d, m) }; if (d > lim) k++ }
        return k.toDouble() / n }
    fun frame(im: Img, t: Long) { val hh = h ?: return; val f = Flat.warp(im, hh, 256, 1.6f); val p = last; last = f; if (p == null) { calmSince = t; return }
        val mv = diff(p, f, 22); if (mv > .0025) { calmSince = t; if (mv > .05) big = true; if (mv > .02) set("busy"); return }
        if (t - calmSince < 260) return
        val r = ref; if (r == null) { ref = f; refD = Flat.warp(im, hh, 800, .5f); if (empty == null) empty = f else if (on == 0 && diff(empty!!, f) > .0016) on = 1; set("ready"); big = false; return }
        val d = diff(r, f); if (d < .0011) { if (t - calmSince > 1500 && d < .0004) { ref = f; if (t - calmSince > 3000) { refD = Flat.warp(im, hh, 800, .5f); calmSince = t }; if (on == 0) empty = f }; big = false; set("ready"); return }
        if (d > .42) { set("busy"); return } // someone stands in front
        val e = empty!!; val dn = diff(e, f); val dr = diff(e, r)
        if (on > 0 && (dn < .0016 || dn < dr * .3)) { // board is free again
            on = 0; pulling = false; ref = f; refD = Flat.warp(im, hh, 800, .5f); empty = f; big = false; emit.takeout(); set("ready"); return }
        if (on > 0 && (pulling || dn < dr * .74)) { pulling = true; ref = f; refD = Flat.warp(im, hh, 800, .5f); set("busy"); return }
        if (!expect || count >= 3) { set("ready"); if (on == 0) return; return }
        val tr = tried; if (tr != null && diff(tr, f) < .001 && tries >= 3) { if (t - calmSince > 2500) { ref = f; refD = Flat.warp(im, hh, 800, .5f); if (on == 0) empty = f; tried = null }; return }
        if (tr == null || diff(tr, f) >= .001) tries = 0; tried = f; tries++
        val now = Flat.warp(im, hh, 800, .5f); val hit = net.find(r, f, refD!!, now) ?: return
        val b4 = refD!!; ref = f; refD = now; on++; count++; tried = null; big = false; emit.dart(hit, b4, now); set("ready") }
    /** after a manual entry: take the present picture as the new starting point */
    fun rearm() { ref = null; refD = null; tried = null }
    fun markDart() { on++ }
}
