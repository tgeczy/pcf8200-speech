// Raw JNI binding to libbrailabspeech.so (cpp/bla_jni.c): the BraiLab voice table (src/voices/csrc/brailab_voices.h)
// -- the BraiLab PC's own program on an emulated 8086 through a model of its PCF8200 chip, and, in a build that
// carries its plug-in, the later software voice -- the same C the Linux module and the NVDA add-on's library are
// built from.  Not thread-safe: BrailabEngine serialises every call.
package com.brailab.tts

object BrailabNative {
    init {
        System.loadLibrary("brailabspeech")
    }

    /** Loads the library, if nothing has yet. */
    fun load() {}

    /** What a say's audio goes to, block by block: 16-bit mono PCM, little-endian, `bytes` of `pcm` filled.
     * Return false to stop the utterance. */
    interface Sink {
        fun audio(pcm: ByteArray, bytes: Int): Boolean
    }

    /**
     * Opens the voices, once per process (later calls keep the first and return true).
     * @param talkhun TALKHUN0.COM's bytes, or null: no emulated voice
     * @param plugin the reconstruction's library by its bare name ("libbrailab_tts.so"), or null: this build has none
     * @param dataDir the folder the plug-in's two data files were copied to
     * @return false only when out of memory
     */
    external fun nativeOpen(talkhun: ByteArray?, plugin: String?, dataDir: String): Boolean

    /** How many voices the table lists (available or not). */
    external fun nativeVoiceCount(): Int

    /** Voice i as "id\tEnglish name\tHungarian name\tlanguage\tavailable (1 or 0)\tfurcsa (1 or 0)\tbright (1 or 0)\t
     * why it is not available (empty when it is)"; "" outside the table.  Needs nativeOpen first for the last five. */
    external fun nativeVoice(i: Int): String

    /** The sample rate voice i speaks at: 10000, 48000 for a bright row or with bright > 0, or the plug-in's.
     * 0 when the voice is not available.  bright: 0 as the row is, 1 bright, 2 bright with mirror images. */
    external fun nativeSampleRate(voice: Int, bright: Int): Int

    /**
     * Says the text and returns when it is said or stopped: blocking, the audio through the sink as it is made.
     * rate, pitch, volume: the app's sliders, 0-100 (50, 50, 90 are the voice as the NVDA add-on has it).
     * requestRate, requestPitch: the framework's request on top of them, in percent (100 = normal), as
     * SynthesisRequest gives them.  maxBytes: the most bytes one sink call may carry (even, at least 512).
     * @return 0 said to the end, 1 the sink stopped it, -1 nothing was said (nativeError says why)
     */
    external fun nativeSay(voice: Int, text: String, rate: Int, pitch: Int, volume: Int, intonation: Boolean,
                           furcsa: Boolean, bright: Int, requestRate: Int, requestPitch: Int, maxBytes: Int,
                           sink: Sink): Int

    /** Why the last nativeOpen or nativeSay failed; "" when it did not. */
    external fun nativeError(): String
}
