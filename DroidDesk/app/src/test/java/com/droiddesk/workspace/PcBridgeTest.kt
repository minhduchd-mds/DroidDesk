package com.droiddesk.workspace

import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.io.File

class PcBridgeTest {
    @get:Rule val tmp = TemporaryFolder()
    private val token = "0123456789abcdef0123456789abcdef"

    @Test fun initWritesMarkerAndEmptyQueue() {
        val dir = File(tmp.root, "files")
        PcBridge.init(dir, token)
        assertEquals(token, File(dir, "pc-window-session").readText())
        assertEquals(token, File(dir, "pc-files-capability").readText())
        assertEquals("", File(dir, "pc-window-requests").readText())
    }

    @Test fun pollReturnsQueuedLinesForTheRightToken() {
        val dir = tmp.root
        PcBridge.init(dir, token)
        File(dir, "pc-window-requests").writeText("$token|u1|com.a\n\n$token|u2|com.b\n")
        assertEquals("$token|u1|com.a,$token|u2|com.b", PcBridge.poll(dir, token))
    }

    @Test fun pollRefusesAnotherSession() {
        PcBridge.init(tmp.root, token)
        assertNull(PcBridge.poll(tmp.root, "f".repeat(32)))
        assertNull(PcBridge.poll(File(tmp.root, "none"), token))
    }

    @Test fun badTokenIsRejected() {
        for (bad in listOf("", "ABC", "0123456789abcdef0123456789abcdeg", "$token;rm")) {
            try { PcBridge.init(tmp.root, bad); fail(bad) } catch (_: IllegalArgumentException) {}
        }
    }

    @Test fun phoneRequestsReachTheComputerOnlyDuringASession() {
        assertFalse(PcBridge.send(tmp.root, PcLink.CLOSE)); assertFalse(PcBridge.running(tmp.root))
        PcBridge.init(tmp.root, token)
        assertTrue(PcBridge.running(tmp.root)); assertTrue(PcBridge.send(tmp.root, PcLink.CLOSE))
        assertTrue(PcBridge.poll(tmp.root, token)!!.endsWith("|com.droiddesk.close"))
        val later = System.currentTimeMillis() + 30_000
        assertFalse(PcBridge.running(tmp.root, later)); assertFalse(PcBridge.send(tmp.root, PcLink.CLOSE, now = later))
    }

    @Test fun onlyTwoReportFilesAreReadable() {
        assertTrue(PcBridge.readable("pc-app-catalog.json"))
        assertTrue(PcBridge.readable("pc-encoder-capabilities.json"))
        assertFalse(PcBridge.readable("pc-window-session"))
        assertFalse(PcBridge.readable("../shared_prefs/x.xml"))
    }
}
