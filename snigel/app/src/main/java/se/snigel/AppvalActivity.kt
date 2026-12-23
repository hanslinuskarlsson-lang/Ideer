package se.snigel

import android.app.Activity
import android.app.AlertDialog
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.provider.Settings
import android.text.InputFilter
import android.text.InputType
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.ArrayAdapter
import android.widget.Button
import android.widget.EditText
import android.widget.FrameLayout
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.ListView
import android.widget.TextView

/** Appar och tider: ge tillstånd, välj appar och hur länge var och en får vara öppen. */
class AppvalActivity : Activity() {
    private class App(val paket: String, val namn: String) { override fun toString() = namn }

    private lateinit var minne: Minne
    private lateinit var namn: TextView
    private lateinit var status: TextView
    private lateinit var serKnapp: Button
    private lateinit var visaKnapp: Button
    private lateinit var rader: ArrayAdapter<App>

    override fun onCreate(sparat: Bundle?) {
        super.onCreate(sparat)
        minne = Minne(this)
        val apparna = appar()

        namn = text(36f, R.color.black).apply {
            setOnClickListener { dopOm() }
        }
        status = text(16f, R.color.blek)
        serKnapp = knapp("Tillåt användningsåtkomst") { Intent(Settings.ACTION_USAGE_ACCESS_SETTINGS) }
        visaKnapp = knapp("Tillåt visning över andra appar") {
            Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName"))
        }
        val huvud = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(24), dp(28), dp(24), dp(12))
            addView(ImageView(context).apply { setImageResource(R.drawable.kompis) },
                LinearLayout.LayoutParams(dp(130), dp(120)).apply { bottomMargin = dp(12) })
            addView(namn)
            addView(status)
            addView(serKnapp)
            addView(visaKnapp)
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
        Vakt.startaEllerStoppa(this)
        val ser = Vakt.serAppar(this)
        val visar = Vakt.farVisa(this)
        val n = minne.notter
        namn.text = minne.kompis
        serKnapp.visibility = if (ser) View.GONE else View.VISIBLE
        visaKnapp.visibility = if (visar) View.GONE else View.VISIBLE
        status.text = when {
            !ser && !visar -> "${minne.kompis} behöver två tillstånd: ett för att märka vilken app du öppnar och ett för att visa pausen."
            !ser -> "Ett tillstånd kvar, för att märka vilken app du öppnar."
            !visar -> "Ett tillstånd kvar, för att visa pausen."
            minne.valda.isEmpty() -> "Allt är klart. Välj en till tre appar nedan."
            n == 0 -> "Er första nöt väntar. Tryck på namnet för att byta det."
            else -> "Ni har $n ${if (n == 1) "nöt" else "nötter"} i förrådet."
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

    private fun dopOm() {
        val falt = EditText(this).apply {
            setText(minne.kompis)
            setSelectAllOnFocus(true)
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_CAP_WORDS
            filters = arrayOf(InputFilter.LengthFilter(16))
        }
        val ram = FrameLayout(this).apply {
            setPadding(dp(20), dp(8), dp(20), 0)
            addView(falt)
        }
        AlertDialog.Builder(this)
            .setTitle("Vad ska ekorren heta?")
            .setView(ram)
            .setNegativeButton("Avbryt", null)
            .setPositiveButton("Spara") { _, _ ->
                falt.text.toString().trim().takeIf { it.isNotEmpty() }?.let { minne.kompis = it }
                uppdatera()
            }
            .show()
    }

    private fun knapp(etikett: String, mal: () -> Intent) = Button(this).apply {
        text = etikett
        isAllCaps = false
        setOnClickListener { startActivity(mal()) }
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
