package com.droiddesk.workspace

import android.content.Context

internal class ShortcutStore(context:Context) {
    private val prefs=context.getSharedPreferences("desktop_shortcuts",Context.MODE_PRIVATE)
    private fun read(key:String)=prefs.getString(key,"").orEmpty().split('|').filter { it.isNotBlank() }
    fun pinned()=read("pinned")
    fun recent()=read("recent")
    private fun write(key:String,values:List<String>)=prefs.edit().putString(key,values.joinToString("|")).apply()
    fun record(app:AppEntry) { val id=app.component.flattenToString(); write("recent",(listOf(id)+recent().filterNot{it==id}).take(8)) }
    fun toggle(app:AppEntry):Boolean { val id=app.component.flattenToString(); val old=pinned(); val adding=id !in old
        write("pinned",if(adding) (old+id).takeLast(8) else old.filterNot{it==id}); return adding }
}
