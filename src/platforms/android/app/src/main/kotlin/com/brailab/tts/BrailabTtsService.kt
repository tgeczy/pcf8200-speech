// The system TTS service: TalkBack and every other app speak through here.  The request's rate and pitch go on top
// of the app's sliders (the native side maps them); its volume Android applies to its own audio track.  The audio
// streams to the framework block by block as the voice speaks, and a stop lands between blocks: the sink that
// carries the audio says "no more" and the say returns.  MIT.
package com.brailab.tts

import android.media.AudioFormat
import android.os.SystemClock
import android.speech.tts.SynthesisCallback
import android.speech.tts.SynthesisRequest
import android.speech.tts.TextToSpeech
import android.speech.tts.TextToSpeechService
import android.speech.tts.Voice
import android.util.Log
import java.util.Locale

class BrailabTtsService : TextToSpeechService() {

    @Volatile private var stopRequested = false
    @Volatile private var stopAt = 0L

    override fun onCreate() {
        super.onCreate()
        // Open the voices when the service binds, so the first utterance does not wait for it.
        Thread({ try { BrailabEngine.open(applicationContext) } catch (e: Throwable) {
            Log.e(TAG, "warm-up failed", e) } }, "brailab-warmup").start()
    }

    // BrailabLanguages: Hungarian, and -- with "Speak text of every language" on -- every other language as well,
    // read by the Hungarian voice, so a device set to another language is not left silent.
    private fun availability(lang: String?, country: String?): Int =
        BrailabLanguages.availability(lang, country, BrailabSettings.snapshot(this).everyLanguage)

    override fun onIsLanguageAvailable(lang: String?, country: String?, variant: String?): Int =
        availability(lang, country)

    override fun onGetLanguage(): Array<String> = BrailabLanguages.language()

    // Nothing to load: every voice speaks Hungarian, and the voice is chosen per request.
    override fun onLoadLanguage(lang: String?, country: String?, variant: String?): Int =
        availability(lang, country)

    override fun onGetVoices(): MutableList<Voice> = BrailabEngine.voices(this).map {
        Voice(it.androidName, Locale.forLanguageTag(BrailabVoices.localeTag(it.lang)), Voice.QUALITY_NORMAL,
              Voice.LATENCY_NORMAL, false, emptySet())
    }.toMutableList()

    override fun onIsValidVoiceName(name: String?): Int =
        if (BrailabEngine.voiceByName(this, name) != null) TextToSpeech.SUCCESS else TextToSpeech.ERROR

    override fun onLoadVoice(name: String?): Int = onIsValidVoiceName(name)

    // The chosen voice for every language the engine accepts, not only Hungarian: the client's setLanguage asks
    // for this name right after "available", and takes an empty one as "not supported".
    override fun onGetDefaultVoiceNameFor(lang: String?, country: String?, variant: String?): String? {
        val s = BrailabSettings.snapshot(this)
        return BrailabLanguages.defaultVoiceName(lang, country, s.everyLanguage, BrailabEngine.voiceFor(this, s.voice))
    }

    override fun onStop() {
        stopAt = SystemClock.elapsedRealtime()
        stopRequested = true                 // this service's utterance only: its own sink reads it
    }

    override fun onSynthesizeText(request: SynthesisRequest, callback: SynthesisCallback) {
        android.os.Process.setThreadPriority(android.os.Process.THREAD_PRIORITY_AUDIO)
        val text = request.charSequenceText?.toString() ?: ""
        // No voice at all (an APK without TALKHUN0.COM, or without its native library): nothing is installed.
        if (!BrailabEngine.open(this)) { callback.error(TextToSpeech.ERROR_NOT_INSTALLED_YET); return }
        val s = BrailabSettings.snapshot(this)

        // The voice chosen in the settings wins unless the user turned that off: a screen reader asks for a default
        // once and sends it every time.  The request's language is not looked at: every voice is Hungarian.
        val voice = BrailabVoices.choose(BrailabEngine.rows(this), s.voice, s.overrideVoice, request.voiceName)
        if (voice == null) { callback.error(TextToSpeech.ERROR_NOT_INSTALLED_YET); return }

        BrailabEngine.withEngine {
            val rate = BrailabEngine.sampleRate(voice, s)
            if (rate <= 0) {
                Log.w(TAG, "${voice.androidName} gave no sample rate")
                callback.error(TextToSpeech.ERROR_SYNTHESIS)
                return@withEngine
            }
            if (callback.start(rate, AudioFormat.ENCODING_PCM_16BIT, 1) != TextToSpeech.SUCCESS) return@withEngine
            if (text.isBlank()) { callback.done(); return@withEngine }
            // The framework's largest block, even; the native side wants room for at least 512 bytes, so a block
            // larger than the framework takes is handed on in pieces.
            val piece = minOf(8192, callback.maxBufferSize) and 1.inv()
            if (piece <= 0) { callback.error(TextToSpeech.ERROR_OUTPUT); return@withEngine }
            // Armed only now, when this utterance becomes the one a stop should end: a stop aimed at the previous
            // one can arrive while this one is being set up (the stale-stop guard).  A stop aimed at this one
            // before here is not lost: the framework has told its callback, and start or audioAvailable fails.
            stopRequested = false
            var total = 0
            val sink = object : BrailabNative.Sink {
                override fun audio(pcm: ByteArray, bytes: Int): Boolean {
                    try {
                        var off = 0
                        while (off < bytes) {
                            if (stopRequested) return false
                            val n = minOf(piece, bytes - off)
                            // false: the framework let go of this utterance
                            if (callback.audioAvailable(pcm, off, n) != TextToSpeech.SUCCESS) return false
                            off += n
                            total += n
                        }
                        return !stopRequested
                    } catch (e: Throwable) {       // nothing may be thrown back into the native say
                        Log.e(TAG, "the audio could not be handed on", e)
                        return false
                    }
                }
            }
            val said = BrailabEngine.say(voice, text, s, request.speechRate, request.pitch, maxOf(512, piece), sink)
            val now = SystemClock.elapsedRealtime()
            val late = if (stopRequested) " ${now - stopAt} ms after the stop" else ""
            // the request's rate and pitch (percent, 100 = normal): what TalkBack asks for, e.g. for a capital letter
            Log.i(TAG, "${voice.androidName}: ${total / 2} samples at $rate Hz, result ${said.code}$late, " +
                  "request rate ${request.speechRate} pitch ${request.pitch}")
            if (said.failed) {
                Log.w(TAG, "say failed: ${said.error}")
                callback.error(TextToSpeech.ERROR_SYNTHESIS)
                return@withEngine
            }
            // A stop is an interruption, not a failure: screen readers treat an error as a failed utterance.
            callback.done()
        }
    }

    private companion object { const val TAG = "BrailabTts" }
}
