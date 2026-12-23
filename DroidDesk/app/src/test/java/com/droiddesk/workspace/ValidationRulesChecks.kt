package com.droiddesk.workspace

fun main() {
    var count=0
    fun <T> expect(name:String, actual:T, expected:T) {
        check(actual==expected) { "$name: expected=$expected actual=$actual" };count++;println("PASS $name")
    }
    val ready=DisplayEvidence(4,true);val off=DisplayEvidence(4,false)
    expect("no hub no display",ValidationRules.connection(0,emptyList()),ConnectionState.NO_EVIDENCE)
    expect("USB only",ValidationRules.connection(2,emptyList()),ConnectionState.USB_ONLY)
    expect("hub not enumerated but display ready",ValidationRules.connection(0,listOf(ready)),ConnectionState.DISPLAY_READY)
    expect("off or private display",ValidationRules.connection(1,listOf(off)),ConnectionState.DISPLAY_UNAVAILABLE)
    expect("one usable among multiple",ValidationRules.connection(0,listOf(off,ready)),ConnectionState.DISPLAY_READY)
    expect("negative USB count no proof",ValidationRules.connection(-1,emptyList()),ConnectionState.NO_EVIDENCE)
    val a=WindowEvidence(4,10,true,true,800,600);val b=a.copy(taskId=11)
    expect("two separate visible multi-window tasks",ValidationRules.windowFinding(4,a,b),WindowFinding.TWO_MULTI_WINDOW_TASKS)
    expect("no probe result",ValidationRules.windowFinding(4,a,null),WindowFinding.NO_SAMPLE)
    expect("wrong destination",ValidationRules.windowFinding(4,a,b.copy(displayId=0)),WindowFinding.WRONG_DISPLAY)
    expect("same task",ValidationRules.windowFinding(4,a,a),WindowFinding.SAME_TASK)
    expect("invalid task",ValidationRules.windowFinding(4,a,b.copy(taskId=-1)),WindowFinding.SAME_TASK)
    expect("fullscreen or mode ignored",ValidationRules.windowFinding(4,a,b.copy(multiWindow=false)),WindowFinding.NOT_MULTI_WINDOW)
    expect("closed or hidden",ValidationRules.windowFinding(4,a,b.copy(visible=false)),WindowFinding.NOT_VISIBLE)
    expect("layout not ready",ValidationRules.windowFinding(4,a,b.copy(width=0)),WindowFinding.NOT_VISIBLE)
    expect("wrong code",ValidationRules.matchesVisualCode("123456","123457",true,true),false)
    expect("correct code",ValidationRules.matchesVisualCode("123456"," 123456 ",true,true),true)
    expect("expired session",ValidationRules.matchesVisualCode("123456","123456",false,true),false)
    expect("wrong monitor",ValidationRules.matchesVisualCode("123456","123456",true,false),false)
    expect("invalid code format",ValidationRules.matchesVisualCode("123","123",true,true),false)
    println("$count tests passed")
}
