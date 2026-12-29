import ai.onnxruntime.*
import de.louis.bullseye.*
import java.io.*
import java.nio.FloatBuffer
import javax.imageio.ImageIO
import java.awt.image.BufferedImage
import kotlin.math.*

class Ort(a: String, b: String, c: String = a.replace("coarse", "mid")) : Brain { val e = OrtEnvironment.getEnvironment(); val o = OrtSession.SessionOptions().apply { setIntraOpNumThreads(2) }; val sa = e.createSession(a, o); val sb = e.createSession(b, o); val sc = e.createSession(c, o)
    private fun run(s: OrtSession, x: FloatArray, n: Long): FloatArray { OnnxTensor.createTensor(e, FloatBuffer.wrap(x), longArrayOf(1, 6, n, n)).use { t -> s.run(mapOf("x" to t)).use { r -> val b = (r[0] as OnnxTensor).floatBuffer; return FloatArray(b.remaining()).also { b.get(it) } } } }
    override fun coarse(x: FloatArray) = run(sa, x, 256); override fun fine(x: FloatArray) = run(sb, x, 96); override fun mid(x: FloatArray) = run(sc, x, 128) }
fun load(f: String): Img { val i = ImageIO.read(File(f)); return wrap(i) }
fun wrap(i: BufferedImage): Img { val b = ByteArray(i.width * i.height * 3); val r = i.getRGB(0, 0, i.width, i.height, null, 0, i.width); for (k in r.indices) { b[3 * k] = (r[k] shr 16).toByte(); b[3 * k + 1] = (r[k] shr 8).toByte(); b[3 * k + 2] = r[k].toByte() }; return Img.of(b, i.width, i.height, 3, i.width * 3, 0) }
fun save(f: Flat, p: String) { val i = BufferedImage(f.n, f.n, 1); for (k in 0 until f.n * f.n) i.setRGB(k % f.n, k / f.n, ((f.rgb[3 * k].toInt() and 255) shl 16) or ((f.rgb[3 * k + 1].toInt() and 255) shl 8) or (f.rgb[3 * k + 2].toInt() and 255)); ImageIO.write(i, "png", File(p)) }
fun main(a: Array<String>) { val bf = BoardFinder()
    when (a[0]) {
        "find" -> for (f in File(a[1]).readLines()) { val im = load(f); val t = System.nanoTime(); val r = bf.find(im); println("$f|${(System.nanoTime() - t) / 1000000}|${r?.score}|${r?.h?.joinToString(",")}"); System.out.flush() }
        // a[1]=raw rgb24 stream file/pipe w h, prints events
        "video", "seq" -> { val w = a[2].toInt(); val h = a[3].toInt(); val fps = a[4].toDouble(); val inp = DataInputStream(BufferedInputStream(FileInputStream(a[1]), 1 shl 22)); var n = 0; val grid = if (a.size > 7) PrintWriter(a[7]) else null
            val eye = Eye(bf, DartNet(Ort(a[5], a[6])), object : Eye.Listener { override fun state(s: String) { println("${"%.2f".format(n / fps)} state $s") }
                override fun dart(h: Hit, before: Flat, after: Flat) { println("${"%.2f".format(n / fps)} DART ${"%.1f %.1f %.2f %.0f %.0f".format(h.x, h.y, h.conf, h.tailX, h.tailY)}") }
                override fun takeout() { println("${"%.2f".format(n / fps)} TAKEOUT") }; override fun grid(h: DoubleArray, w: Int, hh: Int, score: Double) { println("${"%.2f".format(n / fps)} GRID ${"%.2f".format(score)}") } })
            if (System.getenv("TRACE") != null) eye.trace = { println("${"%.2f".format(n / fps)} $it") }
            val buf = ByteArray(w * h * 3); var ns = 0L; var ok = 0; while (true) { try { inp.readFully(buf) } catch (e: EOFException) { break }; val im = Img.of(buf, w, h, 3, w * 3, 0); if (a[0] == "seq") { eye.count = 0; if (buf[0] == 40.toByte() && buf[1] == 40.toByte() && buf[w * h * 2] == 40.toByte()) eye.search() }; val t = System.nanoTime(); eye.frame(im, (n / fps * 1000).toLong()); ns += System.nanoTime() - t; if (eye.lost == 0 && eye.h != null) ok++; grid?.println("$n|${eye.lost}|${eye.h?.joinToString(",")}"); if (eye.count >= 3 && eye.boardEmpty) eye.count = 0; n++ }; grid?.close(); println("frames $n tracked $ok ms/frame ${ns / 1000000 / max(1, n)}") }
        // pairs: lines  before|after|h1|h2 -> hit
        "pair" -> { val net = DartNet(Ort(a[2], a[3])); val probe = Eye(bf, net, object : Eye.Listener { override fun state(s: String) {}; override fun dart(h: Hit, before: Flat, after: Flat) {}; override fun takeout() {}; override fun grid(h: DoubleArray, w: Int, hh: Int, score: Double) {} }); for (l in File(a[1]).readLines()) { val q = l.split("|"); val h1 = q[2].split(",").map { it.toDouble() }.toDoubleArray(); val h2 = q[3].split(",").map { it.toDouble() }.toDoubleArray(); val x = load(q[0]); val y = load(q[1]); val fa = Flat.warp(x, h1, 320, 1.6f); val fb = Flat.warp(y, h2, 320, 1.6f); val mp = ArrayList<FloatArray>(); probe.diff(fa, fb, 26f, mp); if (System.getenv("TRACE") != null) { net.trace = { System.err.println(it) }; System.err.println(q[1] + " aenderung " + mp.size) }; val r = net.find(fa, fb, Flat.warp(x, h1, 960, .5f), Flat.warp(y, h2, 960, .5f), mp); println("${q[1]}|" + (r?.let { "%.2f|%.2f|%.2f|%.0f|%.0f".format(it.x, it.y, it.conf, it.tailX, it.tailY) } ?: "none")) } }
    } }
