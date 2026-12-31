package de.louis.bullseye

import android.Manifest
import android.annotation.SuppressLint
import android.app.Presentation
import android.content.*
import android.content.pm.PackageManager
import android.content.res.Configuration
import android.graphics.*
import android.hardware.display.DisplayManager
import android.os.*
import android.provider.Settings
import android.speech.tts.TextToSpeech
import android.util.Base64
import android.util.Log
import android.view.*
import android.webkit.*
import androidx.activity.*
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.content.FileProvider
import androidx.core.view.*
import org.json.*
import java.io.*
import java.net.*
import java.util.*
import java.util.concurrent.*
import java.util.zip.*

class MainActivity : ComponentActivity() {
    lateinit var web: WebView; lateinit var cam: CamEngine; private lateinit var tts: TextToSpeech; private var ttsOk = false; private val waiting = ArrayList<Pair<String, Float>>()
    lateinit var voice: Voice; lateinit var tv: TvServer; lateinit var samples: Samples; private var pres: TvPresentation? = null; private var wantCam = false
    val prefs by lazy { getSharedPreferences("app", MODE_PRIVATE) }; val io: ExecutorService = Executors.newSingleThreadExecutor()
    private val askCam = registerForActivityResult(ActivityResultContracts.RequestPermission()) { if (it) cam.start() else { wantCam = false; js("toast", JSONObject().put("t", "Ohne Kamera-Erlaubnis kann ich nicht automatisch zählen.")) } }

