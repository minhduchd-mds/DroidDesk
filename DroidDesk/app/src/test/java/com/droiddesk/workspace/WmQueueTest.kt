package com.droiddesk.workspace

import org.junit.After
import org.junit.Assert.*
import org.junit.Test
import java.io.IOException
import kotlin.concurrent.thread

class WmQueueTest {
    private var now = 10_000L
    private val q = WmQueue { now }

    @After fun clear() = q.reset()

    @Test fun offlineUntilHelperAsks() {
        assertFalse(q.online())
        try { q.request("list 42", 50); fail() } catch (e: IOException) { assertEquals("helper offline", e.message) }
    }

    @Test fun onlineForThreeSecondsAfterTake() {
        q.take(1)
        assertTrue(q.online())
        now += 2_999; assertTrue(q.online())
        now += 2; assertFalse(q.online())
    }

    @Test fun requestReturnsLinesWithoutOk() {
        q.take(1)
        val helper = thread { val p = q.take(1_000)!!; assertEquals("list 42", p.line); q.reply(p.id, "task 1 0 0 10 10 5 1 a\n\nok") }
        assertEquals(listOf("task 1 0 0 10 10 5 1 a"), q.request("list 42", 2_000))
        helper.join()
    }

    @Test fun errorReplyThrows() {
        q.take(1)
        val helper = thread { val p = q.take(1_000)!!; q.reply(p.id, "err gone") }
        try { q.request("close 42 7", 2_000); fail() } catch (e: IllegalStateException) { assertEquals("err gone", e.message) }
        helper.join()
    }

    @Test fun timeoutDropsTheCommand() {
        q.take(1)
        try { q.request("min 42 7", 30); fail() } catch (e: IOException) { assertEquals("helper timeout", e.message) }
        assertNull("lệnh đã hết hạn không được gửi cho bộ điều khiển", q.take(1))
    }

    @Test fun lateReplyIsIgnored() {
        q.reply(999, "ok") // không có lệnh nào chờ: không lỗi
    }
}
