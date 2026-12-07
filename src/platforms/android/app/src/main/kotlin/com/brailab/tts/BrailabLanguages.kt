// What the engine tells Android about languages -- the system's text-to-speech settings, TalkBack, a notetaker's own
// screen reader.  Every BraiLab voice speaks Hungarian and nothing else, so Hungarian is the one language it has.
//
// But a Hungarian-only answer leaves a device set to another language silent: the framework's client asks
// "is English available?" before it speaks (TextToSpeech.setLanguage: isLanguageAvailable, then
// getDefaultVoiceNameFor, then loadVoice), a refusal there fails the whole request, and the person hears nothing --
// on a notetaker running in English, not even the way to this app's settings.  So with "Speak text of every
// language" on (the default) every other language is answered "available" too, and its text is then read by the
// Hungarian voice, with Hungarian letter sounds: wrong for the language, but audible.  With it off, only Hungarian
// is offered and Android is free to send other languages to another engine.
//
// Nothing here touches a Context or the native library, so the JVM tests (src/test) run it as it is.  MIT.
package com.brailab.tts

import android.speech.tts.TextToSpeech

object BrailabLanguages {
    /** Hungarian, Hungary: ISO 639-2 and ISO 3166 alpha-3, as the framework asks after them. */
    const val LANGUAGE = "hun"
    const val COUNTRY = "HUN"

    /** A request's language as its bare lower-case code: "hu-HU", "HUN", " hu " alike; "" when it names none. */
    private fun code(lang: String?): String =
        lang?.trim()?.lowercase()?.substringBefore('-')?.substringBefore('_').orEmpty()

    /** "hu" or "hun", with or without a region. */
    fun isHungarian(lang: String?): Boolean = code(lang).let { it == "hu" || it == LANGUAGE }

    private fun isHungary(country: String?): Boolean =
        country?.trim()?.uppercase().let { it == "HU" || it == COUNTRY }

    /**
     * onIsLanguageAvailable's and onLoadLanguage's answer.  Hungarian: LANG_COUNTRY_AVAILABLE for Hungary's,
     * LANG_AVAILABLE with no country or another one (the language is there, that country's variety is not).  Any
     * other language, and a request that names none: LANG_AVAILABLE when `everyLanguage` is on -- the Hungarian
     * voice reads it (see the top of this file) -- else LANG_NOT_SUPPORTED.
     */
    fun availability(lang: String?, country: String?, everyLanguage: Boolean): Int = when {
        isHungarian(lang) ->
            if (isHungary(country)) TextToSpeech.LANG_COUNTRY_AVAILABLE else TextToSpeech.LANG_AVAILABLE
        everyLanguage -> TextToSpeech.LANG_AVAILABLE
        else -> TextToSpeech.LANG_NOT_SUPPORTED
    }

    /**
     * onGetDefaultVoiceNameFor's answer: the chosen voice's name for every language `availability` accepts, and
     * for a request that names no language at all.  It must go with `availability`: the client treats an empty
     * name after "available" as "not supported", and stays silent.  Null: the language is refused, or no voice
     * can speak.
     */
    fun defaultVoiceName(lang: String?, country: String?, everyLanguage: Boolean, chosen: VoiceRow?): String? =
        if (lang != null && availability(lang, country, everyLanguage) < 0) null else chosen?.androidName

    /** onGetLanguage: the voices' language, as {language, country, variant}. */
    fun language(): Array<String> = arrayOf(LANGUAGE, COUNTRY, "")

    /**
     * CheckVoiceData's available languages ("hun-HUN").  With `everyLanguage` on, the device's own language too
     * ("eng-USA", its ISO-3 codes as the caller got them from the system locale): the system's text-to-speech
     * settings refuse to play their sample, and report "language not supported", unless the device's language is in
     * this list -- whatever onIsLanguageAvailable says.  A device set to Hungarian of another country ("hun-ROU")
     * is listed either way: that is Hungarian.
     */
    fun tags(everyLanguage: Boolean, systemLanguage: String?, systemCountry: String?): List<String> {
        val own = "$LANGUAGE-$COUNTRY"
        val hungarian = isHungarian(systemLanguage)
        val lang = if (hungarian) LANGUAGE else code(systemLanguage)
        if (lang.isEmpty() || !(everyLanguage || hungarian)) return listOf(own)
        val country = if (isHungary(systemCountry)) COUNTRY else systemCountry?.trim()?.uppercase().orEmpty()
        return listOf(own, if (country.isEmpty()) lang else "$lang-$country").distinct()
    }
}
