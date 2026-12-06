"""Reproducible v0.7.0 source upgrade, applied after the v0.6 Kotlin patch."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()
src = "app/src/main/java/com/droiddesk/workspace/"
tests = "app/src/test/java/com/droiddesk/workspace/"

def replace(file, old, new):
    p = root / file
    s = p.read_text(encoding="utf-8")
    if s.count(old) != 1:
        raise SystemExit(f"Expected exactly one anchor in {file}: {old[:100]}")
    p.write_text(s.replace(old, new, 1), encoding="utf-8")

def add(file, body):
    p = root / file
    if p.exists():
        raise SystemExit(f"Refusing to overwrite {file}")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(body, encoding="utf-8")

add(src+"SessionRules.kt", """package com.droiddesk.workspace

/** Monotonic, foreground-only debounce; never equates USB enumeration with video output. */
internal class StableDisplayGate(private val settleMs: Long = 1200L) {
    private var candidate: String? = null
    private var since = 0L
    fun reset() { candidate = null; since = 0L }
    fun ready(key: String?, now: Long): Boolean {
        if (key == null) { reset(); return false }
        if (key != candidate || now < since) { candidate = key; since = now; return false }
        return now - since >= settleMs
    }
}

internal data class ObservedBounds(val left: Int, val top: Int, val right: Int, val bottom: Int) {
    val valid get() = right > left && bottom > top
    fun overlaps(other: ObservedBounds): Boolean =
        maxOf(left, other.left) < minOf(right, other.right) &&
        maxOf(top, other.top) < minOf(bottom, other.bottom)
}

internal enum class PlacementEvidence { UNAVAILABLE, OVERLAPPING, SEPARATE }
internal fun placementEvidence(a: ObservedBounds?, b: ObservedBounds?): PlacementEvidence =
    if (a == null || b == null || !a.valid || !b.valid) PlacementEvidence.UNAVAILABLE
    else if (a.overlaps(b)) PlacementEvidence.OVERLAPPING else PlacementEvidence.SEPARATE
""")
add(tests+"SessionRulesTest.kt", """package com.droiddesk.workspace

import org.junit.Assert.*
import org.junit.Test

