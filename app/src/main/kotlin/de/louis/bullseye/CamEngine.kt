package de.louis.bullseye

import ai.onnxruntime.*
import android.annotation.SuppressLint
import android.graphics.Bitmap
import android.os.SystemClock
import android.util.*
import androidx.camera.core.*
import androidx.camera.core.resolutionselector.*
import androidx.camera.lifecycle.ProcessCameraProvider
import org.json.*
import java.io.ByteArrayOutputStream
import java.nio.FloatBuffer
import java.util.concurrent.*
import kotlin.math.*

class OrtBrain(c: android.content.Context) : Brain {
    private val e = OrtEnvironment.getEnvironment(); private val o = OrtSession.SessionOptions().apply { setIntraOpNumThreads(4) }
    private val a = e.createSession(c.assets.open("coarse.onnx").use { it.readBytes() }, o); private val b = e.createSession(c.assets.open("fine.onnx").use { it.readBytes() }, o); private val d = e.createSession(c.assets.open("mid.onnx").use { it.readBytes() }, o)
    private fun run(s: OrtSession, x: FloatArray, n: Long): FloatArray = OnnxTensor.createTensor(e, FloatBuffer.wrap(x), longArrayOf(1, 6, n, n)).use { t -> s.run(mapOf("x" to t)).use { r -> val f = (r[0] as OnnxTensor).floatBuffer; FloatArray(f.remaining()).also { f.get(it) } } }
    override fun coarse(x: FloatArray) = run(a, x, 256); override fun mid(x: FloatArray) = run(d, x, 128); override fun fine(x: FloatArray) = run(b, x, 96)
}

class CamEngine(private val act: MainActivity) : Eye.Listener {
    private val ex = Executors.newSingleThreadExecutor(); private val side = Executors.newSingleThreadExecutor(); private val finder = BoardFinder(); private val eye by lazy { Eye(finder, DartNet(OrtBrain(act)), this) { side.execute(it) } }
    @Volatile var live = false; private var cam: Camera? = null; private var prov: ProcessCameraProvider? = null; private var ana: ImageAnalysis? = null; private var z = 1f; private var on = false; private var buf = ByteArray(0); private var lastLive = 0L; private val pending = java.util.concurrent.atomic.AtomicInteger(); private var turn = act.prefs.getInt("turn", 0); private var manual: DoubleArray? = null; private var now: Img? = null; private var focused = false

