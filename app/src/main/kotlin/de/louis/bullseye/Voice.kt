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
class Voice(private val c: Context, private val speaking: (Boolean) -> Unit) {
    private class Job(val text: String, val sid: Int, val rate: Float, val gen: Int, val warm: Boolean)
    private val make = PriorityBlockingQueue<Pair<Long, Job>>(32, compareBy { it.first }); private val play = LinkedBlockingQueue<Pair<Job, ShortArray>>(); private val gen = AtomicInteger(); private var n = 0L; @Volatile var ready = false; @Volatile var failed = false; @Volatile private var off = false; private var sr = 22050; private val mem = object : LinkedHashMap<String, ShortArray>(64, .75f, true) { override fun removeEldestEntry(e: MutableMap.MutableEntry<String, ShortArray>?) = size > 260 }; @Volatile private var track: AudioTrack? = null
    init { Thread({ synth() }, "voice").apply { priority = Thread.NORM_PRIORITY + 1; isDaemon = true }.start(); Thread({ output() }, "voice-out").apply { priority = Thread.MAX_PRIORITY; isDaemon = true }.start() }
    fun say(t: String, flush: Boolean, rate: Float, mood: String) { if (flush) stop(); val sid = when (mood) { "amused" -> 0; "surprised" -> 6; else -> 4 }; for (s in split(t)) make.add(Pair(++n, Job(s, sid, rate, gen.get(), false))) }
    fun warm(ts: List<String>, rate: Float) { for (t in ts) make.add(Pair(Long.MAX_VALUE / 2 + ++n, Job(t, 4, rate, 0, true))) }
    fun stop() { gen.incrementAndGet(); make.removeIf { !it.second.warm }; play.clear(); try { track?.pause(); track?.flush() } catch (_: IllegalStateException) { } }
    fun close() { off = true; stop() }
    private fun split(t: String) = t.split(Regex("(?<=[.!?])\\s+")).map { it.trim() }.filter { it.isNotEmpty() }
    private fun key(j: Job) = "${j.sid}|${(j.rate * 20).roundToInt()}|${j.text}"
    private fun copyData(): String { val d = File(c.filesDir, "espeak-ng-data"); val mark = File(d, ".v1"); if (!mark.exists()) { fun cp(p: String, o: File) { val l = c.assets.list(p) ?: arrayOf(); if (l.isEmpty()) { o.parentFile?.mkdirs(); c.assets.open(p).use { i -> o.outputStream().use { i.copyTo(it) } } } else l.forEach { cp("$p/$it", File(o, it)) } }; cp("voice/espeak-ng-data", d); mark.createNewFile() }; return d.path }
    private fun synth() { val tts = try { OfflineTts(c.assets, OfflineTtsConfig(model = OfflineTtsModelConfig(vits = OfflineTtsVitsModelConfig(model = "voice/voice.onnx", tokens = "voice/tokens.txt", dataDir = copyData(), noiseScale = .6f, noiseScaleW = .7f, lengthScale = 1f), numThreads = 4), maxNumSentences = 1)) } catch (e: Throwable) { Log.e("Bullseye", "voice", e); failed = true; return }
        sr = tts.sampleRate(); ready = true; Log.i("Bullseye", "voice ready $sr Hz")
        while (!off) { val j = make.take().second; if (!j.warm && j.gen != gen.get()) continue; val k = key(j); var a = synchronized(mem) { mem[k] }
            if (a == null) { val t0 = System.nanoTime(); try { a = polish(tts.generate(j.text, j.sid, j.rate).samples) } catch (e: Throwable) { Log.e("Bullseye", "say", e); continue }; synchronized(mem) { mem[k] = a }; if (!j.warm) Log.i("Bullseye", "said ${j.text} in ${(System.nanoTime() - t0) / 1000000} ms, ${a.size} samples") }
            if (!j.warm && j.gen == gen.get()) play.add(Pair(j, a)) }
        tts.release() }
    /** same loudness for every sentence, no clicks at the ends */
    private fun polish(x: FloatArray): ShortArray { var a = 0; var b = x.size - 1; while (a < b && abs(x[a]) < .008f) a++; while (b > a && abs(x[b]) < .008f) b--; a = max(0, a - 300); b = min(x.size - 1, b + 900); val m = b - a + 1; if (m < 2) return ShortArray(0); val w = 440; var top = 1e-4; var i = a; while (i + w <= b) { var s = 0.0; for (q in i until i + w) s += x[q] * x[q]; top = max(top, sqrt(s / w)); i += w }
        val g = (.30 / top).coerceIn(.5, 7.0); return ShortArray(m) { q -> val e = min(1.0, min(q / 120.0, (m - 1 - q) / 400.0)); (tanh(x[a + q] * g * 1.05) * e * 30500).toInt().toShort() } }
    private fun output() { var talk = false
        while (!off) { val p = (if (talk) play.poll(260, TimeUnit.MILLISECONDS) else play.take()); if (p == null) { talk = false; speaking(false); continue }; val (j, a) = p; if (j.gen != gen.get() || a.isEmpty()) continue
            if (!talk) { talk = true; speaking(true) }
            try { val t = track ?: AudioTrack.Builder().setAudioAttributes(AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_GAME).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build()).setAudioFormat(AudioFormat.Builder().setEncoding(AudioFormat.ENCODING_PCM_16BIT).setSampleRate(sr).setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build()).setTransferMode(AudioTrack.MODE_STREAM).setBufferSizeInBytes(max(8192, AudioTrack.getMinBufferSize(sr, AudioFormat.CHANNEL_OUT_MONO, AudioFormat.ENCODING_PCM_16BIT))).build().also { track = it }
                t.play(); var i = 0; while (i < a.size && j.gen == gen.get()) { val r = t.write(a, i, min(1024, a.size - i)); if (r <= 0) break; i += r }
                if (j.gen == gen.get()) { val gap = ShortArray(sr / 9); t.write(gap, 0, gap.size) } } catch (e: Exception) { Log.e("Bullseye", "play", e); track?.release(); track = null } } }
}
