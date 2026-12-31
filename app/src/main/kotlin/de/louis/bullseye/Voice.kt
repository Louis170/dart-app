package de.louis.bullseye

import android.content.Context
import android.media.*
import android.util.Log
import com.k2fsa.sherpa.onnx.*
import java.io.File
import java.util.concurrent.*
import java.util.concurrent.atomic.AtomicInteger
import kotlin.math.*

/** Natural German voice (Thorsten, CC0), runs completely on the phone. Finished sentences are kept, so repeated calls come without delay. */
/** cut = sample where the words end; what follows is only the echo of the hall, the next clip starts over it */
class Snd(val a: ShortArray, val cut: Int)
class Voice(private val c: Context, private val speaking: (Boolean) -> Unit) {
    private class Job(val text: String, val sid: Int, val rate: Float, val gen: Int, val warm: Boolean, val clip: String? = null, val hall: Boolean = false)
    private val make = PriorityBlockingQueue<Pair<Long, Job>>(32, compareBy { it.first }); private val play = LinkedBlockingQueue<Pair<Job, Snd>>(); private val gen = AtomicInteger(); private var n = 0L; @Volatile var ready = false; @Volatile var failed = false; @Volatile private var off = false; private var sr = 22050; private val mem = object : LinkedHashMap<String, Snd>(64, .75f, true) { override fun removeEldestEntry(e: MutableMap.MutableEntry<String, Snd>?) = size > 260 }; @Volatile private var track: AudioTrack? = null
    init { Thread({ synth() }, "voice").apply { priority = Thread.NORM_PRIORITY + 1; isDaemon = true }.start(); Thread({ output() }, "voice-out").apply { priority = Thread.MAX_PRIORITY; isDaemon = true }.start() }
    fun say(t: String, flush: Boolean, rate: Float, mood: String) { if (flush) stop(); val hall = mood == "stadion"; val sid = when (mood) { "amused", "stadion" -> 0; "surprised" -> 6; else -> 4 }; for (s in split(t)) make.add(Pair(++n, Job(s, sid, rate, gen.get(), false, null, hall))) }
    /** announcer: prepared clips; whatever has no clip (names) is spoken by the normal voice with the same hall sound */
    fun clips(ps: List<kotlin.Pair<String, String>>, flush: Boolean, rate: Float, dir: String = "stadion") { if (flush) stop(); for ((k, t) in ps) { if (k in shelf(dir)) make.add(Pair(++n, Job(t, if (dir == "stadion") 0 else 4, rate, gen.get(), false, "$dir/$k"))) else for (s in split(t)) make.add(Pair(++n, Job(s, if (dir == "stadion") 0 else 4, rate, gen.get(), false, null, dir == "stadion"))) } }
    private val shelves = java.util.concurrent.ConcurrentHashMap<String, Set<String>>()
    fun shelf(d: String): Set<String> = shelves.getOrPut(d) { try { (c.assets.list(d) ?: arrayOf()).filter { it.endsWith(".ogg") }.map { it.removeSuffix(".ogg") }.toSet() } catch (_: Exception) { setOf() } }
    private val ends: Map<String, Double> = try { val j = org.json.JSONObject(c.assets.open("stadion/index.json").use { it.readBytes().decodeToString() }); j.keys().asSequence().associate { "stadion/$it" to j.getJSONObject(it).getDouble("speech") } } catch (_: Exception) { mapOf() }
    private fun load(k: String): ShortArray { val x = MediaExtractor(); c.assets.openFd("$k.ogg").use { x.setDataSource(it.fileDescriptor, it.startOffset, it.length) }; val f = x.getTrackFormat(0); x.selectTrack(0); val d = MediaCodec.createDecoderByType(f.getString(MediaFormat.KEY_MIME)!!); val o = java.io.ByteArrayOutputStream(); var rate = f.getInteger(MediaFormat.KEY_SAMPLE_RATE); var ch = f.getInteger(MediaFormat.KEY_CHANNEL_COUNT)
        try { d.configure(f, null, null, 0); d.start(); val i = MediaCodec.BufferInfo(); var end = false; var idle = 0; while (idle < 300) { if (!end) { val q = d.dequeueInputBuffer(5000); if (q >= 0) { val m = x.readSampleData(d.getInputBuffer(q)!!, 0); if (m < 0) { d.queueInputBuffer(q, 0, 0, 0, MediaCodec.BUFFER_FLAG_END_OF_STREAM); end = true } else { d.queueInputBuffer(q, 0, m, x.sampleTime, 0); x.advance() } } }
            val w = d.dequeueOutputBuffer(i, 5000); if (w >= 0) { idle = 0; val b = d.getOutputBuffer(w)!!; val a = ByteArray(i.size); b.position(i.offset); b.get(a); o.write(a); d.releaseOutputBuffer(w, false); if (i.flags and MediaCodec.BUFFER_FLAG_END_OF_STREAM != 0) break } else { idle++; if (w == MediaCodec.INFO_OUTPUT_FORMAT_CHANGED) { rate = d.outputFormat.getInteger(MediaFormat.KEY_SAMPLE_RATE); ch = d.outputFormat.getInteger(MediaFormat.KEY_CHANNEL_COUNT) } } } } finally { d.release(); x.release() }
        val z = java.nio.ByteBuffer.wrap(o.toByteArray()).order(java.nio.ByteOrder.nativeOrder()).asShortBuffer(); val m = z.remaining() / ch; if (rate == sr && ch == 1) return ShortArray(m).also { z.get(it) }; val g = rate.toDouble() / sr; return ShortArray((m / g).toInt()) { q -> val u = q * g; val a = u.toInt(); val e = min(m - 1, a + 1); val v = u - a; (z.get(a * ch) * (1 - v) + z.get(e * ch) * v).toInt().toShort() } }
    fun warm(ts: List<String>, rate: Float) { for (t in ts) make.add(Pair(Long.MAX_VALUE / 2 + ++n, Job(t, 4, rate, 0, true))) }
    fun stop() { gen.incrementAndGet(); make.removeIf { !it.second.warm }; play.clear(); try { track?.pause(); track?.flush() } catch (_: IllegalStateException) { } }
    fun close() { off = true; stop() }
    private fun split(t: String) = t.split(Regex("(?<=[.!?])\\s+")).map { it.trim() }.filter { it.isNotEmpty() }
    private fun key(j: Job) = if (j.clip != null) "@${j.clip}" else "${if (j.hall) "h" else ""}${j.sid}|${(j.rate * 20).roundToInt()}|${j.text}"
    private fun copyData(): String { val d = File(c.filesDir, "espeak-ng-data"); val mark = File(d, ".v1"); if (!mark.exists()) { fun cp(p: String, o: File) { val l = c.assets.list(p) ?: arrayOf(); if (l.isEmpty()) { o.parentFile?.mkdirs(); c.assets.open(p).use { i -> o.outputStream().use { i.copyTo(it) } } } else l.forEach { cp("$p/$it", File(o, it)) } }; cp("voice/espeak-ng-data", d); mark.createNewFile() }; return d.path }
    private fun synth() { val tts = try { OfflineTts(c.assets, OfflineTtsConfig(model = OfflineTtsModelConfig(vits = OfflineTtsVitsModelConfig(model = "voice/voice.onnx", tokens = "voice/tokens.txt", dataDir = copyData(), noiseScale = .6f, noiseScaleW = .7f, lengthScale = 1f), numThreads = 4), maxNumSentences = 1)) } catch (e: Throwable) { Log.e("Bullseye", "voice", e); failed = true; null }
        if (tts != null) sr = tts.sampleRate(); ready = true; Log.i("Bullseye", "voice ready $sr Hz")
        while (!off) { val j = make.take().second; if (!j.warm && j.gen != gen.get()) continue; val k = key(j); var a = synchronized(mem) { mem[k] }
            if (a == null) { val t0 = System.nanoTime(); try { val ready = if (j.clip != null) try { load(j.clip).let { Snd(it, min(it.size, (((ends[j.clip] ?: 99.0) + .03) * sr).toInt())) } } catch (e: Exception) { Log.e("Bullseye", "clip ${j.clip}", e); null } else null
                a = if (ready != null && ready.a.size > 500) ready else { if (tts == null) continue; val v = tts.generate(j.text, j.sid, j.rate).samples; if (j.hall || j.clip?.startsWith("stadion") == true) Hall(sr).run(v) else polish(v).let { Snd(it + ShortArray(sr / 9), it.size + sr / 9) } } } catch (e: Throwable) { Log.e("Bullseye", "say", e); continue }; synchronized(mem) { mem[k] = a }; if (!j.warm) Log.i("Bullseye", "said ${if (j.clip != null) "clip ${j.clip}" else j.text} in ${(System.nanoTime() - t0) / 1000000} ms, ${a.a.size} samples") }
            if (!j.warm && j.gen == gen.get()) play.add(Pair(j, a)) }
        tts?.release() }
    /** same loudness for every sentence, no clicks at the ends */
    private fun polish(x: FloatArray): ShortArray { var a = 0; var b = x.size - 1; while (a < b && abs(x[a]) < .008f) a++; while (b > a && abs(x[b]) < .008f) b--; a = max(0, a - 300); b = min(x.size - 1, b + 900); val m = b - a + 1; if (m < 2) return ShortArray(0); val w = 440; var top = 1e-4; var i = a; while (i + w <= b) { var s = 0.0; for (q in i until i + w) s += x[q] * x[q]; top = max(top, sqrt(s / w)); i += w }
        val g = (.30 / top).coerceIn(.5, 7.0); return ShortArray(m) { q -> val e = min(1.0, min(q / 120.0, (m - 1 - q) / 400.0)); (tanh(x[a + q] * g * 1.05) * e * 30500).toInt().toShort() } }
    private fun track() = track ?: AudioTrack.Builder().setAudioAttributes(AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_GAME).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build()).setAudioFormat(AudioFormat.Builder().setEncoding(AudioFormat.ENCODING_PCM_16BIT).setSampleRate(sr).setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build()).setTransferMode(AudioTrack.MODE_STREAM).setBufferSizeInBytes(max(8192, AudioTrack.getMinBufferSize(sr, AudioFormat.CHANNEL_OUT_MONO, AudioFormat.ENCODING_PCM_16BIT))).build().also { track = it }
    private fun output() { var talk = false; var rest = ShortArray(0); var at = 0; var rg = 0; val o = ShortArray(512)
        // plays n samples: new sound plus what is still ringing from the last one
        fun put(a: ShortArray, from: Int, n: Int): Boolean { for (i in 0 until n) { var v = if (from + i < a.size) a[from + i].toInt() else 0; if (at < rest.size) v += rest[at++]; o[i] = v.coerceIn(-32768, 32767).toShort() }; val t = track(); if (t.playState != AudioTrack.PLAYSTATE_PLAYING) t.play(); return t.write(o, 0, n) > 0 }
        while (!off) try { if (rg != gen.get()) { rest = ShortArray(0); at = 0; rg = gen.get() }
            val ring = at < rest.size; val p = if (ring) play.poll() else if (talk) play.poll(260, TimeUnit.MILLISECONDS) else play.take()
            if (p == null) { if (ring) put(o, o.size, min(o.size, rest.size - at)) else { talk = false; speaking(false) }; continue }
            val (j, s) = p; if (j.gen != gen.get() || s.a.isEmpty()) continue; if (rg != j.gen) { rest = ShortArray(0); at = 0; rg = j.gen }; if (!talk) { talk = true; speaking(true) }
            var i = 0; while (i < s.cut && j.gen == gen.get()) { val n = min(o.size, s.cut - i); if (!put(s.a, i, n)) break; i += n }
            if (j.gen == gen.get()) { val m = max(s.a.size - s.cut, rest.size - at); val q = ShortArray(max(0, m)); for (k in q.indices) q[k] = ((if (s.cut + k < s.a.size) s.a[s.cut + k].toInt() else 0) + (if (at + k < rest.size) rest[at + k].toInt() else 0)).coerceIn(-32768, 32767).toShort(); rest = q; at = 0 }
        } catch (e: InterruptedException) { return } catch (e: Exception) { Log.e("Bullseye", "play", e); try { track?.release() } catch (_: Exception) { }; track = null; rest = ShortArray(0) } }
}

