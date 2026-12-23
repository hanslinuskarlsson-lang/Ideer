package se.snigel

import android.app.AppOpsManager
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.app.usage.UsageEvents
import android.app.usage.UsageStatsManager
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.os.Handler
import android.os.Looper
import android.os.PowerManager
import android.os.Process
import android.os.SystemClock
import android.provider.Settings
import android.util.Log
import android.app.KeyguardManager
import android.webkit.WebView

/**
 * Märker vilken app som är framme och visar pausen för de valda apparna.
 * Läser Androids användningslogg (vilken app som öppnas, inte vad den visar) medan skärmen är tänd.
 */
class Vakt : Service() {
    private val handler = Handler(Looper.getMainLooper())
    private lateinit var minne: Minne
    private lateinit var logg: UsageStatsManager

    /** Senast öppnade app. Pausen räknas inte, den ligger ovanpå appen. */
    private var framme: String? = null
    private var pausenOverst = false

    /** Tid för den senaste appen som kom fram, för senaste läsningen och för senaste försöket att visa pausen. */
    private var senast = 0L
    private var last = 0L
    private var visad = 0L

    /** Appen vars paus inte är avgjord än. Kommer den fram igen är det samma försök. */
    private var pausad: String? = null

    /** Pausad app när skärmen släcktes, och när den tändes. Hemskärmen kan skymta emellan utan att det är ett nytt försök. */
    private var slackt: String? = null
    private var tand = 0L

    /** App -> när den öppnade tiden tar slut (elapsedRealtime). */
    private val oppenTill = HashMap<String, Long>()

    private val takt = object : Runnable {
        private var forra = 0L

        override fun run() {
            val start = SystemClock.uptimeMillis()
            if (forra != 0L && start - forra > 5 * TAKT_MS) Log.w("Korren", "takten stod still ${start - forra} ms")
            las()
            forra = SystemClock.uptimeMillis()
            if (forra - start > 500) Log.w("Korren", "läsningen tog ${forra - start} ms")
            handler.postDelayed(this, TAKT_MS)
        }
    }

    private val skarm = object : BroadcastReceiver() {
        override fun onReceive(c: Context, i: Intent) {
            handler.removeCallbacks(takt)
            if (i.action == Intent.ACTION_SCREEN_OFF) {
                slackt = pausad
                tand = 0
            } else {
                tand = SystemClock.elapsedRealtime()
                handler.post(takt)
            }
        }
    }

    override fun onBind(i: Intent?) = null

    override fun onCreate() {
        super.onCreate()
        minne = Minne(this)
        logg = getSystemService(UsageStatsManager::class.java)
        // Android kan starta om tjänsten när som helst. Titta bakåt för att veta vad som redan är framme
        senast = System.currentTimeMillis() - 3_600_000
        last = senast
        startForeground(1, avisering())
        registerReceiver(skarm, IntentFilter().apply {
            addAction(Intent.ACTION_SCREEN_OFF)
            addAction(Intent.ACTION_SCREEN_ON)
        })
        igang = this
        if (getSystemService(PowerManager::class.java).isInteractive) handler.post(takt)
        // Första webbvyn tar lång tid att starta. Gör det nu, så att första pausen går fortare
        handler.post {
            val webb = WebView(this)
            webb.loadUrl("file:///android_asset/paus.html")
            handler.postDelayed(webb::destroy, 10_000)
        }
    }

    override fun onStartCommand(i: Intent?, f: Int, id: Int) = START_STICKY

    override fun onDestroy() {
        igang = null
        unregisterReceiver(skarm)
        handler.removeCallbacksAndMessages(null)
        super.onDestroy()
    }

