package se.snigel

import android.content.Context
import java.time.LocalDate

/** Allt som sparas: valda appar, minuter och räknare per dag. Ligger bara på telefonen. */
class Minne(context: Context) {
    private val p = context.applicationContext.getSharedPreferences("snigel", Context.MODE_PRIVATE)

    var valda: Set<String>
        get() = p.getStringSet("valda", emptySet())!!.toSet()
        set(v) = p.edit().putStringSet("valda", v).apply()

    /** Hur länge just den här appen får vara öppen innan pausen kommer tillbaka. */
    fun minuter(paket: String): Int = p.getInt("minuter_$paket", 5)

    fun sattMinuter(paket: String, minuter: Int) = p.edit().putInt("minuter_$paket", minuter).apply()

    /** Räknar ett försök att öppna appen och ger dagens antal. */
    fun nyttForsok(paket: String): Int = oka("forsok", paket)

    fun forsokIdag(paket: String): Int = p.getInt("forsok:${LocalDate.now()}:$paket", 0)

    fun avstod() { oka("avstatt", "") }

    fun avstattSjuDagar(): Int =
        (0L..6L).sumOf { p.getInt("avstatt:${LocalDate.now().minusDays(it)}:", 0) }

    private fun oka(typ: String, paket: String): Int {
        val nyckel = "$typ:${LocalDate.now()}:$paket"
        val n = p.getInt(nyckel, 0) + 1
        val aldst = LocalDate.now().minusDays(7).toString()
        val e = p.edit().putInt(nyckel, n)
        // Räknare äldre än en vecka behövs inte
        p.all.keys.filter { it.contains(':') && it.split(':')[1] < aldst }.forEach { e.remove(it) }
        e.apply()
        return n
    }
}
