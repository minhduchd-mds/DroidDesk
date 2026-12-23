package com.droiddesk.workspace

import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.graphics.drawable.Drawable
import java.util.Locale

internal data class AppEntry(val name: String, val component: ComponentName, val icon: Drawable) {
    fun intent() = Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER).setComponent(component).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
}
internal class AppCatalog(private val context: Context) {
    @Suppress("DEPRECATION")
    fun list(): List<AppEntry> {
        val pm = context.packageManager
        return pm.queryIntentActivities(Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER), 0)
            .filter { it.activityInfo.packageName != context.packageName && it.activityInfo.exported && it.activityInfo.enabled }
            .mapNotNull { info -> runCatching { AppEntry(info.loadLabel(pm).toString(), ComponentName(info.activityInfo.packageName, info.activityInfo.name), info.loadIcon(pm)) }.getOrNull() }
            .distinctBy { it.component }.sortedBy { it.name.lowercase(Locale.ROOT) }
    }
}
