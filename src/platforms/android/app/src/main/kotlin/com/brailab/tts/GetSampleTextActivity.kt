// ACTION_GET_SAMPLE_TEXT: the phrase the system speaks when the user previews the engine in Settings.  Hungarian
// whatever language is asked for: it is the one language the voices speak.  MIT.
package com.brailab.tts

import android.app.Activity
import android.content.Intent
import android.os.Bundle
import android.speech.tts.TextToSpeech

class GetSampleTextActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val data = Intent().putExtra(TextToSpeech.Engine.EXTRA_SAMPLE_TEXT, getString(R.string.sample_text))
        setResult(TextToSpeech.LANG_AVAILABLE, data)
        finish()
    }
}
