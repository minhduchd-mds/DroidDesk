package com.droiddesk.workspace

import android.app.Activity
import android.content.res.Configuration
import android.hardware.display.DisplayManager
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.Display
import android.view.Gravity
import android.view.View
import android.widget.LinearLayout
import android.widget.TextView

/** Two independent Android document tasks, never a simulated desktop panel. */
class WindowProbeActivity : Activity(), DisplayManager.DisplayListener {
    private lateinit var root:LinearLayout
    private lateinit var details:TextView
    private lateinit var engine:DisplayEngine
    private var token=""; private var slot=""; private var target=-1;private var started=false
    private val handler=Handler(Looper.getMainLooper())
    @Suppress("DEPRECATION")
    private fun actualDisplay()=if(android.os.Build.VERSION.SDK_INT>=30)display?.displayId ?: -1 else windowManager.defaultDisplay.displayId
    override fun onCreate(savedInstanceState:Bundle?){
        super.onCreate(savedInstanceState)
        token=intent.getStringExtra("probe_token").orEmpty();slot=intent.getStringExtra("probe_slot").orEmpty();target=intent.getIntExtra("requested_display",-1)
        if(!ValidationStore.valid(token)||slot !in listOf("A","B")){finishAndRemoveTask();return}
        engine=DisplayEngine(this)
        root=Ui.column(this).apply{gravity=Gravity.CENTER;setPadding(Ui.dp(this@WindowProbeActivity,24),Ui.dp(this@WindowProbeActivity,20),Ui.dp(this@WindowProbeActivity,24),Ui.dp(this@WindowProbeActivity,20));setBackgroundColor(if(slot=="A")0xff153b54.toInt() else 0xff285044.toInt())}
        root.addView(Ui.label(this,"DROIDDESK / HARDWARE LAB · $slot",14f,Ui.accent,true))
        root.addView(Ui.label(this,ValidationStore.codeFor(token),42f,Ui.text,true).apply{gravity=Gravity.CENTER})
        details=Ui.label(this,"Đang đo cửa sổ thật…",15f,Ui.text);root.addView(details)
        root.addView(Ui.label(this,"Đọc mã trên màn hình ngoài, xác nhận lại trong controller. Thử kéo/resize bằng thanh tiêu đề Android nếu có.",14f,Ui.text))
        root.addView(Ui.button(this,"Đóng cửa sổ kiểm tra"){finishAndRemoveTask()})
        val scroll=android.widget.ScrollView(this).apply{isFillViewport=true;addView(root)};setContentView(scroll);Ui.safeInsets(scroll)
        root.addOnLayoutChangeListener{_,_,_,_,_,_,_,_,_->sample()}
    }
    private fun sample(){
        if(!::root.isInitialized)return
        if(!ValidationStore.valid(token)){if(!isFinishing)finishAndRemoveTask();return}
        val id=actualDisplay(); val view=window.decorView
        val bounds=if(android.os.Build.VERSION.SDK_INT>=30) windowManager.currentWindowMetrics.bounds.let {
            ObservedBounds(it.left,it.top,it.right,it.bottom)
        } else null
        val e=WindowEvidence(id,taskId,isInMultiWindowMode,started && !isFinishing && view.isShown,view.width,view.height,bounds)
        ValidationStore.sample(token,slot,e)
        if(id!=target){if(!isFinishing)finishAndRemoveTask();return}
        val text="Yêu cầu: $target · Thực tế: $id\nTask: $taskId · Multi-window: ${e.multiWindow}\nWindow: ${e.width} × ${e.height} px\nBounds: ${e.bounds ?: "Unavailable on API 29"}"
        if(details.text.toString()!=text)details.text=text
    }
    override fun onStart(){super.onStart();if(!::engine.isInitialized)return;started=true;engine.manager.registerDisplayListener(this,handler);root.post{sample()}}
    override fun onResume(){super.onResume();if(::root.isInitialized){if(!ValidationStore.valid(token))finishAndRemoveTask() else root.post{sample()}}}
    override fun onStop(){started=false;sample();if(::engine.isInitialized)engine.manager.unregisterDisplayListener(this);super.onStop()}
    override fun onWindowFocusChanged(hasFocus:Boolean){super.onWindowFocusChanged(hasFocus);sample()}
    override fun onMultiWindowModeChanged(isInMultiWindowMode:Boolean,newConfig:Configuration){super.onMultiWindowModeChanged(isInMultiWindowMode,newConfig);if(::root.isInitialized)root.post{sample()}}
    override fun onDisplayAdded(displayId:Int)=Unit
    override fun onDisplayChanged(displayId:Int){if(displayId==target)sample()}
    override fun onDisplayRemoved(displayId:Int){if(displayId==target){ValidationStore.invalidate(displayId);finishAndRemoveTask()}}
}
