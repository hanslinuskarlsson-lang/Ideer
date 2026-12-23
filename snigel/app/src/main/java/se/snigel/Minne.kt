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

    /** Räknar att man valde att öppna. Bara det gör väntan längre, inte att man låter bli. */
    fun oppnade(paket: String): Int = oka("oppnat", paket)

    fun oppnatIdag(paket: String): Int = p.getInt("oppnat:${LocalDate.now()}:$paket", 0)

    var kompis: String
        get() = p.getString("kompis", null) ?: "Korren"
        set(v) {
            val rent = v.trim().take(MAX_NAMN)
            if (rent.isNotEmpty()) p.edit().putString("kompis", rent).apply()
        }

    /** Nötter i förrådet, från pauser och check-ins. De kan bara bli fler. */
    val notter: Int
        get() = p.getInt("notter", avstattSjuDagar())

    /** Ger hur många gånger man låtit bli idag. */
    fun avstod(): Int {
        laggTillNotter(1)
        return oka("avstatt", "")
    }

    fun laggTillNotter(antal: Int): Int {
        val n = notter + antal.coerceAtLeast(0)
        p.edit().putInt("notter", n).apply()
        return n
    }

    /** Från en importerad fil. Har man redan fler nötter behålls de. */
    fun aterstall(antal: Int, namn: String) {
        p.edit().putInt("notter", maxOf(notter, antal)).apply()
        kompis = namn
    }

    private fun avstattSjuDagar(): Int =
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

    companion object {
        const val MAX_NAMN = 16
    }
}
