// TestHooks on the JVM: the settings screen's intent hooks are a debug build's, on a fresh start only.  MIT.
package com.brailab.tts

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class TestHooksTest {
    @Test fun aDebugBuildsFreshStartOnly() {
        assertTrue(TestHooks.on(debuggable = true, fresh = true))
        assertFalse("a rebuilt screen took its intent's hooks again", TestHooks.on(debuggable = true, fresh = false))
        assertFalse("a release build took a test hook", TestHooks.on(debuggable = false, fresh = true))
        assertFalse(TestHooks.on(debuggable = false, fresh = false))
    }
}
