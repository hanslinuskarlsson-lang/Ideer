package se.snigel

import android.annotation.SuppressLint
import android.app.Activity
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.webkit.JavascriptInterface
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Toast
import java.io.ByteArrayInputStream
import java.io.FileNotFoundException

/** Startsidan: CFT-coachen från mappen cft-coach, med ekorren i stället för växten. */
class MainActivity : Activity() {
    private lateinit var minne: Minne
    private lateinit var webb: WebView
    private var valjFil: ValueCallback<Array<Uri>>? = null
    private var export = ""

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(sparat: Bundle?) {
        super.onCreate(sparat)
        minne = Minne(this)
        webb = WebView(this)
        webb.setBackgroundColor(getColor(R.color.papper))
        webb.settings.javaScriptEnabled = true
        webb.settings.domStorageEnabled = true
        webb.webViewClient = Filer()
        webb.webChromeClient = Rutor()
        webb.addJavascriptInterface(Bro(), "Korren")
        setContentView(webb)
        webb.loadUrl("https://$VARD/index.html")
    }

    override fun onResume() {
        super.onResume()
        Vakt.startaEllerStoppa(this)
        // Nötter och tillstånd kan ha ändrats sedan sist
        webb.evaluateJavascript("window.uppdatera && uppdatera()", null)
    }

    override fun onDestroy() {
        webb.destroy()
        super.onDestroy()
    }

    @Deprecated("Enkel och räcker här")
    override fun onBackPressed() {
        webb.evaluateJavascript("!!(window.tillbaka && tillbaka())") { if (it != "true") finish() }
    }

    /** Allt läses ur appen. Adressen finns inte på nätet, och appen saknar internet. */
    private inner class Filer : WebViewClient() {
        override fun shouldInterceptRequest(v: WebView, r: WebResourceRequest): WebResourceResponse {
            val fil = r.url.path.orEmpty().trimStart('/').ifEmpty { "index.html" }
            if (r.url.host != VARD) return saknas()
            return try {
                var data = assets.open(fil).use { it.readBytes() }
                if (fil == "index.html") {
                    data = String(data).replace("</head>", "<link rel=\"stylesheet\" href=\"korren.css\"></head>").toByteArray()
                }
                WebResourceResponse(TYPER[fil.substringAfterLast('.')] ?: "text/plain", "utf-8", ByteArrayInputStream(data))
            } catch (_: FileNotFoundException) { saknas() }
        }

        private fun saknas() =
            WebResourceResponse("text/plain", "utf-8", 404, "Not Found", emptyMap(), ByteArrayInputStream(ByteArray(0)))

        override fun shouldOverrideUrlLoading(v: WebView, r: WebResourceRequest): Boolean {
            // Stödlinjernas nummer: öppna telefonen med numret ifyllt
            if (r.url.scheme == "tel") oppna(Intent(Intent.ACTION_DIAL, r.url))
            return r.url.host != VARD
        }
    }

    private inner class Rutor : WebChromeClient() {
        override fun onShowFileChooser(v: WebView, svar: ValueCallback<Array<Uri>>, p: FileChooserParams): Boolean {
            valjFil?.onReceiveValue(null)
            valjFil = svar
            val i = Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*")
            if (!oppna(i, IMPORT)) {
                valjFil = null
                return false
            }
            return true
        }
    }

    private fun oppna(i: Intent, kod: Int = -1): Boolean = try {
        startActivityForResult(i, kod)
        true
    } catch (_: android.content.ActivityNotFoundException) {
        Toast.makeText(this, "Hittade ingen app för det.", Toast.LENGTH_LONG).show()
        false
    }

    @Deprecated("Enkel och räcker här")
    override fun onActivityResult(kod: Int, resultat: Int, data: Intent?) {
        val uri = data?.data?.takeIf { resultat == RESULT_OK }
        if (kod == IMPORT) {
            valjFil?.onReceiveValue(uri?.let { arrayOf(it) })
            valjFil = null
        }
        if (kod == EXPORT && uri != null) {
            val text = try {
                contentResolver.openOutputStream(uri, "wt")!!.use { it.write(export.toByteArray()) }
                "Sparat."
            } catch (_: Exception) { "Kunde inte spara filen." }
            Toast.makeText(this, text, Toast.LENGTH_LONG).show()
        }
    }

    @Suppress("unused")
    private inner class Bro {
        @JavascriptInterface fun namn(): String = minne.kompis
        @JavascriptInterface fun notter(): Int = minne.notter
        @JavascriptInterface fun aterstall(antal: Int, namn: String) = minne.aterstall(antal, namn)

        @JavascriptInterface
        fun bytNamn() = runOnUiThread {
            fragaNamn(this@MainActivity, minne) { webb.evaluateJavascript("uppdatera()", null) }
        }

        @JavascriptInterface
        fun version(): String = packageManager.getPackageInfo(packageName, 0).versionName.orEmpty()

        /** Öppnas i webbläsaren, eftersom appen saknar internet. Som egen uppgift, så att Korren inte öppnas med webbsidan överst sedan. */
        @JavascriptInterface
        fun senasteVersion() = runOnUiThread {
            oppna(Intent(Intent.ACTION_VIEW, Uri.parse(SENASTE)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        }

        @JavascriptInterface fun nyaNotter(antal: Int): Int = minne.laggTillNotter(antal)

        @JavascriptInterface
        fun pauserRedo(): Boolean =
            Vakt.serAppar(this@MainActivity) && Vakt.farVisa(this@MainActivity) && minne.valda.isNotEmpty()

        @JavascriptInterface
        fun appval() = runOnUiThread { startActivity(Intent(this@MainActivity, AppvalActivity::class.java)) }

        @JavascriptInterface
        fun exportera(namn: String, json: String) = runOnUiThread {
            export = json
            oppna(
                Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                    .setType("application/json").putExtra(Intent.EXTRA_TITLE, namn), EXPORT
            )
        }
    }

    private companion object {
        /** Reserverad av Google för filer inuti appar. */
        const val VARD = "appassets.androidplatform.net"
        const val SENASTE = "https://github.com/hanslinuskarlsson-lang/ideer/releases/latest"
        const val IMPORT = 1
        const val EXPORT = 2
        val TYPER = mapOf(
            "html" to "text/html", "js" to "text/javascript", "css" to "text/css", "svg" to "image/svg+xml",
            "png" to "image/png", "woff2" to "font/woff2", "webmanifest" to "application/manifest+json",
        )
    }
}
