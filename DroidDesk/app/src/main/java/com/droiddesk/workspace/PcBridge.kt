package com.droiddesk.workspace

import java.io.File

/**
 * Cầu nối máy tính ↔ Desktop qua ContentProvider ("content call" từ ADB), thay cho "run-as"
 * (bản phát hành không debuggable nên Android chặn run-as).
 * Giữ đúng các tệp mà DesktopActivity đọc: pc-window-session, pc-window-requests, pc-files-capability.
 */
object PcBridge {
    private val TOKEN = Regex("[a-f0-9]{32}")
    private const val MARKER = "pc-window-session"
    private const val QUEUE = "pc-window-requests"
    private const val FILES = "pc-files-capability"
    /** Chỉ hai tệp báo cáo này được đọc qua "content read". */
    val READABLE = setOf("pc-app-catalog.json", "pc-encoder-capabilities.json")

    fun readable(name: String) = name in READABLE

    private fun check(token: String) = require(TOKEN.matches(token)) { "Bad token" }

    /** Mở phiên mới: hàng đợi rỗng, ghi mã phiên. */
    fun init(dir: File, token: String) {
        check(token)
        dir.mkdirs()
        File(dir, QUEUE).writeText("")
        File(dir, MARKER).writeText(token)
        File(dir, FILES).writeText(token)
    }

    /** Desktop đang chạy trên máy tính: máy tính hỏi hàng đợi khoảng mỗi giây, nên tệp phiên luôn mới. */
    fun running(dir: File, now: Long = System.currentTimeMillis()): Boolean = now - File(dir, MARKER).lastModified() in 0L..8_000L

    /** Gửi yêu cầu cho DroidDesk trên máy tính (chỉ khi Desktop đang mở từ máy tính). */
    fun send(dir: File, request: String, needFiles: Boolean = false, now: Long = System.currentTimeMillis()): Boolean = runCatching {
        val marker = File(dir, MARKER)
        val token = marker.readText().trim()
        check(token)
        require(now - marker.lastModified() in 0L..20_000L)
        if (needFiles) require(File(dir, FILES).readText().trim() == token)
        val queue = File(dir, QUEUE)
        require(queue.length() < 48_000L)
        queue.appendText("$token|" + java.util.UUID.randomUUID() + "|$request\n")
    }.isSuccess

    /** Đúng phiên: đánh dấu còn sống, trả các yêu cầu (nối bằng dấu phẩy). Sai phiên: null. */
    fun poll(dir: File, token: String): String? {
        check(token)
        val marker = File(dir, MARKER)
        if (!marker.isFile || marker.readText().trim() != token) return null
        marker.setLastModified(System.currentTimeMillis())
        val queue = File(dir, QUEUE)
        val lines = if (queue.isFile) queue.readLines().filter { it.isNotBlank() } else emptyList()
        return lines.joinToString(",")
    }
}
