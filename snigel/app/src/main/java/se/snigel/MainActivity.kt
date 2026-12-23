package se.snigel

import android.app.Activity
import android.content.ComponentName
import android.content.Intent
import android.os.Bundle
import android.provider.Settings
import android.view.View
import android.view.ViewGroup
import android.widget.ArrayAdapter
import android.widget.Button
import android.widget.CheckedTextView
import android.widget.LinearLayout
import android.widget.ListView
import android.widget.TextView

/** Inställningar: slå på vakten, välj minuter och appar. */
class MainActivity : Activity() {
    private class App(val paket: String, val namn: String) { override fun toString() = namn }

    private lateinit var minne: Minne
    private lateinit var status: TextView
    private lateinit var vaktknapp: Button
    private lateinit var minutknapp: Button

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
        minutknapp = Button(this).apply {
            isAllCaps = false
            setOnClickListener {
                minne.minuter = MINUTER[(MINUTER.indexOf(minne.minuter) + 1) % MINUTER.size]
                uppdatera()
            }
        }
        val huvud = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(24), dp(28), dp(24), dp(12))
            addView(text(36f, R.color.black).apply { text = "Snigel" })
            addView(status)
            addView(vaktknapp)
            addView(minutknapp)
            addView(text(20f, R.color.black).apply {
                text = "Appar med paus"
                setPadding(0, dp(24), 0, 0)
            })
        }

        val lista = ListView(this)
        lista.divider = null
        lista.choiceMode = ListView.CHOICE_MODE_MULTIPLE
        lista.addHeaderView(huvud, null, false)
        lista.adapter = object : ArrayAdapter<App>(this, android.R.layout.simple_list_item_multiple_choice, apparna) {
            override fun getView(i: Int, gammal: View?, f: ViewGroup): View =
                super.getView(i, gammal, f).apply {
                    setPadding(dp(24), 0, dp(24), 0)
                    (this as CheckedTextView).textSize = 18f
                }
        }
        apparna.forEachIndexed { i, a -> lista.setItemChecked(i + 1, a.paket in minne.valda) }
        lista.setOnItemClickListener { _, _, rad, _ ->
            val a = apparna.getOrNull(rad - 1) ?: return@setOnItemClickListener
            minne.valda = if (lista.isItemChecked(rad)) minne.valda + a.paket else minne.valda - a.paket
            uppdatera()
        }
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
        minutknapp.text = "Öppna i ${minne.minuter} min åt gången"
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
        private val MINUTER = listOf(1, 2, 5, 10, 15)
    }
}
