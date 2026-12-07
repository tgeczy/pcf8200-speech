// BrailabVoices on the JVM: the native table's lines parsed, the names Android knows the voices by, which voice a
// request gets, and what a say asks of furcsa and the sound.  The native library is never loaded: the lines are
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

    @Test fun onlyThePlainVoicesThatCanSpeakAreOffered() {
        assertEquals(listOf("brailab:pc"), BrailabVoices.offered(table(tts = false)).map { it.id })
        assertEquals(listOf("brailab:pc", "brailab:tts"), BrailabVoices.offered(table(tts = true)).map { it.id })
        assertNull(BrailabVoices.byName(table(tts = false), "hu-HU-brailab-tts"))
        assertEquals("brailab:tts", BrailabVoices.byName(table(tts = true), "hu-HU-brailab-tts")?.id)
        assertNull(BrailabVoices.byName(table(true), null))
        assertNull(BrailabVoices.byName(table(true), ""))
        assertNull(BrailabVoices.byName(table(true), "en-us-x-sfg-local"))
        // no emulated voice at all: its forms are not offered in its place
        val pluginOnly = table(true).map { if (it.id == "brailab:tts") it else it.copy(available = false) }
        assertEquals(listOf("brailab:tts"), BrailabVoices.offered(pluginOnly).map { it.id })
    }

    @Test fun aFormStoredByAnEarlierCopyIsItsPlainVoice() {
        // an earlier copy of the app listed the furcsa and bright forms as voices: their ids and names still work
        for (tts in listOf(false, true)) {
            val rows = table(tts)
            for (id in listOf("brailab:pc-furcsa", "brailab:pc-bright", "brailab:pc-bright-furcsa")) {
                assertEquals(id, "brailab:pc", BrailabVoices.forId(rows, id)?.id)
                assertEquals(id, "brailab:pc", BrailabVoices.byName(rows, BrailabVoices.androidName(id, "hu"))?.id)
            }
        }
        // a form whose plain voice cannot speak stands for nothing
        val broken = table(true).map { if (it.id == "brailab:pc") it.copy(available = false) else it }
        assertNull(BrailabVoices.byName(broken, "hu-HU-brailab-pc-bright"))
        assertEquals("brailab:tts", BrailabVoices.forId(broken, "brailab:pc-bright")?.id)
    }

    /** What Android's setLanguage needs: the default voice's name must be one of the voices listed, whatever the
     * settings hold -- else the client takes the language as unsupported and a screen reader is silent. */
    @Test fun theDefaultVoiceIsAlwaysOneOfTheVoicesListed() {
        val stored = listOf("brailab:pc", "brailab:pc-furcsa", "brailab:pc-bright", "brailab:pc-bright-furcsa",
                            "brailab:tts", "", "no such voice", null)
        for (tts in listOf(false, true)) {
            val rows = table(tts)
            val listed = BrailabVoices.offered(rows).map { it.androidName }
            assertTrue(listed.isNotEmpty())
            for (id in stored) {
                val default = BrailabVoices.forId(rows, id)
                assertTrue("$id, tts=$tts", default != null && default.androidName in listed)
                // every name the service lists is a valid name, and loads
                for (name in listed) assertEquals(name, BrailabVoices.byName(rows, name)?.androidName)
                for (override in listOf(true, false))
                    for (asked in listed + listOf(null, "", "hu-HU-brailab-pc-bright", "en-US-language")) {
                        val voice = BrailabVoices.choose(rows, id, override, asked)
                        assertTrue("$id $override $asked", voice != null && voice.androidName in listed)
                    }
            }
        }
    }

    @Test fun furcsaAndTheSoundAreSettingsOfAVoiceThatHasSuchForms() {
        val rows = table(tts = true)
        val pc = rows[0]
        val tts = rows[4]
        assertTrue(BrailabVoices.takesFurcsa(rows, pc))
        assertTrue(BrailabVoices.takesSound(rows, pc))
        assertFalse(BrailabVoices.takesFurcsa(rows, tts))
        assertFalse(BrailabVoices.takesSound(rows, tts))
        assertFalse(BrailabVoices.takesFurcsa(rows, null))
        assertFalse(BrailabVoices.takesSound(rows, null))
        // what the native side is asked: the settings on the BraiLab PC, nothing on the reconstruction
        assertTrue(BrailabVoices.furcsa(rows, pc, true))
        assertFalse(BrailabVoices.furcsa(rows, pc, false))
        assertFalse(BrailabVoices.furcsa(rows, tts, true))
        assertEquals(listOf(0, 1, 2), listOf(0, 1, 2).map { BrailabVoices.bright(rows, pc, it) })
        assertEquals(listOf(0, 0, 0), listOf(0, 1, 2).map { BrailabVoices.bright(rows, tts, it) })
        assertEquals(2, BrailabVoices.bright(rows, pc, 7))          // a stored value off its scale
        assertEquals(0, BrailabVoices.bright(rows, pc, -1))
        // The options follow the voice that SPEAKS, not the one chosen: the reconstruction chosen, the override
        // off, an app asking for the BraiLab PC by name -- that say takes the settings; one for the
        // reconstruction never does.
        val asked = BrailabVoices.choose(rows, "brailab:tts", false, "hu-HU-brailab-pc")!!
        assertEquals("brailab:pc", asked.id)
        assertTrue(BrailabVoices.furcsa(rows, asked, true))
        assertEquals(1, BrailabVoices.bright(rows, asked, 1))
        val own = BrailabVoices.choose(rows, "brailab:tts", true, "hu-HU-brailab-pc")!!
        assertEquals("brailab:tts", own.id)
        assertFalse(BrailabVoices.furcsa(rows, own, true))
        assertEquals(0, BrailabVoices.bright(rows, own, 2))
    }

    @Test fun theChosenVoiceOrTheFirstThatCanSpeak() {
        assertEquals("brailab:pc", BrailabVoices.forId(table(false), "brailab:pc-bright")?.id)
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
        val rows = table(tts = true)
        assertEquals("brailab:tts", BrailabVoices.choose(rows, "brailab:tts", true, "hu-HU-brailab-pc")?.id)
        // off: the request's voice when it names one that can speak, else the settings'
        assertEquals("brailab:pc", BrailabVoices.choose(rows, "brailab:tts", false, "hu-HU-brailab-pc")?.id)
        assertEquals("brailab:tts", BrailabVoices.choose(rows, "brailab:tts", false, null)?.id)
        assertEquals("brailab:tts", BrailabVoices.choose(rows, "brailab:tts", false, "")?.id)
        assertEquals("brailab:tts", BrailabVoices.choose(rows, "brailab:tts", false, "en-US-language")?.id)
        // the reconstruction asked for by name in a build without it: the settings' voice
        assertEquals("brailab:pc", BrailabVoices.choose(table(false), "brailab:pc", false, "hu-HU-brailab-tts")?.id)
        assertNull(BrailabVoices.choose(emptyList(), "brailab:pc", false, "hu-HU-brailab-pc"))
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
