package com.droiddesk.workspace

import org.junit.Assert.*
import org.junit.Test

class SessionRulesTest {
    @Test fun waitsForStableDisplay() {
        val g = StableDisplayGate()
        assertFalse(g.ready("2:1920", 0))
        assertFalse(g.ready("2:1920", 1199))
        assertTrue(g.ready("2:1920", 1200))
    }
    @Test fun reconnectAndModeChangeRestartTimer() {
        val g = StableDisplayGate()
        assertFalse(g.ready("2:1920", 0))
        assertFalse(g.ready(null, 1300))
        assertFalse(g.ready("2:1920", 1400))
        assertFalse(g.ready("2:3840", 2600))
        assertTrue(g.ready("2:3840", 3800))
    }
    @Test fun multipleDisplaysAndBackgroundReset() {
        val g = StableDisplayGate()
        g.ready("2", 0)
        g.reset()
        assertFalse(g.ready("2", 5000))
        assertFalse(g.ready(null, 9000))
        assertFalse(g.ready("2", 10000))
    }
    @Test fun monotonicClockRollbackResets() {
        val g = StableDisplayGate()
        g.ready("2", 5000)
        assertFalse(g.ready("2", 100))
        assertTrue(g.ready("2", 1300))
    }
    @Test fun separateAndOverlappingBounds() {
        val a = ObservedBounds(0, 0, 500, 400)
        assertEquals(PlacementEvidence.SEPARATE, placementEvidence(a, ObservedBounds(500, 0, 1000, 400)))
        assertEquals(PlacementEvidence.OVERLAPPING, placementEvidence(a, ObservedBounds(400, 0, 1000, 400)))
        assertEquals(PlacementEvidence.UNAVAILABLE, placementEvidence(a, null))
        assertEquals(PlacementEvidence.UNAVAILABLE, placementEvidence(a, ObservedBounds(0, 0, 0, 400)))
    }
}
