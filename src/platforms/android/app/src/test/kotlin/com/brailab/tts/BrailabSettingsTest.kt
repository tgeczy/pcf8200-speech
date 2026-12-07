// BrailabSettings on the JVM: the defaults a new installation speaks with, and stored values held to their scales
// before they reach the native side.  MIT.
package com.brailab.tts

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class BrailabSettingsTest {
    private fun clamped(voice: String? = null, rate: Int = 50, pitch: Int = 50, volume: Int = 90) =
        BrailabSettings.clamped(voice, rate, pitch, volume, intonation = true, furcsa = false, sound = 0,
                                overrideVoice = true, everyLanguage = true)

    @Test fun theDefaults() {
        val s = BrailabSettings.Snapshot()
        assertEquals("brailab:pc", s.voice)
        assertEquals(50, s.rate)
        assertEquals(50, s.pitch)
        assertEquals(90, s.volume)
        assertTrue(s.intonation)
        assertFalse(s.furcsa)
        assertEquals(0, s.sound)
        assertTrue(s.overrideVoice)
        assertTrue(s.everyLanguage)
        // nothing stored is the defaults
        assertEquals(s, clamped())
    }

    @Test fun theSlidersStayOnTheirScales() {
        assertEquals(0, clamped(rate = -1).rate)
        assertEquals(100, clamped(rate = 101).rate)
        assertEquals(0, clamped(pitch = Int.MIN_VALUE).pitch)
        assertEquals(100, clamped(pitch = Int.MAX_VALUE).pitch)
        assertEquals(0, clamped(volume = -5).volume)
        assertEquals(100, clamped(volume = 200).volume)
        for (v in listOf(0, 1, 50, 99, 100)) {
            assertEquals(v, clamped(rate = v).rate)
            assertEquals(v, clamped(pitch = v).pitch)
            assertEquals(v, clamped(volume = v).volume)
        }
    }

    @Test fun aVoiceNeverChosenIsTheBrailabPc() {
        assertEquals("brailab:pc", clamped(voice = null).voice)
        assertEquals("brailab:pc", clamped(voice = "").voice)
        assertEquals("brailab:pc", clamped(voice = "   ").voice)
        assertEquals("brailab:pc-bright", clamped(voice = "brailab:pc-bright").voice)
        assertEquals("brailab:tts", clamped(voice = " brailab:tts ").voice)
    }

    @Test fun theSwitchesPassThrough() {
        val s = BrailabSettings.clamped("brailab:pc", 50, 50, 90, intonation = false, furcsa = true, sound = 2,
                                        overrideVoice = false, everyLanguage = false)
        assertFalse(s.intonation)
        assertTrue(s.furcsa)
        assertEquals(2, s.sound)
        // a stored sound off its scale is held to it
        assertEquals(2, BrailabSettings.clamped(null, 50, 50, 90, true, false, 9, true, true).sound)
        assertEquals(0, BrailabSettings.clamped(null, 50, 50, 90, true, false, -3, true, true).sound)
        assertFalse(s.overrideVoice)
        assertFalse(s.everyLanguage)
    }
}
