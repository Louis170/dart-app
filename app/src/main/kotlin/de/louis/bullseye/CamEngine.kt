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
    private val a = e.createSession(c.assets.open("coarse.onnx").use { it.readBytes() }, o); private val b = e.createSession(c.assets.open("fine.onnx").use { it.readBytes() }, o)
    private fun run(s: OrtSession, x: FloatArray, n: Long): FloatArray = OnnxTensor.createTensor(e, FloatBuffer.wrap(x), longArrayOf(1, 6, n, n)).use { t -> s.run(mapOf("x" to t)).use { r -> val f = (r[0] as OnnxTensor).floatBuffer; FloatArray(f.remaining()).also { f.get(it) } } }
    override fun coarse(x: FloatArray) = run(a, x, 256); override fun fine(x: FloatArray) = run(b, x, 96)
}

class CamEngine(private val act: MainActivity) : Watcher.Listener {
    private val ex = Executors.newSingleThreadExecutor(); private val finder = BoardFinder(); private val watch by lazy { Watcher(DartNet(OrtBrain(act)), this) }
    @Volatile var live = false; private var cam: Camera? = null; private var prov: ProcessCameraProvider? = null; private var ana: ImageAnalysis? = null; private var z = 1f
    private var hn: DoubleArray? = null; private var good = 0.0; private var verify = true; private var search = false; private var on = false; private var buf = ByteArray(0); private var lastLive = 0L; private var lastCheck = 0L; private var bad = 0; private var dim = 0
    init { val s = act.prefs.getString("calib", null); if (s != null) try { val a = JSONArray(s); hn = DoubleArray(9) { a.getDouble(it) } } catch (_: JSONException) { } }

