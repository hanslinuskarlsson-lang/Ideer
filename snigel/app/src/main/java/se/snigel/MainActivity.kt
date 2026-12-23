package se.snigel

import android.app.Activity
import android.app.AlertDialog
import android.content.ComponentName
import android.content.Intent
import android.os.Bundle
import android.provider.Settings
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.ArrayAdapter
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ListView
import android.widget.TextView

/** Inställningar: slå på vakten, välj appar och hur länge var och en får vara öppen. */
class MainActivity : Activity() {
    private class App(val paket: String, val namn: String) { override fun toString() = namn }

    private lateinit var minne: Minne
    private lateinit var status: TextView
    private lateinit var vaktknapp: Button
    private lateinit var rader: ArrayAdapter<App>

    override fun onCreate(sparat: Bundle?) {
        super.onCreate(sparat)
        minne = Minne(this)
        val apparna = appar()

        status = text(16f, R.color.blek)
        vaktknapp = Button(this).apply {
            text = "Slå på Snigel"
            isAllCaps = false
            setOnClickListener { startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)) }
        }
        val huvud = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(24), dp(28), dp(24), dp(12))
            addView(text(36f, R.color.black).apply { text = "Snigel" })
            addView(status)
            addView(vaktknapp)
            addView(text(20f, R.color.black).apply {
                text = "Tryck på en app för att välja tid"
                setPadding(0, dp(24), 0, 0)
            })
        }

        val lista = ListView(this)
        lista.divider = null
        lista.addHeaderView(huvud, null, false)
        rader = object : ArrayAdapter<App>(this, 0, apparna) {
            override fun getView(i: Int, gammal: View?, f: ViewGroup): View {
                val rad = gammal as? LinearLayout ?: appRad()
                val app = apparna[i]
                val vald = app.paket in minne.valda
                (rad.getChildAt(0) as TextView).apply {
                    text = app.namn
                    setTextColor(getColor(if (vald) R.color.black else R.color.blek))
                }
                (rad.getChildAt(1) as TextView).text = if (vald) "${minne.minuter(app.paket)} min" else ""
                return rad
            }
        }
        lista.adapter = rader
        lista.setOnItemClickListener { _, _, rad, _ -> apparna.getOrNull(rad - 1)?.let(::valjTid) }
        setContentView(lista)
    }

    override fun onResume() {
        super.onResume()
        uppdatera()
    }

    private fun uppdatera() {
        val pa = vaktenPa()
        val n = minne.avstattSjuDagar()
        vaktknapp.visibility = if (pa) View.GONE else View.VISIBLE
        status.text = when {
            !pa -> "Snigel är av. Slå på den under Tillgänglighet för att få pauser."
            minne.valda.isEmpty() -> "Snigel är på. Välj en till tre appar nedan."
            n == 0 -> "Snigel är på."
            else -> "Snigel är på. Du har låtit bli $n ${if (n == 1) "gång" else "gånger"} på sju dagar."
        }
        rader.notifyDataSetChanged()
    }

    private fun appRad() = LinearLayout(this).apply {
        gravity = Gravity.CENTER_VERTICAL
        minimumHeight = dp(56)
        setPadding(dp(24), 0, dp(24), 0)
        addView(TextView(context).apply { textSize = 18f }, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
        addView(TextView(context).apply { textSize = 18f; setTextColor(getColor(R.color.black)) })
    }

    private fun valjTid(app: App) {
        val forvald = if (app.paket in minne.valda) MINUTER.indexOf(minne.minuter(app.paket)) + 1 else 0
        val texter = listOf("Ingen paus") + MINUTER.map { "$it min" }
        AlertDialog.Builder(this)
            .setTitle("${app.namn}: hur länge åt gången?")
            .setSingleChoiceItems(texter.toTypedArray(), forvald) { ruta, i ->
                if (i == 0) minne.valda -= app.paket
                else {
                    minne.sattMinuter(app.paket, MINUTER[i - 1])
                    minne.valda += app.paket
                }
                uppdatera()
                ruta.dismiss()
            }
            .show()
    }

    private fun vaktenPa(): Boolean {
        val pa = Settings.Secure.getString(contentResolver, Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES) ?: return false
        val vakt = ComponentName(this, Vakt::class.java)
        return pa.split(':').any { ComponentName.unflattenFromString(it) == vakt }
    }

    /** Alla appar med ikon, de valda först. */
    private fun appar(): List<App> =
        packageManager.queryIntentActivities(Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER), 0)
            .map { App(it.activityInfo.packageName, it.loadLabel(packageManager).toString()) }
            .filter { it.paket != packageName }
            .distinctBy { it.paket }
            .sortedWith(compareBy({ it.paket !in minne.valda }, { it.namn.lowercase() }))

    private fun text(storlek: Float, farg: Int) = TextView(this).apply {
        textSize = storlek
        setTextColor(getColor(farg))
        setPadding(0, 0, 0, dp(8))
    }

    private fun dp(n: Int) = (n * resources.displayMetrics.density).toInt()

    companion object {
        private val MINUTER = listOf(1, 2, 3, 5, 10, 15, 20, 30, 45, 60)
    }
}
