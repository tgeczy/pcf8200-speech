// The one engine in this process, shared by the TTS service and the settings screen's sample: opens the native side
// once on what the APK carries -- the BraiLab PC's program (assets brailab/TALKHUN0.COM) and, in a build with the
// reconstruction's plug-in, its two data files copied out to the app's storage -- reads the voice table from it,
// and owns the engine for one utterance at a time.
//
// The native side is not thread-safe, and a say blocks for as long as the utterance is heard (the service's sink
// hands the audio to Android at the pace it is played).  So every native call is made under one lock, and the
// voice table is read once, at the open, and kept: listing the voices, finding one by name or choosing one never
// waits behind speech.  There is no native stop: an utterance ends when its own sink returns false, so a stop
// belongs to whoever is speaking and can never end another's utterance.  MIT.
package com.brailab.tts

import android.content.Context
import android.util.Log
import java.io.File
import java.io.FileOutputStream
import java.io.IOException

object BrailabEngine {
    private const val TAG = "BrailabEngine"

    /** The BraiLab PC's own program, read whole and handed to the native side. */
    const val TALKHUN_ASSET = "brailab/TALKHUN0.COM"

    /** The reconstruction's plug-in: its data in the assets only in a build that carries it, its library beside
     * ours in the APK, opened by its bare name. */
    const val PLUGIN_ASSETS = "plugins/tts"
    val PLUGIN_DATA = listOf("binadata.bin", "binahank.bin")
    const val PLUGIN_LIBRARY = "libbrailab_tts.so"
    private const val PLUGIN_FOLDER = "tts"

    /** What one say came to: `code` nativeSay's (0 said to the end, 1 its sink stopped it, -1 nothing was said),
     * `error` why, read under the same lock, when it is -1. */
    class Said(val code: Int, val error: String) {
        val finished get() = code == SAID
        val failed get() = code < 0
    }
    const val SAID = 0
    const val STOPPED = 1
    const val FAILED = -1

    private val lock = Any()
    @Volatile private var table: List<VoiceRow>? = null     // null until the native side is open
    @Volatile private var problem = ""

    /** Own the engine for one utterance: every native call happens inside. */
    fun <T> withEngine(block: () -> T): T = synchronized(lock) { block() }

    /** Open the native side, once per process.  False when no voice can speak. */
    fun open(ctx: Context): Boolean {
        table?.let { return it.any { row -> row.available } }
        synchronized(lock) {
            table?.let { return it.any { row -> row.available } }
            val rows = try { openNative(ctx.applicationContext ?: ctx) }
                catch (e: Throwable) {              // the library is not in this APK, or would not load
                    Log.e(TAG, "the native library did not open", e)
                    problem = e.message ?: e.toString()
                    emptyList()
                }
            if (rows == null) return false          // out of memory: the next call tries again
            for (row in rows) Log.i(TAG, "${row.index} ${row.id}: " +
                if (row.available) "available" else "not available (${row.why})")
            table = rows
            return rows.any { it.available }
        }
    }

    /** Inside the lock.  The table, or null when the native side could not be opened now. */
    private fun openNative(ctx: Context): List<VoiceRow>? {
        val storage = BrailabSettings.protectedContext(ctx).filesDir
        val talkhun = try { ctx.assets.open(TALKHUN_ASSET).use { it.readBytes() } }
            catch (e: IOException) { Log.e(TAG, "$TALKHUN_ASSET is not in this APK: no emulated voice"); null }
        val pluginData = pluginData(ctx, storage)
        // The plug-in's library is beside ours in the APK and the native side opens it by its bare name.  Loaded
        // here first, through the app's own class loader, it is already in the process when that happens, so the
        // open does not depend on how this Android version searches an APK for a library by name.
        if (pluginData != null) {
            try { System.loadLibrary(PLUGIN_LIBRARY.removePrefix("lib").removeSuffix(".so")) }
            catch (e: UnsatisfiedLinkError) { Log.w(TAG, "$PLUGIN_LIBRARY did not load ahead of the open", e) }
        }
        if (!BrailabNative.nativeOpen(talkhun, if (pluginData != null) PLUGIN_LIBRARY else null,
                                      (pluginData ?: storage).absolutePath)) {
            problem = BrailabNative.nativeError()
            Log.e(TAG, "nativeOpen failed: $problem")
            return null
        }
        return BrailabVoices.table(BrailabNative.nativeVoiceCount()) { BrailabNative.nativeVoice(it) }
    }