    fun js(type: String, o: JSONObject?) { runOnUiThread { if (!isDestroyed) web.evaluateJavascript("window.onNative&&onNative(${JSONObject.quote(type)},${o ?: "null"})", null) } }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(b: Bundle?) {
        super.onCreate(b); enableEdgeToEdge(SystemBarStyle.dark(0), SystemBarStyle.dark(0)); window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON); volumeControlStream = android.media.AudioManager.STREAM_MUSIC
        samples = Samples(this); cam = CamEngine(this); tv = TvServer(assets); voice = Voice(this) { js("speech", JSONObject().put("on", it)) }; voice.warm((listOf(20, 19, 18, 17, 16, 15, 5, 1, 12, 7, 3, 14, 9, 11, 8, 10, 6, 13, 4, 2)).flatMap { listOf("$it", "Trippel $it", "Doppel $it") } + listOf("Bullsai", "Singel Bull", "Daneben"), prefs.getFloat("rate", 1.05f))
        tts = TextToSpeech(this) { s -> runOnUiThread { if (s == TextToSpeech.SUCCESS) { val r = tts.setLanguage(Locale.GERMANY); ttsOk = r >= 0; if (!ttsOk) js("toast", JSONObject().put("t", "Bitte in den Android-Einstellungen die deutsche Sprachausgabe laden.")); waiting.forEach { speak(it.first, false, it.second) }; waiting.clear() } } }
        web = WebView(this); web.setBackgroundColor(0xFF0B0708.toInt()); web.settings.apply { javaScriptEnabled = true; domStorageEnabled = true; mediaPlaybackRequiresUserGesture = false; textZoom = 100; allowContentAccess = false }
        web.addJavascriptInterface(Bridge(), "Native"); web.webChromeClient = object : WebChromeClient() { override fun onConsoleMessage(m: ConsoleMessage): Boolean { if (m.messageLevel() == ConsoleMessage.MessageLevel.ERROR) Log.e("Bullseye", m.message() + " " + m.lineNumber()); return true } }
        web.webViewClient = object : WebViewClient() { override fun shouldOverrideUrlLoading(v: WebView, r: WebResourceRequest) = true
            override fun onRenderProcessGone(v: WebView, d: RenderProcessGoneDetail): Boolean { recreate(); return true } }
        setContentView(web)
        ViewCompat.setOnApplyWindowInsetsListener(web) { v, i -> val s = i.getInsets(WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.displayCutout() or WindowInsetsCompat.Type.ime()); (v.layoutParams as ViewGroup.MarginLayoutParams).setMargins(s.left, s.top, s.right, s.bottom); v.requestLayout(); WindowInsetsCompat.CONSUMED }
        web.loadUrl("file:///android_asset/www/index.html")
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) { override fun handleOnBackPressed() { web.evaluateJavascript("window.onBack?onBack():false") { if (it != "true") moveTaskToBack(true) } } })
        val dm = getSystemService(DisplayManager::class.java); dm.registerDisplayListener(object : DisplayManager.DisplayListener { override fun onDisplayAdded(id: Int) = presentation(); override fun onDisplayRemoved(id: Int) = presentation(); override fun onDisplayChanged(id: Int) { if (id == display?.displayId) cam.rotate() } }, Handler(Looper.getMainLooper())); presentation()
    }
    private fun presentation() { val d = getSystemService(DisplayManager::class.java).getDisplays(DisplayManager.DISPLAY_CATEGORY_PRESENTATION).firstOrNull(); if (d == null) { pres?.dismiss(); pres = null } else if (pres?.display?.displayId != d.displayId) { pres?.dismiss(); pres = try { TvPresentation(this, d).also { it.show(); it.state(tv.state) } } catch (e: WindowManager.InvalidDisplayException) { null } } }
    override fun onConfigurationChanged(c: Configuration) { super.onConfigurationChanged(c); cam.rotate() }
    override fun onPause() { super.onPause(); web.evaluateJavascript("window.appPause&&appPause()", null) }
    override fun onResume() { super.onResume(); web.evaluateJavascript("window.appResume&&appResume()", null) }
    override fun onDestroy() { cam.stop(); tts.shutdown(); voice.close(); tv.stop(); pres?.dismiss(); super.onDestroy() }
    private fun speak(t: String, flush: Boolean, rate: Float) { if (!ttsOk) { if (waiting.size < 4) waiting += Pair(t, rate); return }; tts.setSpeechRate(rate); tts.speak(t, if (flush) TextToSpeech.QUEUE_FLUSH else TextToSpeech.QUEUE_ADD, null, "u") }

    fun tvWatching() = tv.watching || pres != null
    fun tvLive(j: String) { tv.live(j); if (pres != null) runOnUiThread { pres?.live(j) } }
    @Suppress("unused") inner class Bridge {
        @JavascriptInterface fun load(k: String): String = prefs.getString("s_$k", "") ?: ""
        @JavascriptInterface fun save(k: String, v: String) { prefs.edit().putString("s_$k", v).apply() }
        @JavascriptInterface fun info(): String = JSONObject().put("version", BuildConfig.VERSION_NAME).put("samples", samples.count()).toString()
        @JavascriptInterface fun say(t: String, flush: Boolean, rate: Float, mood: String, natural: Boolean) { if (natural && !voice.failed) { if (rate != prefs.getFloat("rate", 0f)) prefs.edit().putFloat("rate", rate).apply(); voice.say(t, flush, rate, mood) } else runOnUiThread { speak(t, flush, rate) } }
        @JavascriptInterface fun clips(j: String, flush: Boolean, rate: Float) { val a = org.json.JSONArray(j); voice.clips((0 until a.length()).map { val q = a.getJSONArray(it); Pair(q.getString(0), q.getString(1)) }, flush, rate) }
        @JavascriptInterface fun shelf(): String = JSONArray(voice.shelf("sprecher").toList()).toString()
        @JavascriptInterface fun clipsOf(d: String, j: String, flush: Boolean, rate: Float) { val a = org.json.JSONArray(j); voice.clips((0 until a.length()).map { val q = a.getJSONArray(it); Pair(q.getString(0), q.getString(1)) }, flush, rate, d) }
        @JavascriptInterface fun shutUp() = runOnUiThread { waiting.clear(); tts.stop(); voice.stop() }
        @JavascriptInterface fun camStart() = runOnUiThread { wantCam = true; if (checkSelfPermission(Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) cam.start() else askCam.launch(Manifest.permission.CAMERA) }
        @JavascriptInterface fun camStop() = runOnUiThread { wantCam = false; cam.stop() }
        @JavascriptInterface fun view(on: Boolean) { cam.live = on }
        @JavascriptInterface fun zoom(z: Float) = runOnUiThread { cam.zoom(z) }
        @JavascriptInterface fun auto() { cam.search() }
        @JavascriptInterface fun twist(k: Int) { cam.twist(k) }
        @JavascriptInterface fun setCalib(s: String) { val a = JSONArray(s); cam.manual(DoubleArray(9) { a.getDouble(it) }) }
        @JavascriptInterface fun expect(on: Boolean, n: Int) { cam.expect(on, n) }
        @JavascriptInterface fun rearm() { cam.rearm() }
        @JavascriptInterface fun photo(id: Int): String = samples.photo(id)?.let { JSONObject().put("jpg", it).put("mm", 480).toString() } ?: "null"
        @JavascriptInterface fun fix(id: Int, x: Double, y: Double) { samples.fix(id, x, y) }
        @JavascriptInterface fun fixField(id: Int, f: String) { samples.field(id, f) }
        @JavascriptInterface fun exportSamples() { io.execute { share() } }
        @JavascriptInterface fun tv(s: String) { tv.state = s; runOnUiThread { pres?.state(s) } }
        @JavascriptInterface fun tvStart(): String { tv.start(); val ip = TvServer.ip(); return JSONObject().put("url", if (ip == null || tv.port == 0) "" else "http://$ip:${tv.port}").toString() }
        @JavascriptInterface fun cast() = runOnUiThread { for (i in listOf(Intent("com.samsung.wfd.LAUNCH_WFD_PICKER_DLG"), Intent("android.settings.CAST_SETTINGS"), Intent(Settings.ACTION_WIRELESS_SETTINGS))) try { startActivity(i); return@runOnUiThread } catch (_: Exception) { } }
        @JavascriptInterface fun update(manual: Boolean) { io.execute { Updater.check(this@MainActivity, manual) } }
        @JavascriptInterface fun install() { io.execute { Updater.install(this@MainActivity) } }
    }
    private fun share() { try { js("toast", JSONObject().put("t", "Bilder werden gepackt, bitte kurz warten.")); File(cacheDir, "dart-trainingsbilder.zip").delete(); val f = samples.zip(File(cacheDir, "teilen").apply { mkdirs() }); val u = FileProvider.getUriForFile(this, "de.louis.bullseye.files", f); val i = Intent(Intent.ACTION_SEND).setType("application/zip").putExtra(Intent.EXTRA_STREAM, u).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION); i.clipData = ClipData.newRawUri("", u); runOnUiThread { startActivity(Intent.createChooser(i, "Trainingsbilder teilen")) } } catch (e: Exception) { js("toast", JSONObject().put("t", "Teilen hat nicht geklappt.")) } }
}