class SessionRulesTest {
    @Test fun waitsForStableDisplay() {
        val g = StableDisplayGate()
        assertFalse(g.ready("2:1920", 0))
        assertFalse(g.ready("2:1920", 1199))
        assertTrue(g.ready("2:1920", 1200))
    }
    @Test fun reconnectAndModeChangeRestartTimer() {
        val g = StableDisplayGate()
        assertFalse(g.ready("2:1920", 0))
        assertFalse(g.ready(null, 1300))
        assertFalse(g.ready("2:1920", 1400))
        assertFalse(g.ready("2:3840", 2600))
        assertTrue(g.ready("2:3840", 3800))
    }
    @Test fun multipleDisplaysAndBackgroundReset() {
        val g = StableDisplayGate()
        g.ready("2", 0)
        g.reset()
        assertFalse(g.ready("2", 5000))
        assertFalse(g.ready(null, 9000))
        assertFalse(g.ready("2", 10000))
    }
    @Test fun monotonicClockRollbackResets() {
        val g = StableDisplayGate()
        g.ready("2", 5000)
        assertFalse(g.ready("2", 100))
        assertTrue(g.ready("2", 1300))
    }
    @Test fun separateAndOverlappingBounds() {
        val a = ObservedBounds(0, 0, 500, 400)
        assertEquals(PlacementEvidence.SEPARATE, placementEvidence(a, ObservedBounds(500, 0, 1000, 400)))
        assertEquals(PlacementEvidence.OVERLAPPING, placementEvidence(a, ObservedBounds(400, 0, 1000, 400)))
        assertEquals(PlacementEvidence.UNAVAILABLE, placementEvidence(a, null))
        assertEquals(PlacementEvidence.UNAVAILABLE, placementEvidence(a, ObservedBounds(0, 0, 0, 400)))
    }
}
""")
replace("app/build.gradle.kts", 'versionCode = 6\n        versionName = "0.6.0"', 'versionCode = 7\n        versionName = "0.7.0"')
replace(src+"MainActivity.kt", """    private var attemptedDisplays=mutableSetOf<Int>()
    private fun maybeAutoLaunch() {
        if(!foreground || ValidationStore.target>=0 || !prefs.getBoolean("auto_launch",false)) return
        val eligible=engine.screens().filter { !it.privateDisplay && it.state==Display.STATE_ON }
        attemptedDisplays.retainAll(engine.screens().map { it.id }.toSet())
        if(eligible.size==1 && attemptedDisplays.add(eligible[0].id)) launch(eligible[0].id)
    }
    private val poll=object:Runnable{override fun run(){if(active){refreshIfChanged();handler.postDelayed(this,1800)}}}""", """    private val attemptedDisplays=mutableSetOf<Int>()
    private val stableGate=StableDisplayGate()
    private fun maybeAutoLaunch() {
        if(!foreground || ValidationStore.target>=0 || !prefs.getBoolean("auto_launch",false)) {
            stableGate.reset(); return
        }
        val eligible=engine.screens().filter { !it.privateDisplay && it.state==Display.STATE_ON }
        attemptedDisplays.retainAll(eligible.map { it.id }.toSet())
        val s=eligible.singleOrNull()
        val key=s?.let { "${it.id}:${it.width}:${it.height}:${it.hz}" }
        if(stableGate.ready(key,android.os.SystemClock.elapsedRealtime()) && s!=null && attemptedDisplays.add(s.id)) launch(s.id)
    }
    private val poll=object:Runnable{override fun run(){if(active){refreshIfChanged();maybeAutoLaunch();handler.postDelayed(this,1000)}}}""")
replace(src+"MainActivity.kt", "override fun onPause(){foreground=false;super.onPause()}", "override fun onPause(){foreground=false;stableGate.reset();super.onPause()}")
replace(src+"MainActivity.kt", 'ValidationStore.event("display removed $displayId");attemptedDisplays.remove(displayId);', 'ValidationStore.event("display removed $displayId");stableGate.reset();attemptedDisplays.remove(displayId);')
replace(src+"MainActivity.kt", 'DROIDDESK  /  0.6  ·  HARDWARE LAB', 'DROIDDESK  /  0.7  ·  CONNECTION CENTER')
replace(src+"MainActivity.kt", 'val screens=engine.screens();val usb=engine.usbDevices()\n        val status=card()', '''val screens=engine.screens();val usb=engine.usbDevices()
        val connection=ValidationRules.connection(usb.size,screens.map { DisplayEvidence(it.id,!it.privateDisplay && it.state==Display.STATE_ON) })
        val overview=card()
        section(overview,"Connection Center","Trạng thái hệ thống, không suy luận HDMI từ USB.")
        fun metric(title:String,value:String,good:Boolean) {
            val row=Ui.row(this)
            row.addView(Ui.label(this,title,14f,Ui.text),LinearLayout.LayoutParams(0,dp(34),1f))
            row.addView(Ui.label(this,value,13f,if(good)0xff8ee5bd.toInt() else Ui.muted,true))
            overview.addView(row)
        }
        metric("Màn hình Android",if(connection==ConnectionState.DISPLAY_READY)"Sẵn sàng" else "Chưa sẵn sàng",connection==ConnectionState.DISPLAY_READY)
        metric("Thiết bị USB","${usb.size} thiết bị",usb.isNotEmpty())
        metric("Freeform","${if(engine.supportsFreeform) "Được khai báo" else "Chưa khai báo"}",engine.supportsFreeform)
        overview.addView(Ui.label(this,"HDMI vật lý: xác nhận bằng mã trên monitor trong Hardware Lab.",12f,Ui.muted))
        add(overview)
        val status=card()'''.replace("$\\{","${"))
replace(src+"MainActivity.kt", 'if(!s.privateDisplay){c.addView(Ui.primaryButton(this,"Mở Desktop"){launch(s.id)});c.addView(Ui.button(this,"Mở ứng dụng trên màn hình này"){showRemoteApps(s.id)})}', '''if(!s.privateDisplay && s.state==Display.STATE_ON){c.addView(Ui.primaryButton(this,"Mở Desktop"){launch(s.id)});c.addView(Ui.button(this,"Mở ứng dụng trên màn hình này"){showRemoteApps(s.id)})}
            c.addView(Ui.button(this,"Thông số màn hình"){android.app.AlertDialog.Builder(this).setTitle(s.name).setMessage(engine.screenDetails(s.id)).setPositiveButton("Đóng",null).show()})''')
replace(src+"DisplayEngine.kt", 'DroidDesk 0.6.0 — chẩn đoán cục bộ', 'DroidDesk 0.7.0 — chẩn đoán cục bộ')
replace(src+"DisplayEngine.kt", '    fun launch(intent:Intent,id:Int,preset:WindowPreset=WindowPreset.SYSTEM):LaunchResult {', '''    fun screenDetails(id:Int):String {
        val d=manager.getDisplay(id) ?: return "Màn hình đã ngắt kết nối."
        return buildString {
            appendLine("Display ID: $id · state: ${d.state}")
            appendLine("Mode: ${d.mode.physicalWidth} × ${d.mode.physicalHeight} · ${d.mode.refreshRate} Hz")
            @Suppress("DEPRECATION")
            val metrics=android.util.DisplayMetrics().also { d.getRealMetrics(it) }
            appendLine("Density: ${metrics.densityDpi} dpi")
            appendLine("Modes reported by Android:")
            d.supportedModes.take(24).forEach { appendLine("  ${it.physicalWidth} × ${it.physicalHeight} · ${it.refreshRate} Hz") }
            appendLine("Read-only capability report; not proof of physical HDMI transport.")
        }
    }
    fun launch(intent:Intent,id:Int,preset:WindowPreset=WindowPreset.SYSTEM):LaunchResult {''')
replace(src+"ValidationRules.kt", 'val width:Int,val height:Int)', 'val width:Int,val height:Int,val bounds:ObservedBounds?=null)')
replace(src+"ValidationStore.kt", 'it.displayId==target && it.width>0 && it.height>0', 'it.displayId==target && it.visible && it.width>0 && it.height>0')
replace(src+"ValidationStore.kt", '        samples.toSortedMap().forEach', '''        if(ValidationRules.windowFinding(target,samples["A"],samples["B"])==WindowFinding.TWO_MULTI_WINDOW_TASKS) {
            appendLine("Window placement: ${placementEvidence(samples["A"]?.bounds,samples["B"]?.bounds)} (not proof of freeform)")
        }
        samples.toSortedMap().forEach''')
replace(src+"WindowProbeActivity.kt", 'val e=WindowEvidence(id,taskId,isInMultiWindowMode,started && !isFinishing && view.isShown,view.width,view.height)', '''val bounds=if(android.os.Build.VERSION.SDK_INT>=30) windowManager.currentWindowMetrics.bounds.let {
            ObservedBounds(it.left,it.top,it.right,it.bottom)
        } else null
        val e=WindowEvidence(id,taskId,isInMultiWindowMode,started && !isFinishing && view.isShown,view.width,view.height,bounds)''')
replace(src+"WindowProbeActivity.kt", 'Window: ${e.width} × ${e.height} px"', 'Window: ${e.width} × ${e.height} px\\nBounds: ${e.bounds ?: "Unavailable on API 29"}"')
replace(src+"DesktopActivity.kt", 'menu("  ◉  "){openInfo()}', 'menu("Control Center"){openControlCenter()}')
replace(src+"DesktopActivity.kt", 'root.addView(top,LinearLayout.LayoutParams(-1,dp(32)))', 'root.addView(top,LinearLayout.LayoutParams(-1,dp(42)))')
replace(src+"DesktopActivity.kt", 'task("Hiển thị","display"){openInfo()}', 'task("Control Center","display"){openControlCenter()}')
replace(src+"DesktopActivity.kt", '    private fun openInfo() {', '''    private fun openControlCenter() {
        val content=padColumn()
        content.addView(Ui.label(this,"Control Center",23f,Ui.text,true))
        content.addView(Ui.label(this,engine.screenDetails(displayId()),14f,Ui.muted))
        content.addView(Ui.primaryButton(this,"Launchpad · ứng dụng thật"){openApps()})
        content.addView(Ui.button(this,"Đổi hình nền"){openAppearance()})
        content.addView(Ui.button(this,"Cửa sổ công cụ DroidDesk"){restoreWindow()})
        content.addView(Ui.button(this,"Sao chép chẩn đoán"){
            getSystemService(android.content.ClipboardManager::class.java)?.setPrimaryClip(android.content.ClipData.newPlainText("DroidDesk",engine.report()))
            notice("Đã sao chép báo cáo cục bộ")
        })
        content.addView(Ui.button(this,"Thông tin phiên và phím tắt"){openInfo()})
        openPanel("Control Center","Control Center",ScrollView(this).apply{addView(content)})
    }
    private fun openInfo() {''')
print("v0.7.0 overlay applied; build and tests still required.")
