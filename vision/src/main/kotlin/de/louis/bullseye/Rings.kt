package de.louis.bullseye

import kotlin.math.*

/** Boards differ: some have treble and double rings of 8 mm, others of 10 mm. This measures them on the empty board.
 *  Result: bull, outer bull, treble inside, treble outside, double inside, double outside (mm) or null if the picture is not clear enough */
object Rings {
    val NORM = floatArrayOf(6.35f, 15.9f, 99f, 107f, 162f, 170f)
    private fun med(v: FloatArray, n: Int = v.size): Float { v.sort(0, n); return v[n / 2] }
    private fun rg(f: Flat, q: Int): Double = ((f.rgb[3 * q].toInt() and 255) - (f.rgb[3 * q + 1].toInt() and 255)).toDouble()
    /** middle colour difference red minus green along the radius, step .2 mm */
    private fun profile(f: Flat, a0: Double, w: Double, n: Int, len: Int): FloatArray { val o = FloatArray(len); val v = FloatArray(n); for (i in 0 until len) { val r = i * .2; for (k in 0 until n) { val a = a0 + (k - (n - 1) / 2.0) * w; val x = f.n / 2.0 + r * sin(a) / f.mm - .5; val y = f.n / 2.0 - r * cos(a) / f.mm - .5; val xi = floor(x).toInt().coerceIn(0, f.n - 2); val yi = floor(y).toInt().coerceIn(0, f.n - 2); val fx = x - xi; val fy = y - yi; val p = yi * f.n + xi; v[k] = ((rg(f, p) * (1 - fx) + rg(f, p + 1) * fx) * (1 - fy) + (rg(f, p + f.n) * (1 - fx) + rg(f, p + f.n + 1) * fx) * fy).toFloat() }
            o[i] = med(v) }
        return FloatArray(len) { i -> var s = 0f; var c = 0; for (j in max(0, i - 2)..min(len - 1, i + 2)) { s += o[j]; c++ }
            s / c } }
    private fun edges(p: FloatArray, sign: Float, a: Double, b: Double): FloatArray? { val i0 = (a * 5).toInt(); val i1 = (b * 5).toInt(); var hi = -999f; for (i in i0..i1) hi = max(hi, p[i] * sign); fun m(x: Int, y: Int): Float { var s = 0f; for (i in x until y) s += p[i] * sign; return s / (y - x) }; val lo = min(m(i0, i0 + 8), m(i1 - 8, i1)); if (hi - lo < 14) return null; val t = (hi + lo) / 2; var u = -1; var w = -1; for (i in i0..i1) if (p[i] * sign > t) { if (u < 0) u = i; w = i }; return floatArrayOf(u / 5f, w / 5f) }
    fun measure(f: Flat): FloatArray? { val q = Array(4) { FloatArray(20) }; var n = 0
        for (s in 0 until 20) { val p = profile(f, s * PI / 10, PI / 180, 11, 910); val g = if (s % 2 == 0) 1f else -1f; val t = edges(p, g, 92.0, 114.0) ?: continue; val d = edges(p, g, 155.0, 178.0) ?: continue; q[0][n] = t[0]; q[1][n] = t[1]; q[2][n] = d[0]; q[3][n] = d[1]; n++ }
        if (n < 14) return null; val o = FloatArray(6); val lo = floatArrayOf(94f, 104f, 158.5f, 167f); val hi = floatArrayOf(101.5f, 109.5f, 164.5f, 175f)
        for (k in 0..3) { o[k + 2] = med(q[k], n); if (o[k + 2] < lo[k] || o[k + 2] > hi[k] || q[k][n * 3 / 4] - q[k][n / 4] > 2.4f) return null }; if (o[3] - o[2] !in 6.5f..11.5f || o[5] - o[4] !in 6.5f..12.5f) return null
        val c = profile(f, 0.0, PI / 30, 60, 130); val b = c.take(20).average().toFloat(); val g = c.slice(50..65).average().toFloat(); o[0] = NORM[0]; o[1] = NORM[1]; if (b - g > 30) { val i = (20..50).firstOrNull { c[it] < (b + g) / 2 }; if (i != null && i / 5f in 5.5f..8f) o[0] = i / 5f; val e = c.slice(105..125).average().toFloat(); val j = (62..100).firstOrNull { c[it] > (e + g) / 2 }; if (j != null && j / 5f in 14.5f..17.5f) o[1] = j / 5f }
        return o }
}
