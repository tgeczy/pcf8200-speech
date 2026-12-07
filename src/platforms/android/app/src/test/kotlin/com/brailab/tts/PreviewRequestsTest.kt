// The settings screen's samples and their stops (PreviewRequests.kt): a stop must reach a sample from its click on,
// before its worker thread has run and while it waits for the engine, and a new sample must never undo it.  MIT.
package com.brailab.tts

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class PreviewRequestsTest {
    private val requests = PreviewRequests()

    @Test fun theScreenLeftBeforeTheWorkerRunsStopsTheSample() {
        val r = requests.begin()
        requests.stop()                         // onStop: Home, before the worker's thread ran
        assertTrue("a sample left before its worker ran went on in the background", requests.cancelled(r))
    }

    @Test fun aNewSampleDoesNotUndoAStop() {
        val first = requests.begin()            // waiting for the engine behind a screen reader
        requests.stop()
        val second = requests.begin()
        assertTrue("a new sample undid the stop of one still waiting", requests.cancelled(first))
        assertFalse("a new sample came stopped", requests.cancelled(second))
    }

    @Test fun aStopReachesEverySampleBegun() {
        val a = requests.begin()
        val b = requests.begin()
        assertEquals(2, requests.running())
        requests.stop()
        assertTrue(requests.cancelled(a))
        assertTrue(requests.cancelled(b))
    }

    @Test fun anEndedSampleIsForgotten() {
        val a = requests.begin()
        requests.end(a)
        assertEquals(0, requests.running())
        requests.stop()                         // nothing to stop
        assertFalse(requests.cancelled(a))
        val next = requests.begin()
        assertFalse(requests.cancelled(next))
        assertEquals(1, requests.running())
    }
}
