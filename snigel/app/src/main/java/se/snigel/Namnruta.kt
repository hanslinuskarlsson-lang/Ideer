package se.snigel

import android.app.Activity
import android.app.AlertDialog
import android.text.InputFilter
import android.text.InputType
import android.widget.EditText
import android.widget.FrameLayout

/** Frågar vad ekorren ska heta. */
fun fragaNamn(a: Activity, minne: Minne, klar: () -> Unit) {
    val dp = a.resources.displayMetrics.density
    val falt = EditText(a).apply {
        setText(minne.kompis)
        setSelectAllOnFocus(true)
        inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_CAP_WORDS
        filters = arrayOf(InputFilter.LengthFilter(Minne.MAX_NAMN))
    }
    val ram = FrameLayout(a).apply {
        setPadding((20 * dp).toInt(), (8 * dp).toInt(), (20 * dp).toInt(), 0)
        addView(falt)
    }
    AlertDialog.Builder(a)
        .setTitle("Vad ska ekorren heta?")
        .setView(ram)
        .setNegativeButton("Avbryt", null)
        .setPositiveButton("Spara") { _, _ ->
            minne.kompis = falt.text.toString()
            klar()
        }
        .show()
}
