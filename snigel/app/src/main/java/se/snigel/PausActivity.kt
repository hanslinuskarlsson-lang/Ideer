package se.snigel

import android.annotation.SuppressLint
import android.app.Activity
import android.app.KeyguardManager
import android.content.Intent
import android.os.Bundle
import android.os.PowerManager
import android.webkit.JavascriptInterface
import android.webkit.WebView
import org.json.JSONObject

/** Visar assets/paus.html, samma fil som webbprototypen. */
class PausActivity : Activity() {
    private lateinit var minne: Minne
    private lateinit var webb: WebView
    private var paket = ""
    private var slut = false

    /** Man har valt, och pausen håller på att stängas. */
    private var avgjord = false

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(sparat: Bundle?) {
        super.onCreate(sparat)
        minne = Minne(this)
        webb = WebView(this)
        webb.setBackgroundColor(getColor(R.color.papper))
        webb.isVerticalScrollBarEnabled = false
        webb.settings.javaScriptEnabled = true
        webb.settings.textZoom = 100
        // Bara den egna filen laddas, och appen saknar internet
        webb.addJavascriptInterface(Bro(), "Kompis")
        setContentView(webb)
        las(intent)
        webb.loadUrl("file:///android_asset/paus.html")
    }

    override fun onNewIntent(ny: Intent) {
        super.onNewIntent(ny)
        // Samma app igen, till exempel när dess startbild byts ut: börja inte om
        if (ny.getStringExtra(PAKET) == paket && !avgjord) return
        las(ny)
        webb.reload()
    }

    private fun las(i: Intent) {
        avgjord = false
        paket = i.getStringExtra(PAKET) ?: return finish()
        slut = i.getBooleanExtra(SLUT, false)
    }

    // Lämnar man pausen är den över. Kommer appen fram igen visar Vakt en ny.
    // Släcks eller låses skärmen ligger pausen kvar, så att det inte räknas som ett nytt försök.
    override fun onStop() {
        super.onStop()
        if (!getSystemService(PowerManager::class.java).isInteractive) return
        if (getSystemService(KeyguardManager::class.java).isKeyguardLocked) return
        finishAndRemoveTask()
    }

    override fun onDestroy() {
        webb.destroy()
        super.onDestroy()
    }

    @Deprecated("Enkel och räcker här")
    override fun onBackPressed() = gaHem()

    // Hemskärmen läggs fram först, så att appen under aldrig skymtar
    private fun gaHem() {
        avgjord = true
        Vakt.igang?.avgjord()
        startActivity(
            Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        )
    }

    private fun appnamn(): String = try {
        packageManager.getApplicationLabel(packageManager.getApplicationInfo(paket, 0)).toString()
    } catch (_: Exception) { "appen" }

    @Suppress("unused")
    private inner class Bro {
        @JavascriptInterface
        fun lage(): String = JSONObject()
            .put("app", appnamn())
            .put("namn", minne.kompis)
            .put("forsok", maxOf(1, minne.forsokIdag(paket)))
            .put("oppnat", minne.oppnatIdag(paket))
            .put("slut", slut)
            .put("minuter", minne.minuter(paket))
            .toString()

        @JavascriptInterface
        fun avsta(): String {
            val idag = if (slut) 0 else minne.avstod()
            return JSONObject().put("idag", idag).put("notter", minne.notter).toString()
        }

        @JavascriptInterface
        fun oppna() = runOnUiThread {
            if (!slut) minne.oppnade(paket)
            Vakt.igang?.oppna(paket, minne.minuter(paket))
            finishAndRemoveTask()
        }

        @JavascriptInterface
        fun hem() = runOnUiThread { gaHem() }
    }

    companion object {
        const val PAKET = "paket"
        const val SLUT = "slut"
    }
}
