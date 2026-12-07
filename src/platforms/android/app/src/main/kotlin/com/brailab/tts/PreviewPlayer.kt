// The settings screen's "Speak a sample": the same engine path as the TTS service (BrailabEngine.say: the chosen
// voice, the app's settings, a request at 100%), rendered under the engine's lock into memory and played on an
// AudioTrack after the lock is released, so a screen reader speaking through this engine meanwhile is held up only
// for as long as the sample takes to make, not for as long as it takes to hear.  MIT.
package com.brailab.tts

import android.content.Context
import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioTrack
import android.os.SystemClock
import android.util.Log
import java.io.ByteArrayOutputStream

object PreviewPlayer {
    private const val TAG = "BrailabPreview"

    // Each sample is a request, begun at the click on the UI thread: a stop reaches it from there on
    // (PreviewRequests.kt)
    private val requests = PreviewRequests()

    /** What a sample came to.  `error`: the native side's own words for a failure, when it gave any (they are shown
     * as they are; nothing written here reaches the screen). */
    enum class Outcome { SPOKEN, STOPPED, NO_VOICE, FAILED }
    class Result(val outcome: Outcome, val error: String = "")

    /** UI thread, at the click, before the worker starts: the request the sample goes by. */
    fun begin(): PreviewRequests.Request = requests.begin()

    /** Any thread: every sample begun -- the Stop button, the screen left.  Never a screen reader's utterance. */
    fun stop() = requests.stop()

    /** Blocking: call off the UI thread, with `req` from begin(). */
    fun speak(ctx: Context, text: String, req: PreviewRequests.Request): Result {
        try { return speakNow(ctx.applicationContext ?: ctx, text, req) }
        finally { requests.end(req) }
    }

    private class Render(val pcm: ByteArray, val rate: Int, val voice: VoiceRow)

    private fun speakNow(ctx: Context, text: String, req: PreviewRequests.Request): Result {
        if (!BrailabEngine.open(ctx)) return Result(Outcome.NO_VOICE, BrailabEngine.problem())
        val s = BrailabSettings.snapshot(ctx)
        val voice = BrailabEngine.voiceFor(ctx, s.voice) ?: return Result(Outcome.NO_VOICE, BrailabEngine.problem())
        var error = ""
        val render = BrailabEngine.withEngine {
            // stopped while it waited for the engine (behind a screen reader's utterance): nothing is said
            if (requests.cancelled(req)) return@withEngine null
            val rate = BrailabEngine.sampleRate(voice, s)
            if (rate <= 0) { Log.w(TAG, "${voice.androidName} gave no sample rate"); return@withEngine null }
            val all = ByteArrayOutputStream()
            val sink = object : BrailabNative.Sink {
                override fun audio(pcm: ByteArray, bytes: Int): Boolean {
                    if (requests.cancelled(req)) return false
                    all.write(pcm, 0, bytes)
                    return true
                }
            }
            val said = BrailabEngine.say(voice, text, s, 100, 100, 8192, sink)
            if (said.failed) { error = said.error; return@withEngine null }
            Render(all.toByteArray(), rate, voice)
        }
        if (requests.cancelled(req)) return Result(Outcome.STOPPED)
        if (render == null) {
            Log.w(TAG, "sample failed: $error")
            return Result(Outcome.FAILED, error)
        }
        Log.i(TAG, "${render.voice.androidName}: ${render.pcm.size / 2} samples at ${render.rate} Hz")
        if (render.pcm.isNotEmpty()) play(render.pcm, render.rate, req)
        return Result(if (requests.cancelled(req)) Outcome.STOPPED else Outcome.SPOKEN)
    }

    // MODE_STREAM, written in pieces so a stop cuts it short; released in every case.  Accessibility usage, as a
    // screen reader's speech.
    private fun play(pcm: ByteArray, rate: Int, req: PreviewRequests.Request) {
        val min = AudioTrack.getMinBufferSize(rate, AudioFormat.CHANNEL_OUT_MONO, AudioFormat.ENCODING_PCM_16BIT)
        val track = try { AudioTrack.Builder()
            .setAudioAttributes(AudioAttributes.Builder()
                .setUsage(AudioAttributes.USAGE_ASSISTANCE_ACCESSIBILITY)
                .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build())
            .setAudioFormat(AudioFormat.Builder()
                .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                .setSampleRate(rate)
                .setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build())
            .setBufferSizeInBytes(maxOf(min, rate))
            .setTransferMode(AudioTrack.MODE_STREAM)
            .build()
        } catch (e: Exception) {                    // no track at this rate on this device
            Log.w(TAG, "no audio track at $rate Hz", e)
            return
        }
        try {
            track.play()
            var off = 0
            while (off < pcm.size && !requests.cancelled(req)) {
                val w = track.write(pcm, off, minOf(4096, pcm.size - off))   // blocks, pacing playback
                if (w <= 0) break
                off += w
            }
            // a write only queues the audio: wait for the playback head, with a deadline
            val frames = off / 2
            val deadline = SystemClock.elapsedRealtime() + frames * 1000L / rate + 2000
            while (!requests.cancelled(req) && track.playbackHeadPosition < frames &&
                   SystemClock.elapsedRealtime() < deadline) Thread.sleep(20)
            Log.i(TAG, "played ${minOf(track.playbackHeadPosition, frames)} of ${pcm.size / 2} samples" +
                  if (requests.cancelled(req)) ", stopped" else "")
        } catch (e: Exception) {
            Log.w(TAG, "playback failed", e)
        } finally {
            // pause and flush drop what is queued, so a stop is heard at once rather than after the buffer
            try { track.pause(); track.flush(); track.stop() } catch (e: Exception) {}
            track.release()
        }
    }
}
