// The settings screen's building blocks, as the sibling SSI-263 Speech app's: headings a screen reader knows are
// headings, a slider that says its name and value and takes one-step arrows and Home/End (a notetaker's keyboard),
// and a check box.  Built in code, on the platform's own widgets: no layout files, no support library.  MIT.
package com.brailab.tts

import android.app.Activity
import android.view.KeyEvent
import android.view.View
import android.widget.CheckBox
import android.widget.LinearLayout
import android.widget.SeekBar
import android.widget.TextView

class SettingsWidgets(private val activity: Activity) {
    val pad = (16 * activity.resources.displayMetrics.density).toInt()

    fun column() = LinearLayout(activity).apply {
        orientation = LinearLayout.VERTICAL
        setPadding(pad, pad, pad, pad)
    }

    fun heading(t: String) = TextView(activity).apply {
        text = t; textSize = 20f; setPadding(0, pad, 0, pad / 2)
        if (android.os.Build.VERSION.SDK_INT >= 28) isAccessibilityHeading = true
    }

    fun body(t: String) = TextView(activity).apply { text = t; textSize = 15f }

    /** A slider that says its name and value: "Speech rate, 50, default". */
    class ValueSlider(context: android.content.Context, private val label: TextView, private val name: String,
                      private val describe: (Int) -> String) : SeekBar(context) {
        fun refreshValue() {
            label.text = describe(progress)
            if (android.os.Build.VERSION.SDK_INT >= 30) {
                contentDescription = name
                stateDescription = describe(progress)
            } else contentDescription = "$name, ${describe(progress)}"
        }
    }

    fun slider(root: LinearLayout, name: String, limit: Int, value: Int, describe: (Int) -> String,
               save: (Int) -> Unit): ValueSlider {
        // the value is shown beside the slider for a sighted helper; a screen reader hears it from the slider itself
        val label = body(describe(value)).apply { importantForAccessibility = View.IMPORTANT_FOR_ACCESSIBILITY_NO }
        root.addView(label)
        val s = ValueSlider(activity, label, name, describe).apply {
            id = View.generateViewId()
            max = limit
            progress = value
            keyProgressIncrement = 1
            refreshValue()
            setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
                override fun onProgressChanged(s: SeekBar, v: Int, user: Boolean) {
                    refreshValue()
                    if (user) save(v)
                }
                override fun onStartTrackingTouch(s: SeekBar) {}
                override fun onStopTrackingTouch(s: SeekBar) {}
            })
            setOnKeyListener { _, key, event ->
                val target = when (key) {
                    KeyEvent.KEYCODE_DPAD_LEFT -> (progress - 1).coerceAtLeast(0)
                    KeyEvent.KEYCODE_DPAD_RIGHT -> (progress + 1).coerceAtMost(max)
                    KeyEvent.KEYCODE_MOVE_HOME -> 0
                    KeyEvent.KEYCODE_MOVE_END -> max
                    else -> return@setOnKeyListener false
                }
                if (event.action == KeyEvent.ACTION_DOWN) {
                    progress = target
                    save(target)
                }
                true
            }
        }
        label.labelFor = s.id
        root.addView(s)
        return s
    }

    fun checkBox(root: LinearLayout, text: String, checked: Boolean, onChange: (Boolean) -> Unit): CheckBox =
        CheckBox(activity).apply {
            this.text = text
            textSize = 16f
            isChecked = checked
            setOnCheckedChangeListener { _, c -> onChange(c) }
            root.addView(this)
        }
}