    private fun las() {
        val nu = System.currentTimeMillis()
        // Loggen kan fyllas på i oordning, så läs om de senaste sekunderna och ta det som är nyast
        val handelser = logg.queryEvents(maxOf(senast, last - 10_000), nu + 1000) ?: return
        last = nu
        val e = UsageEvents.Event()
        var bytt = false
        while (handelser.getNextEvent(e)) {
            if (e.eventType != UsageEvents.Event.ACTIVITY_RESUMED || e.timeStamp < senast) continue
            val paus = e.packageName == packageName && e.className == PausActivity::class.java.name
            if (e.timeStamp == senast && (if (paus) pausenOverst else e.packageName == framme)) continue
            senast = e.timeStamp
            pausenOverst = paus
            if (!paus) {
                framme = e.packageName
                bytt = true
                if (framme != pausad) pausad = null
            }
        }
        if (!pausenOverst) kolla(bytt)
    }

    /** Körs vid varje läsning tills pausen syns, så att en missad start eller låsskärmen inte släpper förbi någon. */
    private fun kolla(bytt: Boolean) {
        val paket = framme ?: return
        if (paket !in minne.valda) return
        val nu = SystemClock.elapsedRealtime()
        val till = oppenTill[paket]
        if (till != null && till > nu) return
        if (nu - visad < NYTT_FORSOK_MS && !bytt) return
        if (getSystemService(KeyguardManager::class.java).isKeyguardLocked) return
        // Tiden tog slut medan appen var framme
        val slut = till != null && !bytt
        if (!slut) oppenTill.remove(paket)
        val samma = paket == pausad || paket == slackt && (tand == 0L || nu - tand < 15_000)
        visad = nu
        Log.i("Korren", "visar paus, ny app=$bytt, samma försök=$samma, slut=$slut, ${System.currentTimeMillis() - senast} ms efter appen")
        // Räknas här och inte i pausen, så att det blir rätt även om starten måste göras om
        if (!slut && !samma) minne.nyttForsok(paket)
        startActivity(
            Intent(this, PausActivity::class.java)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_NO_ANIMATION)
                .putExtra(PausActivity.PAKET, paket)
                .putExtra(PausActivity.SLUT, slut)
        )
        pausad = paket
    }

    /** Man har valt att låta bli eller öppna. Nästa gång är ett nytt försök. */
    fun avgjord() {
        pausad = null
        slackt = null
    }

    fun oppna(paket: String, minuter: Int) {
        avgjord()
        oppenTill[paket] = SystemClock.elapsedRealtime() + minuter * 60_000L
    }

    private fun avisering(): Notification {
        getSystemService(NotificationManager::class.java)
            .createNotificationChannel(NotificationChannel("vakt", "Pauser", NotificationManager.IMPORTANCE_MIN))
        return Notification.Builder(this, "vakt")
            .setSmallIcon(R.drawable.ikon_liten)
            .setContentTitle("${minne.kompis} är här")
            .setContentIntent(PendingIntent.getActivity(this, 0, Intent(this, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE))
            .build()
    }

    companion object {
        private const val TAKT_MS = 400L
        private const val NYTT_FORSOK_MS = 2000L

        var igang: Vakt? = null
            private set

        fun serAppar(c: Context) = c.getSystemService(AppOpsManager::class.java)
            .unsafeCheckOpNoThrow(AppOpsManager.OPSTR_GET_USAGE_STATS, Process.myUid(), c.packageName) == AppOpsManager.MODE_ALLOWED

        fun farVisa(c: Context) = Settings.canDrawOverlays(c)

        /** Igång bara när det finns något att göra. */
        fun startaEllerStoppa(c: Context) {
            val i = Intent(c, Vakt::class.java)
            if (serAppar(c) && farVisa(c) && Minne(c).valda.isNotEmpty()) c.startForegroundService(i) else c.stopService(i)
        }
    }
}

/** Startar vakten igen efter omstart och efter att appen uppdaterats. */
class Omstart : BroadcastReceiver() {
    override fun onReceive(c: Context, i: Intent) = Vakt.startaEllerStoppa(c)
}
