// The settings screen's samples and the stops that end them: the Stop button, the screen left.  No Android in it,
// so the JVM tests run it (PreviewRequestsTest).
//
// Each sample is a request with its own stop, set from the click on and never cleared: begun on the UI thread at
// the click, before its worker thread has run, so a stop between the click and the worker's first step, or while
// the sample waits for the engine behind a screen reader's utterance, still reaches it.  One shared flag that a new
// sample clears would lose exactly those stops, and the sample would talk on from the background.  MIT.
package com.brailab.tts

class PreviewRequests {
    /** One "Speak a sample": its sink and its playback read `cancelled`. */
    class Request {
        @Volatile internal var cancelled = false
    }

    private val live = ArrayList<Request>()          // begun and not yet ended; guarded by itself

    /** UI thread, at the click: from here a stop reaches it, before its worker has run. */
    fun begin(): Request = Request().also { synchronized(live) { live += it } }

    /** The worker's last step. */
    fun end(r: Request) { synchronized(live) { live -= r } }

    fun cancelled(r: Request): Boolean = r.cancelled

    /** Samples begun and not yet ended. */
    fun running(): Int = synchronized(live) { live.size }

    /** Any thread: every sample begun.  Never a screen reader's utterance: that has its own stop. */
    fun stop() {
        val hit = synchronized(live) { live.toList() }
        for (r in hit) r.cancelled = true
    }
}
