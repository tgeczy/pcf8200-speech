// When the settings screen -- exported, as the app's launcher -- takes what an intent's extras ask of it (no Android
// in it, so the JVM tests run it).  Any installed app can start an exported screen with any extras, and a rebuilt
// screen (the device turned, dark mode) gets its intent again: the test hooks (autospeak, setvoice, ttstest) are a
// debug build's, on the screen's fresh start only -- the sibling SSI-263 Speech app's rule.  MIT.
package com.brailab.tts

object TestHooks {
    /** A test hook: a debug build's (the device tests'), and on the screen's fresh start only, never its rebuild. */
    fun on(debuggable: Boolean, fresh: Boolean): Boolean = debuggable && fresh
}