    /** The folder the plug-in's two data files were copied to, once (again when a file's size differs: another
     * version of the app); null in a build without the plug-in, or when they could not be copied. */
    private fun pluginData(ctx: Context, storage: File): File? {
        val carried = try { ctx.assets.list(PLUGIN_ASSETS).orEmpty().toSet() } catch (e: IOException) { emptySet() }
        if (!carried.containsAll(PLUGIN_DATA)) return null
        val folder = File(storage, PLUGIN_FOLDER)
        return try {
            if (!folder.isDirectory && !folder.mkdirs()) throw IOException("cannot make $folder")
            for (name in PLUGIN_DATA) copyAsset(ctx, "$PLUGIN_ASSETS/$name", File(folder, name))
            folder
        } catch (e: IOException) {
            Log.e(TAG, "the plug-in's data could not be copied: no reconstruction voice", e)
            null
        }
    }

    private fun copyAsset(ctx: Context, asset: String, to: File) {
        // an asset stored uncompressed (build.gradle.kts: noCompress) tells its size without being read
        val size = try { ctx.assets.openFd(asset).use { it.length } } catch (e: IOException) { -1L }
        if (size >= 0 && to.isFile && to.length() == size) return
        val part = File(to.path + ".part")
        ctx.assets.open(asset).use { input -> FileOutputStream(part).use { input.copyTo(it) } }
        if (to.exists() && !to.delete()) throw IOException("cannot replace $to")
        if (!part.renameTo(to)) throw IOException("cannot write $to")
        Log.i(TAG, "copied $asset (${to.length()} bytes)")
    }

    /** Every row of the table, whether or not it can speak; opens the native side.  Empty when it cannot open. */
    fun rows(ctx: Context): List<VoiceRow> { open(ctx); return table.orEmpty() }

    /** The voices that can speak, the ones Android is offered; opens the native side. */
    fun voices(ctx: Context): List<VoiceRow> = BrailabVoices.offered(rows(ctx))

    /** The table if the native side is open already, else null: for the UI thread, which must not wait for it. */
    fun peek(): List<VoiceRow>? = table

    /** Without waiting for the native side: a voice can speak -- as the open found, or, before it, as the APK
     * promises by carrying the BraiLab PC's program.  For CheckVoiceData, which answers on the UI thread. */
    fun canSpeak(ctx: Context): Boolean = table?.any { it.available }
        ?: try { ctx.assets.list(TALKHUN_ASSET.substringBeforeLast('/')).orEmpty()
                     .contains(TALKHUN_ASSET.substringAfterLast('/')) }
           catch (e: IOException) { false }

    fun voiceByName(ctx: Context, name: String?): VoiceRow? = BrailabVoices.byName(rows(ctx), name)

    /** That voice when it can speak; otherwise the first that can; null when none can. */
    fun voiceFor(ctx: Context, id: String?): VoiceRow? = BrailabVoices.forId(rows(ctx), id)

    /** Why the native side did not open, or the last say failed; "" when neither did. */
    fun problem(): String = problem

    /** The sample rate a say on this voice with these settings comes at; 0 when the voice cannot speak. */
    fun sampleRate(voice: VoiceRow, s: BrailabSettings.Snapshot): Int = synchronized(lock) {
        BrailabNative.nativeSampleRate(voice.index, BrailabVoices.bright(table.orEmpty(), voice, s.sound))
    }

    /**
     * Say the text with this voice and these settings, the audio through the sink as it is made; returns when it is
     * said, or when the sink returned false.  The one way to a say, for the service and the settings' sample alike.
     * requestRate, requestPitch: the framework's request on top of the sliders, in percent (100 = normal).
     */
    fun say(voice: VoiceRow, text: String, s: BrailabSettings.Snapshot, requestRate: Int, requestPitch: Int,
            maxBytes: Int, sink: BrailabNative.Sink): Said = synchronized(lock) {
        // furcsa and the sound are the app's settings, on top of the plain row, and only for a voice that has
        // such forms (BrailabVoices): the reconstruction is said as it is, whatever the settings hold
        val rows = table.orEmpty()
        val code = BrailabNative.nativeSay(voice.index, text, s.rate, s.pitch, s.volume, s.intonation,
                                           BrailabVoices.furcsa(rows, voice, s.furcsa),
                                           BrailabVoices.bright(rows, voice, s.sound), requestRate, requestPitch,
                                           maxBytes, sink)
        val error = if (code < 0) BrailabNative.nativeError() else ""
        if (code < 0) problem = error
        Said(code, error)
    }
}
