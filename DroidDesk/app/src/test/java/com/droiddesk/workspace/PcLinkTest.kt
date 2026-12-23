package com.droiddesk.workspace

import org.junit.Assert.*
import org.junit.Test

class PcLinkTest {
    private var now = 50_000L
    private val link = PcLink { now }

    @Test fun connectedOnlyWhileTheComputerKeepsAsking() {
        assertFalse(link.connected())
        link.hello("MacBook-Pro"); assertTrue(link.connected()); assertEquals("MacBook-Pro", link.name)
        now += PcLink.SEEN_MS; assertFalse(link.connected())
    }

    @Test fun openRequestIsDeliveredExactlyOnce() {
        assertFalse(link.hello("PC"))
        link.requestOpen(); assertTrue(link.waiting())
        assertTrue(link.hello("PC")); assertFalse(link.hello("PC")); assertFalse(link.waiting())
    }

    @Test fun oldRequestExpires() {
        link.requestOpen(); now += PcLink.ASK_MS
        assertFalse("bấm từ lâu thì không tự mở bất ngờ", link.hello("PC"))
    }

    @Test fun computerNameIsCleaned() { link.hello("a<b>|c\n" + "x".repeat(80)); assertEquals(40, link.name.length); assertTrue(link.name.startsWith("abcx")) }
}