    fun start() { if (on) return; on = true; focused = false; val f = ProcessCameraProvider.getInstance(act); f.addListener({ try { if (!on) return@addListener; val p = f.get(); prov = p; p.unbindAll()
        val sel = ResolutionSelector.Builder().setAspectRatioStrategy(AspectRatioStrategy.RATIO_16_9_FALLBACK_AUTO_STRATEGY).setResolutionStrategy(ResolutionStrategy(Size(1920, 1080), ResolutionStrategy.FALLBACK_RULE_CLOSEST_HIGHER_THEN_LOWER)).build()
        val a = ImageAnalysis.Builder().setResolutionSelector(sel).setOutputImageFormat(ImageAnalysis.OUTPUT_IMAGE_FORMAT_RGBA_8888).setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST).setTargetRotation(act.display?.rotation ?: 0).build()
        ex.execute { try { eye.search() } catch (e: Throwable) { Log.e("Bullseye", "models", e); act.js("toast", JSONObject().put("t", "Die Erkennung konnte nicht geladen werden.")) } }; a.setAnalyzer(ex) { i -> i.use { try { frame(it) } catch (e: Exception) { Log.e("Bullseye", "frame", e) } } }; ana = a; cam = p.bindToLifecycle(act, CameraSelector.DEFAULT_BACK_CAMERA, a); zoom(z)
    } catch (e: Exception) { Log.e("Bullseye", "cam", e); on = false; act.js("toast", JSONObject().put("t", "Die Kamera lässt sich gerade nicht öffnen.")) } }, act.mainExecutor) }
    fun stop() { on = false; prov?.unbindAll(); cam = null; ana = null }
    fun rotate() { val r = act.display?.rotation ?: 0; ana?.let { if (it.targetRotation != r) { it.targetRotation = r; ex.execute { eye.search() } } } }
    fun zoom(v: Float) { z = v; cam?.let { c -> c.cameraControl.setZoomRatio(v.coerceIn(c.cameraInfo.zoomState.value?.minZoomRatio ?: 1f, c.cameraInfo.zoomState.value?.maxZoomRatio ?: 1f)) } }
    /** sharpen and expose for the board; the camera keeps adjusting afterwards */
    private fun focus(h: DoubleArray, w: Int, hh: Int) { val c = cam ?: return; val p = Geo.map(h, 0.0, 0.0); val q = doubleArrayOf(p[0] / w, p[1] / hh); val f = ana?.let { SurfaceOrientedMeteringPointFactory(1f, 1f, it) } ?: return; if (q[0] !in 0.0..1.0 || q[1] !in 0.0..1.0) return
        val (x, y) = when (c.cameraInfo.getSensorRotationDegrees(act.display?.rotation ?: 0)) { 90 -> kotlin.Pair(q[1], 1 - q[0]); 180 -> kotlin.Pair(1 - q[0], 1 - q[1]); 270 -> kotlin.Pair(1 - q[1], q[0]); else -> kotlin.Pair(q[0], q[1]) }
        try { c.cameraControl.startFocusAndMetering(FocusMeteringAction.Builder(f.createPoint(x.toFloat(), y.toFloat(), .3f), FocusMeteringAction.FLAG_AF or FocusMeteringAction.FLAG_AE).setAutoCancelDuration(6, TimeUnit.SECONDS).build()) } catch (_: Exception) { } }
    fun search() { ex.execute { turn = 0; act.prefs.edit().putInt("turn", 0).apply(); eye.twist = 0; eye.search(); focused = false } }
    fun manual(h: DoubleArray) { ex.execute { manual = h } }
    fun twist(k: Int) { ex.execute { turn = Math.floorMod(turn + k, 10); act.prefs.edit().putInt("turn", turn).apply(); eye.twist = turn; eye.spin(k) } }
    fun expect(b: Boolean, n: Int) { ex.execute { eye.expect = b; eye.turn(n) } }
    fun rearm() { ex.execute { eye.rearm() } }

    private fun frame(p: ImageProxy) { val pl = p.planes[0]; val n = pl.buffer.remaining(); if (buf.size < n + 8) buf = ByteArray(n + 8); pl.buffer.get(buf, 0, n); val im = Img.of(buf, p.width, p.height, pl.pixelStride, pl.rowStride, p.imageInfo.rotationDegrees); val t = SystemClock.elapsedRealtime(); eye.scan = !live; eye.twist = turn
        manual?.let { eye.forget(); eye.place(im, Geo.denorm(it, im.w, im.h), 1.0); manual = null }
        eye.frame(im, t); if (t - lastLive > (if (act.tvWatching()) 90 else 125) && pending.get() < 2) { lastLive = t; show(im) } }
    private fun mark(q: Seen): JSONObject = JSONObject().put("x", q.x.toDouble()).put("y", q.y.toDouble()).put("tx", q.tailX.toDouble()).put("ty", q.tailY.toDouble())
    /** the picture for the screen together with everything that was recognised in it */
    private fun show(im: Img) { val h = eye.h; val good = h != null && eye.lost == 0; var x0 = 0.0; var y0 = 0.0; var cw = im.w.toDouble(); var chh = im.h.toDouble()
        if (good && !live) { val q = (0 until 24).map { val a = it * PI / 12; Geo.map(h!!, 232 * sin(a), 232 * cos(a)) }; val l = q.minOf { it[0] }; val r = q.maxOf { it[0] }; val u = q.minOf { it[1] }; val d = q.maxOf { it[1] }; val s = (max(r - l, d - u) * 1.06).coerceIn(80.0, max(im.w, im.h).toDouble()); val bw = min(s, im.w.toDouble()); val bh = min(s, im.h.toDouble()); x0 = ((l + r) / 2 - bw / 2).coerceIn(0.0, im.w - bw); y0 = ((u + d) / 2 - bh / 2).coerceIn(0.0, im.h - bh); cw = bw; chh = bh }
        val tv = act.tvWatching(); val s = (if (live) 960 else if (tv) 900 else 680) / max(cw, chh); val w = (cw * s).toInt(); val hh = (chh * s).toInt(); val px = IntArray(w * hh); for (y in 0 until hh) { val v = min(im.h - 1, (y0 + y / s).toInt()); for (x in 0 until w) { val u = min(im.w - 1, (x0 + x / s).toInt()); px[y * w + x] = (255 shl 24) or (im.ch(u, v, 0) shl 16) or (im.ch(u, v, 1) shl 8) or im.ch(u, v, 2) } }
        val o = JSONObject(); if (good) { val a = h!!; o.put("H", JSONArray(DoubleArray(9) { when (it) { 0, 1, 2 -> (a[it] - x0 * a[6 + it]) / cw; 3, 4, 5 -> (a[it] - y0 * a[3 + it]) / chh; else -> a[it] } }.toList()))
            o.put("k", JSONArray(eye.tr.knots.map { JSONArray(listOf(it.x.roundToInt(), it.y.roundToInt(), if (it.ok) 1 else 0)) }))
            rings?.let { o.put("r", it) }; o.put("d", JSONArray(eye.darts.map { mark(it) })); val m = eye.maybe; if (m != null) o.put("m", mark(m)) }
        pending.incrementAndGet(); side.execute { try { val b = Bitmap.createBitmap(px, w, hh, Bitmap.Config.ARGB_8888); val out = ByteArrayOutputStream(); b.compress(Bitmap.CompressFormat.JPEG, 70, out); b.recycle(); o.put("jpg", Base64.encodeToString(out.toByteArray(), Base64.NO_WRAP)); act.js("live", o); if (tv) act.tvLive(o.toString()) } catch (_: Throwable) {} finally { pending.decrementAndGet() } } }
    override fun state(s: String) { act.js("state", JSONObject().put("s", s)) }
    override fun dart(h: Hit, before: Flat, after: Flat) { val id = act.samples.add(before, after, h); act.js("dart", JSONObject().put("id", id).put("x", h.x.toDouble()).put("y", h.y.toDouble()).put("conf", h.conf.toDouble()).put("tx", h.tailX.toDouble()).put("ty", h.tailY.toDouble())) }
    override fun takeout(seen: Boolean) { act.js("takeout", JSONObject().put("seen", seen)) }
    override fun rings(r: FloatArray) { rings = JSONArray(r.map { (it * 10).roundToInt() / 10.0 }); act.js("rings", JSONObject().put("r", rings)) }
    @Volatile private var rings: JSONArray? = null
    override fun board(empty: Boolean) { act.js("board", JSONObject().put("empty", empty)) }
    override fun grid(h: DoubleArray, w: Int, hh: Int, score: Double) { if (!focused) { focused = true; act.runOnUiThread { focus(h, w, hh) } } }
}
