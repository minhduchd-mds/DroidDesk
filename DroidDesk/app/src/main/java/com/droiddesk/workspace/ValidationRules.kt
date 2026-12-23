package com.droiddesk.workspace

/** Pure evidence rules: no assumptions about the physical transport or OEM window mode. */
internal enum class ConnectionState { NO_EVIDENCE, USB_ONLY, DISPLAY_UNAVAILABLE, DISPLAY_READY }
internal data class DisplayEvidence(val id:Int,val usable:Boolean)
internal data class WindowEvidence(val displayId:Int,val taskId:Int,val multiWindow:Boolean,val visible:Boolean,val width:Int,val height:Int,val bounds:ObservedBounds?=null)
internal enum class WindowFinding { NO_SAMPLE, WRONG_DISPLAY, NOT_VISIBLE, SAME_TASK, NOT_MULTI_WINDOW, TWO_MULTI_WINDOW_TASKS }
internal object ValidationRules {
    fun connection(usbCount:Int, displays:List<DisplayEvidence>):ConnectionState = when {
        displays.any { it.usable } -> ConnectionState.DISPLAY_READY
        displays.isNotEmpty() -> ConnectionState.DISPLAY_UNAVAILABLE
        usbCount > 0 -> ConnectionState.USB_ONLY
        else -> ConnectionState.NO_EVIDENCE
    }
    fun windowFinding(target:Int,a:WindowEvidence?,b:WindowEvidence?):WindowFinding {
        if(a==null || b==null) return WindowFinding.NO_SAMPLE
        if(a.displayId!=target || b.displayId!=target) return WindowFinding.WRONG_DISPLAY
        if(!a.visible || !b.visible || a.width<=0 || a.height<=0 || b.width<=0 || b.height<=0) return WindowFinding.NOT_VISIBLE
        if(a.taskId<0 || b.taskId<0 || a.taskId==b.taskId) return WindowFinding.SAME_TASK
        if(!a.multiWindow || !b.multiWindow) return WindowFinding.NOT_MULTI_WINDOW
        return WindowFinding.TWO_MULTI_WINDOW_TASKS
    }
    fun matchesVisualCode(expected:String,entered:String,active:Boolean,correctDisplay:Boolean):Boolean =
        active && correctDisplay && expected.length==6 && entered.trim()==expected
}
