// BrailabVoices on the JVM: the native table's lines parsed, the names Android knows the voices by, which voice a
// request gets, and when a say asks for the mirror images.  The native library is never loaded: the lines are
// written here in the form cpp/bla_jni.c's nativeVoice prints them ("%s\t%s\t%s\t%s\t%d\t%d\t%d\t%s": id, name,
// Hungarian name, language, available, furcsa, bright, why), the names as src/voices/csrc/brailab_voices.c has
// them; the reasons are examples.  MIT.
package com.brailab.tts

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class BrailabVoicesTest {
    private companion object {
        /** The table of a build with the plug-in (`tts` true) or without it. */
        fun lines(tts: Boolean) = listOf(
            "brailab:pc\tBraiLab PC (PCF8200 emulation)\tBraiLab PC (PCF8200 emuláció)\thu\t1\t0\t0\t",
            "brailab:pc-furcsa\tBraiLab PC (PCF8200 emulation, furcsa)\tBraiLab PC (PCF8200 emuláció, furcsa hang)\thu\t1\t1\t0\t",
            "brailab:pc-bright\tBraiLab PC (PCF8200 emulation, bright)\tBraiLab PC (PCF8200 emuláció, fényes)\thu\t1\t0\t1\t",
            "brailab:pc-bright-furcsa\tBraiLab PC (PCF8200 emulation, bright, furcsa)\tBraiLab PC (PCF8200 emuláció, fényes, furcsa hang)\thu\t1\t1\t1\t",
            "brailab:tts\tBraiLab (software reconstruction)\tBraiLab (szoftveres rekonstrukció)\thu\t" +
                (if (tts) "1\t0\t0\t" else "0\t0\t0\tthis build has no plug-in"))

        fun table(tts: Boolean) = lines(tts).let { l -> BrailabVoices.table(l.size) { l[it] } }
    }

    @Test fun aLineIsARow() {
        val rows = table(tts = false)
        assertEquals(5, rows.size)
        assertEquals(VoiceRow(2, "brailab:pc-bright", "BraiLab PC (PCF8200 emulation, bright)",
                              "BraiLab PC (PCF8200 emuláció, fényes)", "hu", available = true, furcsa = false,
                              bright = true, why = ""), rows[2])
        assertEquals(listOf(0, 1, 2, 3, 4), rows.map { it.index })
        assertEquals(listOf(false, true, false, true, false), rows.map { it.furcsa })
        assertEquals(listOf(false, false, true, true, false), rows.map { it.bright })
        assertFalse(rows[4].available)
        assertEquals("this build has no plug-in", rows[4].why)
    }

    @Test fun outsideTheTableIsNoRow() {
        assertNull(BrailabVoices.parse(9, ""))
        assertNull(BrailabVoices.parse(0, "\tname only\t\thu\t1\t0\t0\t"))
        // the table is as long as its rows: an index that gives "" is left out, the others keep their own index
        val rows = BrailabVoices.table(3) { if (it == 1) "" else lines(false)[it] }
        assertEquals(listOf(0, 2), rows.map { it.index })
    }

    @Test fun beforeTheOpenNoRowCanSpeak() {
        // nativeVoice before nativeOpen: the row's own fields, not available, "not opened"
        val row = BrailabVoices.parse(2, "brailab:pc-bright\tBraiLab PC (PCF8200 emulation, bright)\t" +
                                         "BraiLab PC (PCF8200 emuláció, fényes)\thu\t0\t0\t1\tnot opened")!!
        assertFalse(row.available)
        assertTrue(row.bright)
        assertEquals("not opened", row.why)
        assertNull(BrailabVoices.forId(listOf(row), "brailab:pc-bright"))
    }

    @Test fun aLineCutShortIsARowThatCannotSpeak() {
        // not what the native side prints today: a shorter line must still never be a voice that is offered
        val row = BrailabVoices.parse(0, "brailab:pc\tBraiLab PC (PCF8200 emulation)\tBraiLab PC (PCF8200 emuláció)")!!
        assertEquals("brailab:pc", row.id)
        assertFalse(row.available)
        assertFalse(row.furcsa)
        assertFalse(row.bright)
        assertEquals("hu", row.lang)
        assertEquals("", row.why)
        // an id alone: named by its id
        assertEquals("brailab:x", BrailabVoices.parse(0, "brailab:x")!!.name)
    }

    @Test fun aReasonMayHoldATab() {
        val row = BrailabVoices.parse(4, "brailab:tts\tA\tB\thu\t0\t0\t0\tcannot open\tlibbrailab_tts.so")!!
        assertEquals("cannot open libbrailab_tts.so", row.why)
    }

    @Test fun theNameAndroidKnowsAVoiceBy() {
        assertEquals("hu-HU-brailab-pc", BrailabVoices.androidName("brailab:pc", "hu"))
        assertEquals("hu-HU-brailab-pc-bright", BrailabVoices.androidName("brailab:pc-bright", "hu"))
        assertEquals("hu-HU-brailab-pc-bright-furcsa", BrailabVoices.androidName("brailab:pc-bright-furcsa", "hu"))
        assertEquals("hu-HU-brailab-tts", BrailabVoices.androidName("brailab:tts", "hu"))
        // nothing but letters, digits and hyphens, whatever a registered engine calls its row
        assertEquals("hu-HU-other-voice-2", BrailabVoices.androidName("Other:Voice_2!", "hu"))
        assertEquals("hu-HU-brailab-pc", BrailabVoices.androidName("brailab:pc", "hu-HU"))
        assertEquals("sk-brailab-x", BrailabVoices.androidName("brailab:x", "sk"))
        assertEquals("pt-BR-brailab-x", BrailabVoices.androidName("brailab:x", "pt_br"))
        // every row's name is its own
        val names = table(true).map { it.androidName }
        assertEquals(names.size, names.toSet().size)
    }

    @Test fun onlyVoicesThatCanSpeakAreOffered() {
        assertEquals(listOf("brailab:pc", "brailab:pc-furcsa", "brailab:pc-bright", "brailab:pc-bright-furcsa"),
                     BrailabVoices.available(table(tts = false)).map { it.id })
        assertEquals(5, BrailabVoices.available(table(tts = true)).size)
        assertNull(BrailabVoices.byName(table(tts = false), "hu-HU-brailab-tts"))
        assertEquals("brailab:tts", BrailabVoices.byName(table(tts = true), "hu-HU-brailab-tts")?.id)
        assertNull(BrailabVoices.byName(table(true), null))
        assertNull(BrailabVoices.byName(table(true), ""))
        assertNull(BrailabVoices.byName(table(true), "en-us-x-sfg-local"))
    }

    @Test fun theChosenVoiceOrTheFirstThatCanSpeak() {
        assertEquals("brailab:pc-bright", BrailabVoices.forId(table(false), "brailab:pc-bright")?.id)
        // the reconstruction chosen in a build with it, then the app replaced by one without: the BraiLab PC
        assertEquals("brailab:pc", BrailabVoices.forId(table(false), "brailab:tts")?.id)
        assertEquals("brailab:tts", BrailabVoices.forId(table(true), "brailab:tts")?.id)
        assertEquals("brailab:pc", BrailabVoices.forId(table(false), "no such voice")?.id)
        assertEquals("brailab:pc", BrailabVoices.forId(table(false), null)?.id)
        assertNull(BrailabVoices.forId(emptyList(), "brailab:pc"))
        // no emulated voice (no TALKHUN0.COM), the plug-in alone: the plug-in's
        val pluginOnly = table(true).map { if (it.id == "brailab:tts") it else it.copy(available = false) }
        assertEquals("brailab:tts", BrailabVoices.forId(pluginOnly, "brailab:pc")?.id)
    }

    @Test fun theSettingsVoiceWinsWhileTheOverrideIsOn() {
        val rows = table(tts = false)
        assertEquals("brailab:pc-furcsa",
                     BrailabVoices.choose(rows, "brailab:pc-furcsa", true, "hu-HU-brailab-pc-bright")?.id)
        // off: the request's voice when it names one that can speak, else the settings'
        assertEquals("brailab:pc-bright",
                     BrailabVoices.choose(rows, "brailab:pc-furcsa", false, "hu-HU-brailab-pc-bright")?.id)
        assertEquals("brailab:pc-furcsa", BrailabVoices.choose(rows, "brailab:pc-furcsa", false, null)?.id)
        assertEquals("brailab:pc-furcsa", BrailabVoices.choose(rows, "brailab:pc-furcsa", false, "")?.id)
        assertEquals("brailab:pc-furcsa",
                     BrailabVoices.choose(rows, "brailab:pc-furcsa", false, "hu-HU-brailab-tts")?.id)
        assertEquals("brailab:pc-furcsa", BrailabVoices.choose(rows, "brailab:pc-furcsa", false, "en-US-language")?.id)
        assertNull(BrailabVoices.choose(emptyList(), "brailab:pc", false, "hu-HU-brailab-pc"))
    }

    @Test fun mirrorImagesOnlyOnABrightRow() {
        val rows = table(tts = true)
        for (row in rows) {
            assertEquals(row.id, 0, BrailabVoices.brightMode(row, mirrorImages = false))
            assertEquals(row.id, if (row.bright) 2 else 0, BrailabVoices.brightMode(row, mirrorImages = true))
        }
        assertEquals(listOf(0, 0, 2, 2, 0), rows.map { BrailabVoices.brightMode(it, true) })
    }

    @Test fun theLabelFollowsTheInterfaceLanguage() {
        val row = table(false)[2]
        assertEquals("BraiLab PC (PCF8200 emulation, bright)", row.label(hungarian = false))
        assertEquals("BraiLab PC (PCF8200 emuláció, fényes)", row.label(hungarian = true))
        // a row without a Hungarian name keeps its English one
        assertEquals("Other", row.copy(name = "Other", nameHu = "").label(hungarian = true))
        assertTrue(row.androidName.startsWith("hu-HU-"))
    }
}
