package com.droiddesk.workspace

import android.os.SystemClock
import java.io.IOException
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.CountDownLatch
import java.util.concurrent.LinkedBlockingQueue
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicLong

/**
 * Hàng đợi lệnh cửa sổ giữa DroidDesk và bộ điều khiển WmHelper (chạy bằng ADB, uid shell).
 *
 * Trên điện thoại thật, SELinux chặn ứng dụng nối socket tới tiến trình shell, nên chiều ngược lại:
 * WmHelper hỏi "có lệnh nào không" qua ContentProvider (wmTake, chờ tối đa 1 giây) rồi trả kết quả (wmReply).
 * Ứng dụng chỉ đặt lệnh vào đây và chờ trả lời.
 */
class WmQueue(private val clock: () -> Long) {
    class Pending(val id: Long, val line: String) {
        internal val done = CountDownLatch(1)
        @Volatile internal var reply: String? = null
    }

    private val ids = AtomicLong()
    private val queue = LinkedBlockingQueue<Pending>()
    private val waiting = ConcurrentHashMap<Long, Pending>()
    @Volatile private var lastSeen = 0L

    /** Bộ điều khiển vừa hỏi lệnh trong 3 giây qua. */
    fun online(): Boolean = lastSeen != 0L && clock() - lastSeen < ONLINE_MS

    /** Gửi một lệnh, trả về các dòng kết quả (bỏ dòng "ok" cuối). */
    fun request(line: String, timeoutMs: Long = 2_000): List<String> {
        if (!online()) throw IOException("helper offline")
        val p = Pending(ids.incrementAndGet(), line)
        waiting[p.id] = p
        queue.offer(p)
        val answered = p.done.await(timeoutMs, TimeUnit.MILLISECONDS)
        waiting.remove(p.id)
        if (!answered) { queue.remove(p); throw IOException("helper timeout") }
        val lines = (p.reply ?: "").split('\n').filter { it.isNotEmpty() }
        val last = lines.lastOrNull() ?: throw IOException("empty")
        if (last.startsWith("err")) throw IllegalStateException(last)
        if (last != "ok") throw IOException("bad reply")
        return lines.dropLast(1)
    }

    /** Bộ điều khiển lấy lệnh tiếp theo (chờ tối đa [waitMs]); null nếu không có. */
    fun take(waitMs: Long): Pending? {
        lastSeen = clock()
        val p = queue.poll(waitMs, TimeUnit.MILLISECONDS)
        lastSeen = clock()
        return p
    }

    fun reply(id: Long, text: String) {
        val p = waiting[id] ?: return
        p.reply = text.take(MAX_REPLY)
        p.done.countDown()
    }

    fun reset() { queue.clear(); waiting.clear(); lastSeen = 0L }

    companion object {
        const val ONLINE_MS = 3_000L
        const val MAX_REPLY = 64_000
        /** Hàng đợi dùng chung trong tiến trình DroidDesk (ProviderWmLink + AppCatalogProvider). */
        val shared = WmQueue { SystemClock.uptimeMillis() }
    }
}
