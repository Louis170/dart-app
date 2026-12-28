package de.louis.bullseye

import android.app.PendingIntent
import android.content.*
import android.content.pm.PackageInstaller
import android.net.Uri
import android.os.Build
import android.provider.Settings
import org.json.*
import java.io.*
import java.net.*

/** Looks for a newer release on GitHub and installs it. Android accepts it only with the same signing key. */
object Updater {
    private var url = ""
    private fun open(u: String) = (URL(u).openConnection() as HttpURLConnection).apply { connectTimeout = 8000; readTimeout = 20000; setRequestProperty("Accept", "application/vnd.github+json"); setRequestProperty("User-Agent", "Bullseye") }
    private fun num(v: String) = v.trimStart('v').split('.').map { it.toIntOrNull() ?: 0 }
    fun newer(a: String, b: String): Boolean { val x = num(a); val y = num(b); for (i in 0 until maxOf(x.size, y.size)) { val d = x.getOrElse(i) { 0 } - y.getOrElse(i) { 0 }; if (d != 0) return d > 0 }; return false }
    fun check(a: MainActivity, manual: Boolean) { val o = JSONObject(); try { val c = open("https://api.github.com/repos/${BuildConfig.REPO}/releases/latest"); if (c.responseCode == 404) { if (manual) a.js("update", o.put("text", "Es gibt noch keine Veröffentlichung.").put("toast", true)); return }
        val j = JSONObject(c.inputStream.bufferedReader().readText()); val v = j.getString("tag_name"); val s = j.getJSONArray("assets"); url = ""; for (i in 0 until s.length()) { val q = s.getJSONObject(i); if (q.getString("name").endsWith(".apk")) url = q.getString("browser_download_url") }
        if (url.startsWith("https://github.com/${BuildConfig.REPO}/") && newer(v, BuildConfig.VERSION_NAME)) a.js("update", o.put("text", "Version ${BuildConfig.VERSION_NAME}, neu: $v").put("ready", true).put("version", v.trimStart('v')).put("notes", j.optString("body").take(400))) else if (manual) a.js("update", o.put("text", "Version ${BuildConfig.VERSION_NAME} ist aktuell.").put("toast", true))
    } catch (e: Exception) { if (manual) a.js("update", o.put("text", "Keine Verbindung zu GitHub.").put("toast", true)) } }
    fun install(a: MainActivity) { if (!a.packageManager.canRequestPackageInstalls()) { a.runOnUiThread { a.startActivity(Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:" + a.packageName))) }; a.js("toast", JSONObject().put("t", "Einmal erlauben, dann das Update nochmal starten.")); return }
        try { val c = open(url); c.setRequestProperty("Accept", "application/octet-stream"); val f = File(a.cacheDir, "update.apk"); c.inputStream.use { i -> f.outputStream().use { i.copyTo(it) } }
            val pi = a.packageManager.packageInstaller; val p = PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL); p.setAppPackageName(a.packageName); if (Build.VERSION.SDK_INT >= 31) p.setRequireUserAction(PackageInstaller.SessionParams.USER_ACTION_NOT_REQUIRED)
            pi.openSession(pi.createSession(p)).use { s -> s.openWrite("a", 0, f.length()).use { o -> f.inputStream().use { it.copyTo(o) }; s.fsync(o) }; val fl = PendingIntent.FLAG_UPDATE_CURRENT or (if (Build.VERSION.SDK_INT >= 31) PendingIntent.FLAG_MUTABLE else 0); s.commit(PendingIntent.getBroadcast(a, 1, Intent(a, InstallReceiver::class.java), fl).intentSender) }
        } catch (e: Exception) { a.js("toast", JSONObject().put("t", "Update hat nicht geklappt: " + (e.message ?: ""))) } }
}
class InstallReceiver : BroadcastReceiver() { override fun onReceive(c: Context, i: Intent) { if (i.getIntExtra(PackageInstaller.EXTRA_STATUS, 0) == PackageInstaller.STATUS_PENDING_USER_ACTION) { @Suppress("DEPRECATION") val n = i.getParcelableExtra<Intent>(Intent.EXTRA_INTENT); if (n != null) c.startActivity(n.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) } else if (i.getIntExtra(PackageInstaller.EXTRA_STATUS, 0) != PackageInstaller.STATUS_SUCCESS) android.widget.Toast.makeText(c, "Update nicht installiert: " + (i.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE) ?: ""), android.widget.Toast.LENGTH_LONG).show() } }
