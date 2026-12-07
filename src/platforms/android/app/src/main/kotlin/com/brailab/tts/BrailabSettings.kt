// The app's settings, in device-protected storage so the service can read them before the phone is first unlocked
// after a restart (the service is directBootAware).  The scales are the NVDA add-on's: rate, pitch and volume
// 0-100, where 50, 50 and 90 are the voice as the add-on has it; intonation on.  MIT.
package com.brailab.tts

import android.content.Context
import android.content.SharedPreferences

object BrailabSettings {
    private const val PREFS = "brailab"
    const val VOICE = "voice"                    // a voice's id from the native table: "brailab:pc"
    const val RATE = "rate"
    const val PITCH = "pitch"
    const val VOLUME = "volume"
    const val INTONATION = "intonation"
    const val FURCSA = "furcsa"                  // the weird voice, where the chosen voice has one
    const val SOUND = "sound"                    // BrailabVoices.SOUND_*: original, bright, bright with mirror images
    const val OVERRIDE_VOICE = "override_voice"  // "Use this voice in every app"
    const val EVERY_LANGUAGE = "every_language"  // "Speak text of every language" (BrailabLanguages.kt)

    const val DEFAULT_RATE = 50
    const val DEFAULT_PITCH = 50
    const val DEFAULT_VOLUME = 90
    const val MAX = 100

    /** The context whose files and preferences are there before the first unlock. */
    fun protectedContext(ctx: Context): Context =
        if (ctx.isDeviceProtectedStorage) ctx else ctx.createDeviceProtectedStorageContext()

    fun prefs(ctx: Context): SharedPreferences =
        protectedContext(ctx).getSharedPreferences(PREFS, Context.MODE_PRIVATE)

    /** Read together once per utterance. */
    data class Snapshot(val voice: String = BrailabVoices.DEFAULT_ID, val rate: Int = DEFAULT_RATE,
                        val pitch: Int = DEFAULT_PITCH, val volume: Int = DEFAULT_VOLUME,
                        val intonation: Boolean = true, val furcsa: Boolean = false,
                        val sound: Int = BrailabVoices.SOUND_ORIGINAL,
                        val overrideVoice: Boolean = true, val everyLanguage: Boolean = true)

    /** A snapshot from stored values as they are: each slider held to 0-100, a voice never chosen (or stored
     * empty) the default one.  No Android in it, so the JVM tests run it. */
    fun clamped(voice: String?, rate: Int, pitch: Int, volume: Int, intonation: Boolean, furcsa: Boolean,
                sound: Int, overrideVoice: Boolean, everyLanguage: Boolean): Snapshot =
        Snapshot(voice?.trim().orEmpty().ifEmpty { BrailabVoices.DEFAULT_ID },
                 rate.coerceIn(0, MAX), pitch.coerceIn(0, MAX), volume.coerceIn(0, MAX),
                 intonation, furcsa, sound.coerceIn(BrailabVoices.SOUND_ORIGINAL, BrailabVoices.SOUND_IMAGES),
                 overrideVoice, everyLanguage)

    fun snapshot(ctx: Context): Snapshot {
        val p = prefs(ctx)
        // a value of another type under a key (a restored backup of another version) is the default, never a crash
        fun int(key: String, default: Int) = try { p.getInt(key, default) } catch (e: ClassCastException) { default }
        fun flag(key: String, default: Boolean) =
            try { p.getBoolean(key, default) } catch (e: ClassCastException) { default }
        val voice = try { p.getString(VOICE, null) } catch (e: ClassCastException) { null }
        return clamped(voice, int(RATE, DEFAULT_RATE), int(PITCH, DEFAULT_PITCH), int(VOLUME, DEFAULT_VOLUME),
                       flag(INTONATION, true), flag(FURCSA, false), int(SOUND, BrailabVoices.SOUND_ORIGINAL),
                       flag(OVERRIDE_VOICE, true),
                       flag(EVERY_LANGUAGE, true))
    }
}