class TvPresentation(c: Context, d: Display) : Presentation(c, d) {
    private lateinit var w: WebView; private var s = ""; private var ready = false
    @SuppressLint("SetJavaScriptEnabled") override fun onCreate(b: Bundle?) { super.onCreate(b); w = WebView(context); w.settings.javaScriptEnabled = true; w.setBackgroundColor(0xFF0B0708.toInt()); w.webViewClient = object : WebViewClient() { override fun onPageFinished(v: WebView, u: String) { ready = true; state(s) } }; setContentView(w); w.loadUrl("file:///android_asset/www/tv.html") }
    fun live(x: String) { if (ready) w.evaluateJavascript("tvLive($x)", null) }
    fun state(x: String) { s = x; if (ready) w.evaluateJavascript("tvState(${JSONObject.quote(x)})", null) }
}

/** Small read-only web server for the TV browser in the home network. */
class TvServer(private val am: android.content.res.AssetManager) {
    @Volatile var state = ""; @Volatile private var liveJson = ByteArray(0); @Volatile private var liveNo = 0; @Volatile private var liveAt = 0L; @Volatile private var asked = 0L; private val lock = Object()
    /** is a TV showing the camera right now? */
    val watching get() = android.os.SystemClock.elapsedRealtime() - asked < 4000
    fun live(j: String) { liveJson = j.toByteArray(); liveAt = android.os.SystemClock.elapsedRealtime(); synchronized(lock) { liveNo++; lock.notifyAll() } }
    /** waits for the next picture, so the TV always gets the newest one without asking twice */
    private fun next(): ByteArray { asked = android.os.SystemClock.elapsedRealtime(); synchronized(lock) { val n = liveNo; if (liveNo == n) lock.wait(1200) }; return if (android.os.SystemClock.elapsedRealtime() - liveAt < 1500) liveJson else ByteArray(0) }
    @Volatile var port = 0; private var sock: ServerSocket? = null; private val pool = ThreadPoolExecutor(0, 12, 20, TimeUnit.SECONDS, SynchronousQueue(), ThreadPoolExecutor.DiscardPolicy())
    private val ok = mapOf("" to "tv.html", "tv.html" to "tv.html", "game.js" to "game.js", "board.js" to "board.js", "style.css" to "style.css", "wood-wall.webp" to "wood-wall.webp", "wood-dark.webp" to "wood-dark.webp", "wood-plank.webp" to "wood-plank.webp", "bc600.woff2" to "bc600.woff2", "bc800.woff2" to "bc800.woff2", "b500.woff2" to "b500.woff2", "b700.woff2" to "b700.woff2")
    @Synchronized fun start() { if (sock != null) return; for (p in 8080..8085) try { val s = ServerSocket(p); sock = s; port = p; Thread { while (!s.isClosed) try { val c = s.accept(); pool.execute { serve(c) } } catch (_: IOException) { } }.apply { isDaemon = true }.start(); return } catch (_: IOException) { } }
    private fun serve(c: Socket) { c.use { try { c.soTimeout = 4000; val r = c.getInputStream().bufferedReader(); val l = r.readLine() ?: return; if (l.length > 2000) return; val path = l.split(" ").getOrElse(1) { "/" }.substringBefore('?').trimStart('/'); while (true) { val h = r.readLine() ?: break; if (h.isEmpty()) break }
        val f = ok[path]; val body = if (path == "state") state.toByteArray() else if (path == "live") next() else if (f != null) am.open("www/$f").use { it.readBytes() } else null
        val type = when { path == "state" || path == "live" -> "application/json"; f == null -> "text/plain"; f.endsWith("html") -> "text/html"; f.endsWith("js") -> "text/javascript"; f.endsWith("css") -> "text/css"; f.endsWith("webp") -> "image/webp"; else -> "font/woff2" }
        val o = c.getOutputStream(); o.write("HTTP/1.1 ${if (body == null) "404 Not Found" else "200 OK"}\r\nContent-Type: $type; charset=utf-8\r\nContent-Length: ${body?.size ?: 0}\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n".toByteArray()); if (body != null) o.write(body); o.flush() } catch (_: IOException) { } } }
    fun stop() { sock?.close(); sock = null; port = 0 }
    companion object { fun ip(): String? { val l = NetworkInterface.getNetworkInterfaces()?.toList().orEmpty().filter { it.isUp && !it.isLoopback }.sortedBy { if (it.name.startsWith("wlan")) 0 else if (it.name.startsWith("ap") || it.name.startsWith("swlan") || it.name.startsWith("eth")) 1 else 9 }; return l.filter { !it.name.startsWith("rmnet") && !it.name.startsWith("tun") }.flatMap { it.inetAddresses.toList() }.firstOrNull { it is Inet4Address && it.isSiteLocalAddress }?.hostAddress } }
}

