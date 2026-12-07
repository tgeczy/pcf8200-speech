// The voice table as the app sees it: each row of the native table (BrailabNative.nativeVoice's tab-separated line)
// parsed, the name Android knows it by, and the choices made from the rows -- which voices are offered, which voice
// a request gets, and what furcsa and "bright" a say is asked for.
//
// The native table lists the BraiLab PC four times: plain, furcsa, bright, and both.  Here only the plain voices
// are VOICES (the BraiLab PC and, where the build has it, the software reconstruction); furcsa and the sound are
// SETTINGS of the app, handed to the native side on top of the plain row, and only for a voice that has such
// forms.  One function, offered(), is what Android is told everywhere: the voice list, a name's validity, the
// default voice for a language, the picker.
//
// Nothing here touches Android or the native library: the rows come in as strings, so the JVM tests (src/test) run
// it as it is.  MIT.
package com.brailab.tts

/** One row of the native voice table.  `why`: why it is not available ("" when it is). */
data class VoiceRow(val index: Int, val id: String, val name: String, val nameHu: String, val lang: String,
                    val available: Boolean, val furcsa: Boolean, val bright: Boolean, val why: String) {
    /** The name Android, and a screen reader that stores its choice, knows this voice by.  Kept for good. */
    val androidName: String get() = BrailabVoices.androidName(id, lang)

    /** The name a person reads: the table's Hungarian one in a Hungarian interface, else its English one. */
    fun label(hungarian: Boolean): String = if (hungarian && nameHu.isNotEmpty()) nameHu else name
}

object BrailabVoices {
    /** The voice a new installation speaks with: the BraiLab PC as it was. */
    const val DEFAULT_ID = "brailab:pc"

    /** The sound setting, which is nativeSay's and nativeSampleRate's `bright` on a plain row: the chip's own
     * 10 kHz; bright, 48 kHz with the hiss carried on above 5 kHz; bright with the vowels' mirror images
     * (experimental). */
    const val SOUND_ORIGINAL = 0
    const val SOUND_BRIGHT = 1
    const val SOUND_IMAGES = 2

    /**
     * Row `index` from nativeVoice's line: "id\tEnglish name\tHungarian name\tlanguage\tavailable\tfurcsa\tbright\twhy".
     * Null for "" (outside the table) or a line without an id.  A line cut short -- the table asked before the
     * voices were opened -- is a row that is not available.
     */
    fun parse(index: Int, line: String): VoiceRow? {
        if (line.isEmpty()) return null
        val f = line.split('\t')
        val id = f[0].trim()
        if (id.isEmpty()) return null
        fun text(i: Int) = f.getOrNull(i)?.trim().orEmpty()
        fun flag(i: Int) = text(i) == "1"
        val name = text(1).ifEmpty { id }
        // the reason may itself hold a tab: everything after the seventh field is the reason
        val why = if (f.size > 7) f.subList(7, f.size).joinToString(" ").trim() else ""
        return VoiceRow(index, id, name, text(2), text(3).ifEmpty { "hu" }, flag(4), flag(5), flag(6), why)
    }

    /** Every row of a table of `count` voices, `line(i)` being nativeVoice(i). */
    fun table(count: Int, line: (Int) -> String): List<VoiceRow> =
        (0 until count).mapNotNull { parse(it, line(it)) }

    /** The language tag at the head of a voice's Android name: "hu" is Hungary's Hungarian, "hu-HU". */
    fun localeTag(lang: String): String {
        val parts = lang.trim().split('-', '_').filter { it.isNotEmpty() }
        val language = parts.getOrNull(0)?.lowercase().orEmpty().ifEmpty { "hu" }
        val region = parts.getOrNull(1)?.uppercase() ?: if (language == "hu") "HU" else null
        return if (region == null) language else "$language-$region"
    }

    /** "brailab:pc-bright" -> "hu-HU-brailab-pc-bright": the locale, then the id with nothing but letters, digits
     * and hyphens in it. */
    fun androidName(id: String, lang: String): String {
        val tail = id.lowercase().map { if (it in 'a'..'z' || it in '0'..'9') it else '-' }.joinToString("")
            .replace(Regex("-+"), "-").trim('-')
        return localeTag(lang) + "-" + tail
    }

    /** A row that is another voice's furcsa or bright form: a setting here, never a voice of its own. */
    fun isVariant(row: VoiceRow): Boolean = row.furcsa || row.bright

    /** The voices Android is offered and a person can choose: the plain ones that can speak. */
    fun offered(rows: List<VoiceRow>): List<VoiceRow> = rows.filter { it.available && !isVariant(it) }

    /** The forms of `voice` in the table: the rows named after it ("brailab:pc-bright" after "brailab:pc"). */
    private fun forms(rows: List<VoiceRow>, voice: VoiceRow): List<VoiceRow> =
        rows.filter { isVariant(it) && it.id.startsWith(voice.id + "-") }

    /** The offered voice a row stands for: itself, or for a furcsa or bright form the plain voice it is a form of
     * (an id or a name stored by an earlier copy of the app, which listed the forms as voices). */
    private fun plain(rows: List<VoiceRow>, row: VoiceRow?): VoiceRow? {
        if (row == null) return null
        val voices = offered(rows)
        return voices.firstOrNull { it.id == row.id }
            ?: if (isVariant(row)) voices.filter { row.id.startsWith(it.id + "-") }.maxByOrNull { it.id.length }
               else null
    }

    /** Whether the furcsa setting, and the sound setting, mean anything for this voice: it has such a form. */
    fun takesFurcsa(rows: List<VoiceRow>, voice: VoiceRow?): Boolean =
        voice != null && forms(rows, voice).any { it.furcsa }

    fun takesSound(rows: List<VoiceRow>, voice: VoiceRow?): Boolean =
        voice != null && forms(rows, voice).any { it.bright }

    /** What a say with this voice asks of the native side: furcsa only where the voice has that form and the
     * setting is on; the sound setting only where the voice has a bright form, else the voice's own sound. */
    fun furcsa(rows: List<VoiceRow>, voice: VoiceRow, furcsaSetting: Boolean): Boolean =
        furcsaSetting && takesFurcsa(rows, voice)

    fun bright(rows: List<VoiceRow>, voice: VoiceRow, soundSetting: Int): Int =
        if (takesSound(rows, voice)) soundSetting.coerceIn(SOUND_ORIGINAL, SOUND_IMAGES) else SOUND_ORIGINAL

    /** The offered voice of that Android name; null when there is none (a name from another engine, or the
     * reconstruction's in a build without it). */
    fun byName(rows: List<VoiceRow>, name: String?): VoiceRow? =
        if (name.isNullOrEmpty()) null else plain(rows, rows.firstOrNull { it.androidName == name })

    /** The chosen voice when it can speak; otherwise the first that can; null when none can. */
    fun forId(rows: List<VoiceRow>, id: String?): VoiceRow? =
        plain(rows, rows.firstOrNull { it.id == id }) ?: offered(rows).firstOrNull()

    /**
     * The voice a request is spoken with.  `override` ("Use this voice in every app"): the one chosen in the app's
     * settings, whatever the request names -- a screen reader asks for a default once and then sends that name with
     * every utterance.  Off: the request's voice when it names one that can speak, else the chosen one.
     */
    fun choose(rows: List<VoiceRow>, chosenId: String?, override: Boolean, requestName: String?): VoiceRow? =
        if (override) forId(rows, chosenId) else byName(rows, requestName) ?: forId(rows, chosenId)
}
