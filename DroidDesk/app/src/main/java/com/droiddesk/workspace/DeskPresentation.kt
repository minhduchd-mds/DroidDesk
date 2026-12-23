package com.droiddesk.workspace

import android.app.Presentation
import android.content.Context
import android.view.Display
import android.view.Gravity
import android.view.View
import android.os.Bundle
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.TextView

/** Safe fallback: app-owned content only, no promise of system-wide freeform windows. */
internal class DeskPresentation(owner:Context, target:Display):Presentation(owner,target) {
    private lateinit var message:TextView
    override fun onCreate(savedInstanceState:Bundle?) {
        super.onCreate(savedInstanceState)
        val c=context
        val root=Ui.column(c).apply { background=AuroraWallpaper() }
        root.addView(Ui.label(c,"◈  DroidDesk    /    Trình chiếu",16f,Ui.text,true).apply {setPadding(Ui.dp(c,16),Ui.dp(c,8),0,Ui.dp(c,8));setBackgroundColor(0xd920293e.toInt())})
        val space=FrameLayout(c)
        message=Ui.label(c,"Màn hình ngoài đã nhận tín hiệu\nChế độ trình chiếu giới hạn",26f,Ui.text,true).apply{gravity=Gravity.CENTER;setPadding(Ui.dp(c,20),Ui.dp(c,16),Ui.dp(c,20),Ui.dp(c,16));background=Ui.shape(c,0xb020293e.toInt(),20)}
        space.addView(message,FrameLayout.LayoutParams(-2,-2,Gravity.CENTER));root.addView(space,LinearLayout.LayoutParams(-1,0,1f))
        val dock=Ui.row(c).apply{gravity=Gravity.CENTER;setPadding(0,Ui.dp(c,8),0,Ui.dp(c,10))}
        dock.addView(iconTile(c,"Ghi chú",DeskIcon("notes"),48,true){showNotes()})
        dock.addView(iconTile(c,"Thông tin",DeskIcon("display"),48,true){showInfo()})
        root.addView(dock,LinearLayout.LayoutParams(-1,-2));setContentView(root)
    }
    fun showNotes(){if(::message.isInitialized)message.text=context.getSharedPreferences("workspace",Context.MODE_PRIVATE).getString("notes","").orEmpty().ifBlank{"Chưa có ghi chú. Tạo ghi chú trong desktop trên điện thoại."}.take(3000)}
    fun showInfo(){if(::message.isInitialized)message.text="DroidDesk · Presentation\n${display.name}\n${display.mode.physicalWidth} × ${display.mode.physicalHeight}\nKhông phải phiên đa cửa sổ Android."}
}
