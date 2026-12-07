// The app's one screen, and its launcher: what this is, the voice (the rows of the native table that can speak, by
// their Hungarian names in a Hungarian interface), the two switches that decide what other apps get, the three
// sliders, the voice's own options, a sample spoken through the engine itself, the way to the system's
// text-to-speech settings, and the licences.  Built in code on the platform's own widgets, one focus stop per
// control, every control named for a screen reader (SettingsWidgets.kt); all its text is in the string resources,
// English and Hungarian.  MIT.
package com.brailab.tts

import android.app.Activity
import android.app.AlertDialog
import android.content.Intent
import android.content.pm.ApplicationInfo
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.util.Log
import android.view.Gravity
import android.view.View
import android.view.WindowInsets
import android.widget.Button
import android.widget.CheckBox
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import java.io.IOException

class SettingsActivity : Activity() {

    private lateinit var ui: SettingsWidgets
    private lateinit var status: TextView
    private lateinit var speakButton: Button
    private lateinit var voiceButton: Button
    private lateinit var furcsaBox: CheckBox
    private lateinit var soundButton: Button
    private lateinit var optionsNote: TextView
    private var refreshing = false     // the furcsa box is being shown as it is, not changed by a person
    private var speaking = false
    // The test hooks below: a debug build's, on a fresh start only -- the screen is exported, so any app could send
    // them, and a rebuild gets its intent again (TestHooks.kt)
    private var hooks = false
    private val debuggable get() = applicationInfo.flags and ApplicationInfo.FLAG_DEBUGGABLE != 0
    private val hungarian get() = resources.getBoolean(R.bool.hungarian_ui)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        ui = SettingsWidgets(this)
        val page = ui.column().also { build(it) }
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            addView(ScrollView(this@SettingsActivity).apply { addView(page) })
        }
        // Android 15 draws every activity edge to edge: without the insets the page sits under the status bar.
        root.setOnApplyWindowInsetsListener { view, insets ->
            val bars = systemBarInsets(insets)
            view.setPadding(bars[0], bars[1], bars[2], bars[3])
            insets
        }
        setContentView(root)
        refreshVoice()
        // The voices open off the UI thread (the program is read, the plug-in's data copied, on the first start);
        // the voice's name and the sample button follow when they are there.
        Thread({
            try { BrailabEngine.open(applicationContext) } catch (e: Throwable) { Log.e(TAG, "open failed", e) }
            runOnUiThread { if (!isFinishing && !isDestroyed) refreshVoice() }
        }, "brailab-open").start()

        // a fresh start: not a rebuild, nor the screen reopened from Recents, which gets its old intent again
        val fresh = savedInstanceState == null &&
            (intent?.flags ?: 0) and Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY == 0
        hooks = TestHooks.on(debuggable, fresh)
        // Test hook: `--es setvoice <id>` chooses the voice ("brailab:tts"; "" forgets the choice), as the
        // Voice button would.
        intent?.takeIf { hooks && it.hasExtra("setvoice") }?.getStringExtra("setvoice")?.let { id ->
            val p = BrailabSettings.prefs(this).edit()
            (if (id.isEmpty()) p.remove(BrailabSettings.VOICE) else p.putString(BrailabSettings.VOICE, id)).commit()
            Log.i(TAG, "voice set by the test hook: $id")
            refreshVoice()
        }
        // Test hooks: `--ez setfurcsa true|false` and `--ei setsound 0|1|2`, as the furcsa box and the Sound
        // button would.
        if (hooks && intent?.hasExtra("setfurcsa") == true) {
            BrailabSettings.prefs(this).edit()
                .putBoolean(BrailabSettings.FURCSA, intent.getBooleanExtra("setfurcsa", false)).commit()
            refreshVoice()
        }
        if (hooks && intent?.hasExtra("setsound") == true) {
            BrailabSettings.prefs(this).edit()
                .putInt(BrailabSettings.SOUND, intent.getIntExtra("setsound", BrailabVoices.SOUND_ORIGINAL)).commit()
            refreshVoice()
        }
        // Test hook: `am start -n com.brailab.tts/.SettingsActivity --ez autospeak true [--es text "..."]` speaks
        // without navigating to the button.
        if (hooks && intent?.getBooleanExtra("autospeak", false) == true)
            speak(intent.getStringExtra("text") ?: getString(R.string.sample_text))
        // Test hook: the TTS service through Android's client (TtsSelfTest.kt).
        if (hooks && intent?.getBooleanExtra("ttstest", false) == true) {
            TtsSelfTest(this, intent.getStringExtra("text") ?: getString(R.string.sample_text),
                intent.getFloatExtra("rate", 1f), intent.getFloatExtra("pitch", 1f),
                intent.getBooleanExtra("aloud", false), intent.getIntExtra("stop", 0),
                intent.getStringExtra("lang")).run()
        }
    }

    override fun onResume() {
        super.onResume()
        refreshVoice()
    }

    override fun onStop() {
        super.onStop()
        PreviewPlayer.stop()          // a sample stops when the screen is left: it must not talk on from the background
    }

    override fun onDestroy() {
        PreviewPlayer.stop()
        super.onDestroy()
    }

    @Suppress("DEPRECATION")
    private fun systemBarInsets(insets: WindowInsets): IntArray =
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            val bars = insets.getInsets(WindowInsets.Type.systemBars())
            intArrayOf(bars.left, bars.top, bars.right, bars.bottom)
        } else {
            intArrayOf(insets.systemWindowInsetLeft, insets.systemWindowInsetTop,
                       insets.systemWindowInsetRight, insets.systemWindowInsetBottom)
        }

    private fun build(root: LinearLayout) {
        val p = BrailabSettings.prefs(this)
        val s = BrailabSettings.snapshot(this)
        fun put(key: String, v: Int) = p.edit().putInt(key, v).apply()
        fun put(key: String, v: Boolean) = p.edit().putBoolean(key, v).apply()
        fun value(default: Int): (Int) -> String =
            { if (it == default) getString(R.string.value_default, it) else it.toString() }

        root.addView(TextView(this).apply {
            text = getString(R.string.app_name); textSize = 26f; gravity = Gravity.CENTER
            if (Build.VERSION.SDK_INT >= 28) isAccessibilityHeading = true
        })
        root.addView(ui.body(getString(R.string.intro)))

        // ---- the voice, and what other apps get ----
        val voiceLabel = ui.heading(getString(R.string.voice_heading)).also { root.addView(it) }
        voiceButton = Button(this).apply {
            id = View.generateViewId()
            setOnClickListener { pickVoice() }
        }
        voiceLabel.labelFor = voiceButton.id
        root.addView(voiceButton)
        ui.checkBox(root, getString(R.string.override_voice), s.overrideVoice) {
            put(BrailabSettings.OVERRIDE_VOICE, it)
        }
        root.addView(ui.body(getString(R.string.override_voice_help)))
        ui.checkBox(root, getString(R.string.every_language), s.everyLanguage) {
            put(BrailabSettings.EVERY_LANGUAGE, it)
        }
        root.addView(ui.body(getString(R.string.every_language_help)))

        // ---- the sliders, NVDA's scales ----
        root.addView(ui.heading(getString(R.string.rate_heading)))
        root.addView(ui.body(getString(R.string.rate_help)))
        ui.slider(root, getString(R.string.rate_name), BrailabSettings.MAX, s.rate,
                  value(BrailabSettings.DEFAULT_RATE)) { put(BrailabSettings.RATE, it) }

        root.addView(ui.heading(getString(R.string.pitch_heading)))
        root.addView(ui.body(getString(R.string.pitch_help)))
        ui.slider(root, getString(R.string.pitch_name), BrailabSettings.MAX, s.pitch,
                  value(BrailabSettings.DEFAULT_PITCH)) { put(BrailabSettings.PITCH, it) }

        root.addView(ui.heading(getString(R.string.volume_heading)))
        root.addView(ui.body(getString(R.string.volume_help)))
        ui.slider(root, getString(R.string.volume_name), BrailabSettings.MAX, s.volume,
                  value(BrailabSettings.DEFAULT_VOLUME)) { put(BrailabSettings.VOLUME, it) }

        // ---- the voice's own options ----
        root.addView(ui.heading(getString(R.string.options_heading)))
        ui.checkBox(root, getString(R.string.intonation), s.intonation) { put(BrailabSettings.INTONATION, it) }
        root.addView(ui.body(getString(R.string.intonation_help)))
        // Furcsa and the sound are the BraiLab PC's: with a voice that has neither (the reconstruction) they are
        // shown switched off and cannot be changed, and what was set stays stored (refreshOptions).
        furcsaBox = ui.checkBox(root, getString(R.string.furcsa), s.furcsa) {
            if (!refreshing) put(BrailabSettings.FURCSA, it)
        }
        root.addView(ui.body(getString(R.string.furcsa_help)))
        soundButton = Button(this).apply { setOnClickListener { pickSound() } }
        root.addView(soundButton)
        root.addView(ui.body(getString(R.string.sound_help)))
        optionsNote = ui.body("")
        root.addView(optionsNote)

        // ---- the sample ----
        root.addView(ui.heading(getString(R.string.try_heading)))
        speakButton = Button(this).apply {
            text = getString(R.string.speak_sample)
            setOnClickListener { speak(getString(R.string.sample_text)) }
        }
        root.addView(speakButton)
        root.addView(Button(this).apply {
            text = getString(R.string.stop)
            setOnClickListener { PreviewPlayer.stop() }
        })
        status = ui.body("")
        root.addView(status)

        // ---- the system's settings ----
        root.addView(ui.heading(getString(R.string.system_heading)))
        root.addView(ui.body(getString(R.string.system_help)))
        root.addView(Button(this).apply {
            text = getString(R.string.open_tts_settings)
            setOnClickListener { openTtsSettings() }
        })

        // ---- about ----
        root.addView(ui.heading(getString(R.string.about_heading)))
        root.addView(Button(this).apply {
            text = getString(R.string.about_button)
            setOnClickListener { showAbout() }
        })
    }

    /** The voice's name on its button, and the sample button: as the voices are now -- still opening, none able to
     * speak, or the chosen one. */
    private fun refreshVoice() {
        val rows = BrailabEngine.peek()
        if (rows == null) {                         // still opening
            voiceButton.text = getString(R.string.voice_loading)
            voiceButton.isEnabled = false
            speakButton.isEnabled = false
            refreshOptions(emptyList(), null)
            return
        }
        val current = BrailabVoices.forId(rows, BrailabSettings.snapshot(this).voice)
        refreshOptions(rows, current)
        if (current == null) {
            // why: the first voice's own reason, or why the native side did not open at all
            val why = rows.firstOrNull { it.why.isNotEmpty() }?.why ?: BrailabEngine.problem()
            val none = if (why.isEmpty()) getString(R.string.voice_none) else getString(R.string.voice_none_why, why)
            voiceButton.text = getString(R.string.voice_none)
            voiceButton.isEnabled = false
            speakButton.isEnabled = false
            if (status.text.toString() != none) {
                status.text = none
                announce(none)
            }
            return
        }
        voiceButton.text = getString(R.string.voice_button, current.label(hungarian))
        voiceButton.isEnabled = true
        speakButton.isEnabled = !speaking
    }

    private fun soundLabel(sound: Int): String = getString(when (sound) {
        BrailabVoices.SOUND_BRIGHT -> R.string.sound_bright
        BrailabVoices.SOUND_IMAGES -> R.string.sound_images
        else -> R.string.sound_original
    })

    /** The furcsa box and the Sound button as the chosen voice has them: for a voice with no such forms both are
     * switched off and say so; the stored values are left as they are, for when the BraiLab PC is chosen again. */
    private fun refreshOptions(rows: List<VoiceRow>, current: VoiceRow?) {
        val s = BrailabSettings.snapshot(this)
        val furcsa = BrailabVoices.takesFurcsa(rows, current)
        val sound = BrailabVoices.takesSound(rows, current)
        refreshing = true
        furcsaBox.isEnabled = furcsa
        furcsaBox.isChecked = furcsa && s.furcsa
        refreshing = false
        soundButton.isEnabled = sound
        soundButton.text = getString(R.string.sound_button,
                                     if (sound) soundLabel(s.sound) else getString(R.string.sound_own))
        optionsNote.text = if (current != null && !(furcsa && sound)) getString(R.string.options_not_for_voice) else ""
        optionsNote.visibility = if (optionsNote.text.isEmpty()) View.GONE else View.VISIBLE
    }

    private fun pickSound() {
        val sounds = listOf(BrailabVoices.SOUND_ORIGINAL, BrailabVoices.SOUND_BRIGHT, BrailabVoices.SOUND_IMAGES)
        AlertDialog.Builder(this).setTitle(getString(R.string.sound_heading))
            .setSingleChoiceItems(sounds.map { soundLabel(it) }.toTypedArray(),
                                  sounds.indexOf(BrailabSettings.snapshot(this).sound)) { dialog, which ->
                dialog.dismiss()
                BrailabSettings.prefs(this).edit().putInt(BrailabSettings.SOUND, sounds[which]).apply()
                refreshVoice()
            }.setNegativeButton(getString(R.string.cancel), null).show()
    }

    /** The voices that can speak, one to choose: a voice this copy of the app cannot speak with is not listed. */
    private fun pickVoice() {
        val rows = BrailabEngine.peek() ?: return
        val voices = BrailabVoices.offered(rows)
        if (voices.isEmpty()) return
        val current = BrailabVoices.forId(rows, BrailabSettings.snapshot(this).voice)
        AlertDialog.Builder(this).setTitle(getString(R.string.voice_heading))
            .setSingleChoiceItems(voices.map { it.label(hungarian) }.toTypedArray(),
                                  voices.indexOfFirst { it.id == current?.id }) { dialog, which ->
                dialog.dismiss()
                BrailabSettings.prefs(this).edit().putString(BrailabSettings.VOICE, voices[which].id).apply()
                refreshVoice()
            }.setNegativeButton(getString(R.string.cancel), null).show()
    }

    private fun speak(text: String) {
        if (speaking) return
        speaking = true
        speakButton.isEnabled = false
        status.text = getString(R.string.status_speaking)
        val req = PreviewPlayer.begin()            // here, not in the worker: a stop before it runs reaches it
        Thread({
            val result = try { PreviewPlayer.speak(applicationContext, text, req) }
                catch (e: Throwable) {
                    Log.e(TAG, "the sample failed", e)
                    PreviewPlayer.Result(PreviewPlayer.Outcome.FAILED, e.message ?: e.toString())
                }
            runOnUiThread {
                speaking = false
                if (isFinishing || isDestroyed) return@runOnUiThread
                refreshVoice()
                when (result.outcome) {
                    PreviewPlayer.Outcome.SPOKEN -> status.text = getString(R.string.status_spoken)
                    PreviewPlayer.Outcome.STOPPED -> status.text = getString(R.string.status_stopped)
                    // a failure is silent unless it is said: the status line, and aloud
                    PreviewPlayer.Outcome.NO_VOICE, PreviewPlayer.Outcome.FAILED -> {
                        val said = when {
                            result.error.isNotEmpty() -> getString(R.string.status_failed, result.error)
                            result.outcome == PreviewPlayer.Outcome.NO_VOICE -> getString(R.string.voice_none)
                            else -> getString(R.string.status_failed_plain)
                        }
                        status.text = said
                        announce(said)
                    }
                }
            }
        }, "brailab-preview").start()
    }

    private fun announce(text: String) {
        try { status.announceForAccessibility(text) } catch (e: Throwable) { /* a courtesy, never a failure */ }
    }

    private fun openTtsSettings() {
        for (i in listOf(Intent("com.android.settings.TTS_SETTINGS"), Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS),
                         Intent(Settings.ACTION_SETTINGS))) {
            try { i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK); startActivity(i); return }
            catch (e: Exception) { /* try the next */ }
        }
        Toast.makeText(this, getString(R.string.no_settings), Toast.LENGTH_SHORT).show()
    }

    private fun installedVersion(): String =
        try { packageManager.getPackageInfo(packageName, 0).versionName ?: "?" } catch (e: Exception) { "?" }

    /** The version and the distribution notice, then every licence the APK carries (assets licenses/, staged by
     * build_android.sh).  A copy without them says so rather than failing. */
    private fun showAbout() {
        fun read(name: String): String? =
            try { assets.open("$LICENSES/$name").bufferedReader().use { it.readText() } } catch (e: IOException) { null }
        fun title(name: String) = name.removeSuffix(".txt").replace('-', ' ').replace('_', ' ')
        val files = try { assets.list(LICENSES).orEmpty().filter { it.endsWith(".txt") }.sorted() }
            catch (e: IOException) { emptyList() }
        val notice = read(DISTRIBUTION)
        val others = files.filter { it != DISTRIBUTION }
        val message = getString(R.string.about_version, installedVersion()) + "\n\n" +
            (notice ?: if (others.isEmpty()) getString(R.string.licences_none) else "").trim()
        val dialog = AlertDialog.Builder(this).setTitle(getString(R.string.about_heading)).setMessage(message.trim())
            .setPositiveButton(getString(R.string.close), null)
        if (others.isNotEmpty()) dialog.setNeutralButton(getString(R.string.licences_full)) { _, _ ->
            AlertDialog.Builder(this).setTitle(getString(R.string.licences_full))
                .setItems(others.map { title(it) }.toTypedArray()) { _, which ->
                    AlertDialog.Builder(this).setTitle(title(others[which]))
                        .setMessage(read(others[which]) ?: getString(R.string.licences_none))
                        .setPositiveButton(getString(R.string.close), null).show()
                }.setNegativeButton(getString(R.string.close), null).show()
        }
        dialog.show()
    }

    private companion object {
        const val TAG = "BrailabSettings"
        const val LICENSES = "licenses"
        const val DISTRIBUTION = "DISTRIBUTION.txt"
    }
}
