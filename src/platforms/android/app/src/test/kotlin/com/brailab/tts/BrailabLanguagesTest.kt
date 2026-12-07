// BrailabLanguages on the JVM: what Android -- TalkBack, the system's text-to-speech settings, a notetaker's own
// screen reader -- is told about each language, with "Speak text of every language" on and off.  The answers must go
// together: a language called available must also get a default voice's name, or the client stays silent.  MIT.
package com.brailab.tts

import android.speech.tts.TextToSpeech
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class BrailabLanguagesTest {
    private val pc = VoiceRow(0, "brailab:pc", "BraiLab PC (PCF8200 emulation)", "BraiLab PC (PCF8200 emuláció)", "hu",
                              available = true, furcsa = false, bright = false, why = "")

    @Test fun hungarianIsThereEitherWay() {
        for (every in listOf(true, false)) {
            assertEquals(TextToSpeech.LANG_COUNTRY_AVAILABLE, BrailabLanguages.availability("hun", "HUN", every))
            assertEquals(TextToSpeech.LANG_COUNTRY_AVAILABLE, BrailabLanguages.availability("hu", "HU", every))
            assertEquals(TextToSpeech.LANG_COUNTRY_AVAILABLE, BrailabLanguages.availability("HUN", "hun", every))
            assertEquals(TextToSpeech.LANG_COUNTRY_AVAILABLE, BrailabLanguages.availability("hu-HU", "HUN", every))
            // the language without a country, or with another one: the language is there, that country is not
            assertEquals(TextToSpeech.LANG_AVAILABLE, BrailabLanguages.availability("hun", "", every))
            assertEquals(TextToSpeech.LANG_AVAILABLE, BrailabLanguages.availability("hun", null, every))
            assertEquals(TextToSpeech.LANG_AVAILABLE, BrailabLanguages.availability("hu", "ROU", every))
        }
    }

    @Test fun everyOtherLanguageIsAcceptedWhenTheSettingIsOn() {
        for ((lang, country) in listOf("eng" to "USA", "en" to "US", "eng" to "", "deu" to "DEU", "kor" to "KOR",
                                       "zzz" to "", "" to "", null to null))
            assertEquals("$lang-$country", TextToSpeech.LANG_AVAILABLE,
                         BrailabLanguages.availability(lang, country, everyLanguage = true))
    }

    @Test fun onlyHungarianWhenTheSettingIsOff() {
        for ((lang, country) in listOf("eng" to "USA", "en" to "US", "deu" to "DEU", "zzz" to "", "" to "",
                                       null to null, "hungarian" to "HUN"))
            assertEquals("$lang-$country", TextToSpeech.LANG_NOT_SUPPORTED,
                         BrailabLanguages.availability(lang, country, everyLanguage = false))
    }

    /** The client's setLanguage asks for the default voice's name right after "available", and an empty name is
     * "not supported": whatever language is accepted must get the chosen voice's name. */
    @Test fun anAcceptedLanguageAlwaysGetsAVoiceName() {
        for (every in listOf(true, false))
            for ((lang, country) in listOf("hun" to "HUN", "hu" to "", "eng" to "USA", "en" to "GB", "deu" to "DEU",
                                           "" to "")) {
                val accepted = BrailabLanguages.availability(lang, country, every) >= 0
                val name = BrailabLanguages.defaultVoiceName(lang, country, every, pc)
                assertEquals("$lang-$country, every language $every", accepted, name != null)
                if (accepted) assertEquals("hu-HU-brailab-pc", name)
            }
    }

    @Test fun aRequestWithoutALanguageGetsTheChosenVoice() {
        assertEquals("hu-HU-brailab-pc", BrailabLanguages.defaultVoiceName(null, null, false, pc))
        assertEquals("hu-HU-brailab-pc", BrailabLanguages.defaultVoiceName(null, null, true, pc))
    }

    @Test fun noVoiceNoName() {
        assertNull(BrailabLanguages.defaultVoiceName("hun", "HUN", true, null))
        assertNull(BrailabLanguages.defaultVoiceName("eng", "USA", false, pc))
    }

    @Test fun theEngineSpeaksHungarian() {
        assertArrayEquals(arrayOf("hun", "HUN", ""), BrailabLanguages.language())
        assertTrue(BrailabLanguages.isHungarian("hu"))
        assertTrue(BrailabLanguages.isHungarian("hun"))
        assertTrue(BrailabLanguages.isHungarian("hu_HU"))
        assertFalse(BrailabLanguages.isHungarian("hungarian"))
        assertFalse(BrailabLanguages.isHungarian("hr"))
        assertFalse(BrailabLanguages.isHungarian(null))
    }

    @Test fun checkVoiceDataListsTheDevicesLanguageOnlyWithTheSettingOn() {
        assertEquals(listOf("hun-HUN", "eng-USA"), BrailabLanguages.tags(true, "eng", "USA"))
        assertEquals(listOf("hun-HUN"), BrailabLanguages.tags(false, "eng", "USA"))
        assertEquals(listOf("hun-HUN", "eng"), BrailabLanguages.tags(true, "eng", ""))
        // a Hungarian device: once, and another country's Hungarian whatever the setting
        assertEquals(listOf("hun-HUN"), BrailabLanguages.tags(true, "hun", "HUN"))
        assertEquals(listOf("hun-HUN"), BrailabLanguages.tags(false, "hu", "HU"))
        assertEquals(listOf("hun-HUN", "hun-ROU"), BrailabLanguages.tags(false, "hun", "ROU"))
        // a device whose language has no code
        assertEquals(listOf("hun-HUN"), BrailabLanguages.tags(true, "", ""))
        assertEquals(listOf("hun-HUN"), BrailabLanguages.tags(true, null, null))
    }
}
