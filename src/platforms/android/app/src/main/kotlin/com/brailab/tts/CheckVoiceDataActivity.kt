// The framework fires ACTION_CHECK_TTS_DATA to ask whether the engine's voice data is usable.  The voices come with
// the app, so Hungarian is there whenever any voice can speak; with "Speak text of every language" on, the device's
// own language is reported too (BrailabLanguages.tags says why).  ISO-3 locales, not voice names.  MIT.
package com.brailab.tts

import android.app.Activity
import android.content.Intent
import android.os.Bundle
import android.speech.tts.TextToSpeech
import java.util.Locale
import java.util.MissingResourceException

class CheckVoiceDataActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val speaks = BrailabEngine.canSpeak(this)       // not the open itself: this is the UI thread
        val system = Locale.getDefault()
        val language = try { system.isO3Language } catch (e: MissingResourceException) { "" }
        val country = try { system.isO3Country } catch (e: MissingResourceException) { "" }
        val tags = BrailabLanguages.tags(BrailabSettings.snapshot(this).everyLanguage, language, country)
        val data = Intent().apply {
            putStringArrayListExtra(TextToSpeech.Engine.EXTRA_AVAILABLE_VOICES,
                                    ArrayList(if (speaks) tags else emptyList()))
            putStringArrayListExtra(TextToSpeech.Engine.EXTRA_UNAVAILABLE_VOICES,
                                    ArrayList(if (speaks) emptyList() else tags))
        }
        setResult(if (speaks) TextToSpeech.Engine.CHECK_VOICE_DATA_PASS
                  else TextToSpeech.Engine.CHECK_VOICE_DATA_FAIL, data)
        finish()
    }
}
