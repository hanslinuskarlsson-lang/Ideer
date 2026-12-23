package se.snigel

import android.accessibilityservice.AccessibilityService
import android.app.KeyguardManager
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.os.Handler
import android.os.Looper
import android.os.PowerManager
import android.os.SystemClock
import android.view.accessibility.AccessibilityEvent
import android.view.inputmethod.InputMethodManager
import android.webkit.WebView

/** Märker vilken app som är framme och visar pausen för de valda apparna. */
class Vakt : AccessibilityService() {
    private val handler = Handler(Looper.getMainLooper())
    private lateinit var minne: Minne
    private var framme: String? = null

    /** App -> när den öppnade tiden tar slut (elapsedRealtime). */
    private val oppenTill = HashMap<String, Long>()
    private val timer = HashMap<String, Runnable>()

    private val upplast = object : BroadcastReceiver() {
        // Efter upplåsning kommer inget fönsterbyte om appen redan låg framme
        override fun onReceive(c: Context, i: Intent) = kolla(slut = false)
    }

    override fun onServiceConnected() {
        minne = Minne(this)
        registerReceiver(upplast, IntentFilter(Intent.ACTION_USER_PRESENT))
        igang = this
        // Första webbvyn tar lång tid att starta. Gör det nu, så att första pausen inte är tom
        handler.post { varm() }
    }

    private fun varm() {
        val webb = WebView(this)
        webb.loadUrl("file:///android_asset/paus.html")
        handler.postDelayed(webb::destroy, 10_000)
    }

    override fun onDestroy() {
        if (igang === this) {
            igang = null
            unregisterReceiver(upplast)
        }
        handler.removeCallbacksAndMessages(null)
        super.onDestroy()
    }

    override fun onInterrupt() {}

    override fun onAccessibilityEvent(e: AccessibilityEvent) {
        val paket = e.packageName?.toString() ?: return
        if (e.eventType != AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED) return
        // Pausen, aviseringspanelen och tangentbordet ligger ovanpå appen, de byter inte ut den
        if (paket == packageName && e.className != MainActivity::class.java.name) return
        if (paket == "com.android.systemui" || arTangentbord(paket)) return
        framme = paket
        kolla(slut = false)
    }

    private fun arTangentbord(paket: String) =
        getSystemService(InputMethodManager::class.java).enabledInputMethodList.any { it.packageName == paket }

    private fun kolla(slut: Boolean) {
        val paket = framme ?: return
        if (paket !in minne.valda) return
        if ((oppenTill[paket] ?: 0) > SystemClock.elapsedRealtime()) return
        if (!getSystemService(PowerManager::class.java).isInteractive) return
        if (getSystemService(KeyguardManager::class.java).isKeyguardLocked) return
        startActivity(
            Intent(this, PausActivity::class.java)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_NO_ANIMATION)
                .putExtra(PausActivity.PAKET, paket)
                .putExtra(PausActivity.SLUT, slut)
        )
    }

    fun oppna(paket: String, minuter: Int) {
        val ms = minuter * 60_000L
        oppenTill[paket] = SystemClock.elapsedRealtime() + ms
        timer.remove(paket)?.let(handler::removeCallbacks)
        // Tiden är slut: bryt bara in om appen fortfarande är framme
        val bryt = Runnable { if (framme == paket) kolla(slut = true) }
        timer[paket] = bryt
        handler.postDelayed(bryt, ms + 50)
    }

    companion object {
        var igang: Vakt? = null
            private set
    }
}