    fun start() { if (on) return; on = true; val f = ProcessCameraProvider.getInstance(act); f.addListener({ try { if (!on) return@addListener; val p = f.get(); prov = p; p.unbindAll()
        val sel = ResolutionSelector.Builder().setAspectRatioStrategy(AspectRatioStrategy.RATIO_16_9_FALLBACK_AUTO_STRATEGY).setResolutionStrategy(ResolutionStrategy(Size(1920, 1080), ResolutionStrategy.FALLBACK_RULE_CLOSEST_HIGHER_THEN_LOWER)).build()
        val a = ImageAnalysis.Builder().setResolutionSelector(sel).setOutputImageFormat(ImageAnalysis.OUTPUT_IMAGE_FORMAT_RGBA_8888).setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST).setTargetRotation(act.display?.rotation ?: 0).build()
        ex.execute { verify = true; watch.reset() }; a.setAnalyzer(ex) { i -> i.use { try { frame(it) } catch (e: Exception) { Log.e("Bullseye", "frame", e) } } }; ana = a; cam = p.bindToLifecycle(act, CameraSelector.DEFAULT_BACK_CAMERA, a); cam?.cameraControl?.setZoomRatio(z); android.os.Handler(act.mainLooper).postDelayed({ focus() }, 1500)
    } catch (e: Exception) { Log.e("Bullseye", "cam", e); on = false; act.js("toast", JSONObject().put("t", "Die Kamera lässt sich gerade nicht öffnen.")) } }, act.mainExecutor) }
    fun stop() { on = false; prov?.unbindAll(); cam = null; ana = null }
    fun rotate() { val r = act.display?.rotation ?: 0; ana?.let { if (it.targetRotation != r) { it.targetRotation = r; ex.execute { verify = true; watch.reset() } } } }
    fun zoom(v: Float) { z = v; cam?.let { c -> c.cameraControl.setZoomRatio(v.coerceIn(c.cameraInfo.zoomState.value?.minZoomRatio ?: 1f, c.cameraInfo.zoomState.value?.maxZoomRatio ?: 1f)) } }
    /** sharp and evenly lit on the board, then hold it */
    private fun focus() { val c = cam ?: return; val h = hn; val q = if (h != null) Geo.map(h, 0.0, 0.0) else doubleArrayOf(.5, .5); val deg = act.display?.rotation ?: 0
        // convert upright picture position into sensor direction used by the metering factory
        val f = ana?.let { SurfaceOrientedMeteringPointFactory(1f, 1f, it) } ?: return; if (q[0] !in 0.0..1.0 || q[1] !in 0.0..1.0) return
        val rot = c.cameraInfo.getSensorRotationDegrees(deg); val (x, y) = when (rot) { 90 -> kotlin.Pair(q[1], 1 - q[0]); 180 -> kotlin.Pair(1 - q[0], 1 - q[1]); 270 -> kotlin.Pair(1 - q[1], q[0]); else -> kotlin.Pair(q[0], q[1]) }
        try { c.cameraControl.startFocusAndMetering(FocusMeteringAction.Builder(f.createPoint(x.toFloat(), y.toFloat(), .25f), FocusMeteringAction.FLAG_AF or FocusMeteringAction.FLAG_AE).disableAutoCancel().build()) } catch (_: Exception) { } }
    fun search() { ex.execute { search = true } }
    fun manual(h: DoubleArray) { ex.execute { hn = h; good = 0.0; keep(); watch.reset(); verify = false; bad = 0; lastCheck = SystemClock.elapsedRealtime() + 600000 } }
    fun expect(b: Boolean, n: Int) { ex.execute { watch.expect = b; watch.count = n } }
    fun rearm() { ex.execute { watch.rearm() } }
    private fun keep() { hn?.let { act.prefs.edit().putString("calib", JSONArray(it.toList()).toString()).apply() } }
    private fun tell(score: Double) { act.js("calib", hn?.let { JSONObject().put("H", JSONArray(it.toList())).put("score", score) }) }

    @SuppressLint("UnsafeOptInUsageError") private fun frame(p: ImageProxy) {
        val pl = p.planes[0]; val n = pl.buffer.remaining(); if (buf.size < n + 8) buf = ByteArray(n + 8); pl.buffer.get(buf, 0, n); val im = Img.of(buf, p.width, p.height, pl.pixelStride, pl.rowStride, p.imageInfo.rotationDegrees); val t = SystemClock.elapsedRealtime()
        if (im.w != dim) { dim = im.w; watch.reset() }
        if (search) { search = false; val r = finder.find(im); if (r != null) set(im, r) else { act.js("calib", null); hn = null }; watch.reset(); act.runOnUiThread { focus() } }
        val h0 = hn
        if (verify && h0 != null) { verify = false; val r = finder.polish(im, Geo.denorm(h0, im.w, im.h)); if (r.score > .75) set(im, r) else { val g = finder.find(im); if (g != null && g.score > r.score && g.score > .6) set(im, g) else if (r.score < .35) { state("lost"); bad = 3 } else good = r.score }; watch.reset(); lastCheck = t }
        if (live) { if (t - lastLive > 180) { lastLive = t; show(im) }; return }
        val h = hn ?: return
        if (t - lastCheck > (if (bad > 0) 2500 else 6000) && watch.boardEmpty) { lastCheck = t; val r = finder.polish(im, Geo.denorm(h, im.w, im.h), false)
            if (r.score > .7) { val mv = shift(Geo.denorm(h, im.w, im.h), r.h); bad = 0; if (mv > im.w / 700.0) { set(im, r); watch.reset() } }
            else if (good > .7 && r.score < good * .7) { bad++; if (bad >= 3) { val g = finder.find(im); if (g != null && g.score > .7) { set(im, g); bad = 0; watch.reset() } else if (bad == 3) state("moved") } } }
        if (bad >= 3) return
        watch.h = Geo.denorm(h, im.w, im.h); watch.frame(im, t)
    }
    private fun shift(a: DoubleArray, b: DoubleArray) = Geo.CAL.maxOf { val p = Geo.map(a, it[0], it[1]); val q = Geo.map(b, it[0], it[1]); hypot(p[0] - q[0], p[1] - q[1]) }
    private fun set(im: Img, r: BoardFinder.Result) { hn = Geo.norm(r.h, im.w, im.h); good = r.score; keep(); tell(r.score) }
    private fun show(im: Img) { val s = 960.0 / max(im.w, im.h); val w = (im.w * s).toInt(); val h = (im.h * s).toInt(); val px = IntArray(w * h); for (y in 0 until h) { val v = (y / s).toInt(); for (x in 0 until w) { val u = (x / s).toInt(); px[y * w + x] = (255 shl 24) or (im.ch(u, v, 0) shl 16) or (im.ch(u, v, 1) shl 8) or im.ch(u, v, 2) } }
        val b = Bitmap.createBitmap(px, w, h, Bitmap.Config.ARGB_8888); val o = ByteArrayOutputStream(); b.compress(Bitmap.CompressFormat.JPEG, 72, o); b.recycle(); act.js("frame", JSONObject().put("jpg", Base64.encodeToString(o.toByteArray(), Base64.NO_WRAP))) }
    override fun state(s: String) { act.js("state", JSONObject().put("s", s)) }
    override fun dart(h: Hit, before: Flat, after: Flat) { val id = act.samples.add(before, after, h); act.js("dart", JSONObject().put("id", id).put("x", h.x.toDouble()).put("y", h.y.toDouble()).put("conf", h.conf.toDouble()).put("tx", h.tailX.toDouble()).put("ty", h.tailY.toDouble())) }
    override fun takeout() { act.js("takeout", JSONObject()) }
}
