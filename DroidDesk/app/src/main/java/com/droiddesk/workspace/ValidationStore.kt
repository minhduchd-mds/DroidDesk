package com.droiddesk.workspace

import android.content.Context
import android.os.SystemClock
import java.security.SecureRandom
import java.util.UUID

/** Process-local session, never restores stale pass results after restart. Main thread only. */
internal object ValidationStore {
    private var session = ""
    var target = -1; private set
    private var code = ""
    private var visualConfirmed = false
    private val samples = mutableMapOf<String, WindowEvidence>()
    private val events = ArrayDeque<String>()
    fun event(message:String) {
        if(events.size>=40) events.removeFirst()
        events.addLast("${SystemClock.elapsedRealtime()}ms $message")
    }
    fun begin(id:Int):String {
        session=UUID.randomUUID().toString();target=id;code=(100000+SecureRandom().nextInt(900000)).toString()
        visualConfirmed=false;samples.clear();event("validation start display=$id");return session
    }
    fun valid(token:String)=session.isNotEmpty() && session==token
    fun codeFor(token:String)=if(valid(token))code else "Expired"
    fun sample(token:String,slot:String,evidence:WindowEvidence){
        if(valid(token) && slot in listOf("A","B") && samples[slot]!=evidence){samples[slot]=evidence;event("probe $slot: $evidence")}
    }
    fun invalidate(id:Int){if(id>=0 && target==id){event("validation ended: display $id disconnected, inactive or manually ended");session="";target=-1;visualConfirmed=false;samples.clear()}}
    fun confirm(entered:String):Boolean {
        val a=samples["A"];val b=samples["B"]
        val matching=listOfNotNull(a,b).any { it.displayId==target && it.visible && it.width>0 && it.height>0 }
        if(!ValidationRules.matchesVisualCode(code,entered,session.isNotEmpty(),matching)) return false
        visualConfirmed=true;event("user confirmed code from monitor");return true
    }
    fun report():String = buildString {
        appendLine("Validation target: $target; user visual confirmation: $visualConfirmed")
        appendLine("Window evidence: ${ValidationRules.windowFinding(target,samples["A"],samples["B"])}")
        if(ValidationRules.windowFinding(target,samples["A"],samples["B"])==WindowFinding.TWO_MULTI_WINDOW_TASKS) {
            appendLine("Window placement: ${placementEvidence(samples["A"]?.bounds,samples["B"]?.bounds)} (not proof of freeform)")
        }
        samples.toSortedMap().forEach{(slot,s)->appendLine("Probe $slot: $s")}
        appendLine("Visual confirmation is user evidence; HDMI transport is not inferred.")
    }
    fun timeline()=events.joinToString("\n")
}
