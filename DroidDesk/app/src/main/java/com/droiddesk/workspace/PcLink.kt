package com.droiddesk.workspace

import android.os.SystemClock

/**
 * Máy tính đang nối với điện thoại này. DroidDesk trên máy tính gọi "pcHello" khoảng mỗi 2 giây khi Desktop chưa mở;
 * điện thoại trả lời người dùng có vừa bấm "Mở Desktop trên máy tính" hay không. Chỉ giữ trong bộ nhớ.
 */
class PcLink(private val clock: () -> Long) {
    @Volatile private var seen = Long.MIN_VALUE / 2
    @Volatile private var asked = Long.MIN_VALUE / 2
    @Volatile var name = ""; private set

    /** Máy tính báo có mặt. Trả về true đúng một lần cho mỗi lần người dùng bấm mở. */
    @Synchronized fun hello(pc: String): Boolean {
        name = pc.filter { it.isLetterOrDigit() || it in "-_." }.take(40)
        seen = clock()
        val open = clock() - asked < ASK_MS
        asked = Long.MIN_VALUE / 2
        return open
    }

    internal fun forget() { seen = Long.MIN_VALUE / 2; asked = seen; name = "" }

    /** Người dùng bấm "Mở Desktop trên máy tính". */
    fun requestOpen() { asked = clock() }
    fun waiting(): Boolean = clock() - asked < ASK_MS
    fun connected(): Boolean = clock() - seen < SEEN_MS

    companion object {
        const val PREFS = "connection"; const val AUTO_CONNECT = "auto_connect"; const val AUTO_OPEN = "auto_open_pc"
        const val CLOSE = "com.droiddesk.close"
        const val SEEN_MS = 8_000L; const val ASK_MS = 20_000L
        val shared = PcLink { SystemClock.elapsedRealtime() }
    }
}