/** Loudspeakers and echo of a big arena, same chain as the prepared announcer clips. */
class Hall(private val sr: Int) {
    private fun biq(x: DoubleArray, b0: Double, b1: Double, b2: Double, a0: Double, a1: Double, a2: Double): DoubleArray { val y = DoubleArray(x.size); var x1 = 0.0; var x2 = 0.0; var y1 = 0.0; var y2 = 0.0; for (i in x.indices) { val v = (b0 * x[i] + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2) / a0; x2 = x1; x1 = x[i]; y2 = y1; y1 = v; y[i] = v }; return y }
    private fun hp(x: DoubleArray, f: Double): DoubleArray { val w = 2 * PI * f / sr; val c = cos(w); val a = sin(w) / 1.414; return biq(x, (1 + c) / 2, -(1 + c), (1 + c) / 2, 1 + a, -2 * c, 1 - a) }
    private fun lp(x: DoubleArray, f: Double): DoubleArray { val w = 2 * PI * f / sr; val c = cos(w); val a = sin(w) / 1.414; return biq(x, (1 - c) / 2, 1 - c, (1 - c) / 2, 1 + a, -2 * c, 1 - a) }
    private fun pk(x: DoubleArray, f: Double, g: Double, q: Double): DoubleArray { val w = 2 * PI * f / sr; val c = cos(w); val a = sin(w) / (2 * q); val k = 10.0.pow(g / 40); return biq(x, 1 + a * k, -2 * c, 1 - a * k, 1 + a / k, -2 * c, 1 - a / k) }
    private fun norm(x: DoubleArray, t: Double): DoubleArray { val m = x.maxOf { abs(it) } + 1e-9; return DoubleArray(x.size) { x[it] * t / m } }
    private fun rms(x: DoubleArray, n: Int): Double { var s = 0.0; for (i in 0 until n) s += x[i] * x[i]; return sqrt(s / n) + 1e-9 }
    fun run(raw: FloatArray): Snd { val top = raw.maxOf { abs(it) }; var a = raw.indexOfFirst { abs(it) > top * .03f }; var b = raw.indexOfLast { abs(it) > top * .03f }; if (top < 1e-4 || a < 0) return Snd(ShortArray(0), 0); a = max(0, a - sr / 80); b = min(raw.size - 1, b + sr / 20); val n = b - a + 1
        var x = norm(DoubleArray(n) { raw[a + it].toDouble() * min(1.0, min(it / (sr * .004), (n - 1 - it) / (sr * .03))) }, .9); x = norm(pk(pk(pk(hp(x, 90.0), 160.0, 2.5, 1.0), 420.0, -2.0, 1.0), 3000.0, 4.0, .9), .9)
        val ka = exp(-1 / (sr * .004)); val kr = exp(-1 / (sr * .09)); var e = 0.0; for (i in x.indices) { val v = abs(x[i]); e = if (v > e) ka * e + (1 - ka) * v else kr * e + (1 - kr) * v; val d = 20 * log10(e + 1e-6) + 20; if (d > 0) x[i] *= 10.0.pow(-d * .75 / 20) }
        x = norm(x, 1.0); for (i in x.indices) x[i] = tanh(1.6 * x[i]) / tanh(1.6); val m = n + (sr * 1.1).toInt(); val v = x.copyOf(m)
        val s95 = (sr * .095).toInt(); val sl = lp(hp(v, 400.0), 3500.0); val pre = (sr * .028).toInt(); var w = DoubleArray(m)
        for (D0 in intArrayOf(1213, 1361, 1489, 1601, 1733, 1867)) { val D = D0 * sr / 22050; val g = 10.0.pow(-3.0 * D / sr / 1.5); val y = DoubleArray(m); var l = 0.0; for (i in 0 until m) { if (i >= D) l = .65 * y[i - D] + .35 * l; y[i] = (if (i >= pre) v[i - pre] else 0.0) + g * l; w[i] += y[i] } }
        for (D0 in intArrayOf(441, 163, 61)) { val D = D0 * sr / 22050; val y = DoubleArray(m); for (i in 0 until m) y[i] = -.5 * w[i] + (if (i >= D) w[i - D] + .5 * y[i - D] else 0.0); w = y }
        w = lp(hp(w, 350.0), 5200.0); val f = rms(v, n) / rms(w, n); val o = DoubleArray(m) { .8 * v[it] + .2 * f * w[it] + (if (it >= s95) .224 * sl[it - s95] else 0.0) }; val fade = (sr * .35).toInt(); for (i in 0 until fade) { val c = cos(PI / 2 * i / fade); o[m - fade + i] *= c * c }
        val g = .2 / rms(o, n); return Snd(ShortArray(m) { (tanh(o[it] * g * 1.1) * .9 * 32000).toInt().toShort() }, n + (sr * .03).toInt()) }
}
