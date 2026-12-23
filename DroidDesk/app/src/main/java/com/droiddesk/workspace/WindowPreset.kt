package com.droiddesk.workspace

import android.graphics.Rect

internal enum class WindowPreset(val label: String) {
    SYSTEM("Android mặc định"), CENTER("Cửa sổ giữa"), LEFT("Nửa trái"), RIGHT("Nửa phải");
    fun bounds(width: Int, height: Int): Rect? {
        if (width < 320 || height < 240 || this == SYSTEM) return null
        val x = (width / 30).coerceAtLeast(8)
        val y = (height / 16).coerceAtLeast(8)
        return when (this) {
            SYSTEM -> null
            CENTER -> Rect(width / 6, height / 7, width * 5 / 6, height * 6 / 7)
            LEFT -> Rect(x, y, width / 2 - x, height - y)
            RIGHT -> Rect(width / 2 + x, y, width - x, height - y)
        }
    }
}