/** Keeps pictures of recognised darts, so corrections can be used for training later. */
class Samples(private val c: Context) {
    private class E(val b: Flat, val a: Flat, var x: Double, var y: Double, val conf: Float, var fixed: Boolean = false, var skip: Boolean = false, val tx: Float = 0f, val ty: Float = 0f, var field: String = ""); private val m = LinkedHashMap<Int, E>(); private var next = (System.currentTimeMillis() / 1000 % 100000000).toInt() * 10; private val ex = Executors.newSingleThreadExecutor(); private val dir = File(c.filesDir, "samples").apply { mkdirs() }
    @Synchronized fun add(b: Flat, a: Flat, h: Hit): Int { val id = ++next; m[id] = E(b, a, h.x.toDouble(), h.y.toDouble(), h.conf, tx = h.tailX, ty = h.tailY); while (m.size > 5) { val k = m.keys.first(); val e = m.remove(k)!!; if (!e.skip) ex.execute { store(k, e) } }; return id }
    @Synchronized fun fix(id: Int, x: Double, y: Double) { m[id]?.let { if (x > 999) it.skip = true else { it.x = x; it.y = y; it.fixed = true; it.skip = false } } }
    /** only the field was corrected, the place found by the app stays in the file */
    @Synchronized fun field(id: Int, f: String) { m[id]?.let { it.field = f; it.fixed = true; it.skip = false } }
    @Synchronized fun photo(id: Int): String? = m[id]?.let { Base64.encodeToString(jpg(it.a, 88), Base64.NO_WRAP) }
    private fun jpg(f: Flat, q: Int): ByteArray { val p = IntArray(f.n * f.n) { (255 shl 24) or ((f.rgb[3 * it].toInt() and 255) shl 16) or ((f.rgb[3 * it + 1].toInt() and 255) shl 8) or (f.rgb[3 * it + 2].toInt() and 255) }; val o = ByteArrayOutputStream(); val b = Bitmap.createBitmap(p, f.n, f.n, Bitmap.Config.ARGB_8888); b.compress(Bitmap.CompressFormat.JPEG, q, o); b.recycle(); return o.toByteArray() }
    private fun store(id: Int, e: E) { try { if (count() >= 800) { dir.listFiles { f -> f.name.endsWith(".json") && !f.readText().contains("true") }?.minByOrNull { it.lastModified() }?.let { o -> val n = o.name.removeSuffix(".json"); listOf("$n.json", "${n}_a.jpg", "${n}_b.jpg").forEach { File(dir, it).delete() } } ?: return }
        File(dir, "${id}_b.jpg").writeBytes(jpg(e.b, 90)); File(dir, "${id}_a.jpg").writeBytes(jpg(e.a, 90)); File(dir, "$id.json").writeText(JSONObject().put("x", e.x).put("y", e.y).put("conf", e.conf.toDouble()).put("fixed", e.fixed).put("field", e.field).put("tx", e.tx.toDouble()).put("ty", e.ty.toDouble()).put("v", BuildConfig.VERSION_NAME).put("mm", .5).toString()) } catch (_: IOException) { } }
    fun count() = dir.list { _, n -> n.endsWith(".json") }?.size ?: 0
    /** complete throws only, corrected ones first; finished under a temporary name so that nobody can read half a file */
    fun zip(to: File): File { to.listFiles()?.forEach { it.delete() }; val f = File(to, "dart-trainingsbilder.zip"); val part = File(to, "teil.tmp"); val all = dir.listFiles { x -> x.name.endsWith(".json") }.orEmpty().map { it.name.removeSuffix(".json") }.filter { File(dir, "${it}_a.jpg").exists() && File(dir, "${it}_b.jpg").exists() }.sortedByDescending { it }.let { l -> l.sortedBy { if (File(dir, "$it.json").readText().contains("true")) 0 else 1 } }
        ZipOutputStream(part.outputStream().buffered()).use { z -> z.setLevel(0); var sum = 0L; for (k in all) { val fs = listOf("$k.json", "${k}_a.jpg", "${k}_b.jpg").map { File(dir, it) }; sum += fs.sumOf { it.length() }; if (sum > 95_000_000L) break; for (x in fs) { z.putNextEntry(ZipEntry(x.name)); x.inputStream().use { i -> i.copyTo(z) }; z.closeEntry() } } }; part.renameTo(f); return f }
}
