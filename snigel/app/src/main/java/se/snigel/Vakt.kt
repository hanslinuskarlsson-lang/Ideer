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
    private var lastTill = 0L

    /** Appen kom fram bakom låsskärmen. Försök igen tills den är borta. */
    private var vantar = false

    /** Appen vars paus inte är avgjord än. Kommer den fram igen är det samma försök. */
    private var pausad: String? = null

    /** App -> när den öppnade tiden tar slut (elapsedRealtime). */
    private val oppenTill = HashMap<String, Long>()

    private val takt = object : Runnable {
        override fun run() {
            las()
            handler.postDelayed(this, TAKT_MS)
        }
    }

    private val skarm = object : BroadcastReceiver() {
        override fun onReceive(c: Context, i: Intent) {
            handler.removeCallbacks(takt)
            if (i.action != Intent.ACTION_SCREEN_OFF) handler.post(takt)
        }
    }

    override fun onBind(i: Intent?) = null

    override fun onCreate() {
        super.onCreate()
        minne = Minne(this)
        logg = getSystemService(UsageStatsManager::class.java)
        lastTill = System.currentTimeMillis()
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
        val handelser = logg.queryEvents(lastTill + 1, System.currentTimeMillis() + 1000) ?: return
        val e = UsageEvents.Event()
        var bytt = false
        while (handelser.getNextEvent(e)) {
            lastTill = maxOf(lastTill, e.timeStamp)
            if (e.eventType != UsageEvents.Event.ACTIVITY_RESUMED) continue
            pausenOverst = e.packageName == packageName && e.className == PausActivity::class.java.name
            if (!pausenOverst) {
                framme = e.packageName
                if (framme != pausad) pausad = null
                bytt = true
            }
        }
        if (bytt || pausenOverst) vantar = false
        if (pausenOverst) return
        if (bytt || vantar) kolla(slut = false)
        // Tiden tog slut medan appen var framme
        else if (oppenTill[framme]?.let { it <= SystemClock.elapsedRealtime() } == true) kolla(slut = true)
    }

    private fun kolla(slut: Boolean) {
        val paket = framme ?: return
        if (paket !in minne.valda) return
        if ((oppenTill[paket] ?: 0) > SystemClock.elapsedRealtime()) return
        vantar = getSystemService(KeyguardManager::class.java).isKeyguardLocked
        if (vantar) return
        oppenTill.remove(paket)
        startActivity(
            Intent(this, PausActivity::class.java)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_NO_ANIMATION)
                .putExtra(PausActivity.PAKET, paket)
                .putExtra(PausActivity.SLUT, slut)
                .putExtra(PausActivity.NYTT, !slut && paket != pausad)
        )
        pausad = paket
    }

    fun oppna(paket: String, minuter: Int) {
        pausad = null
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
