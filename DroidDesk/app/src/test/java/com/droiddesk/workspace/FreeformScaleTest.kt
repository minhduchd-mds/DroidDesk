package com.droiddesk.workspace

import org.junit.Assert.*
import org.junit.Test

class FreeformScaleTest {
    // Số đo thật trên Xiaomi M2101K6G (MIUI, Android 13): Maps freeform bounds [255,82][971,560], freeFormScale=0.7.
    @Test fun visualShrinksFromTopLeft() {
        assertArrayEquals(intArrayOf(255, 82, 756, 417), FreeformScale.visual(255, 82, 971, 560, 0.7f))
    }

    @Test fun logicalIsInverseOfVisualWhenOnlyMoving() {
        val v = FreeformScale.visual(255, 82, 971, 560, 0.7f)
        assertArrayEquals(intArrayOf(255, 82, 971, 560), FreeformScale.logical(v[0], v[1], v[2], v[3], 0.7f, 716, 478))
    }

    @Test fun dragKeepsSizeAcrossRoundTrips() {
        // Kéo nhiều lần liên tiếp: cửa sổ không được lệch dần vì làm tròn.
        var r = intArrayOf(255, 82, 971, 560)
        repeat(50) { i ->
            val v = FreeformScale.visual(r[0], r[1], r[2], r[3], 0.7f)
            r = FreeformScale.logical(v[0] + i, v[1] + 1, v[2] + i, v[3] + 1, 0.7f, r[2] - r[0], r[3] - r[1])
        }
        assertEquals(716, r[2] - r[0])
        assertEquals(478, r[3] - r[1])
    }

    @Test fun resizeUsesNewSizeOverScale() {
        // Phóng to: kích thước nhìn thấy mới 1400x700 -> kích thước logic 2000x1000.
        assertArrayEquals(intArrayOf(0, 88, 2000, 1088), FreeformScale.logical(0, 88, 1400, 788, 0.7f, 716, 478))
    }

    @Test fun noScaleLeavesRectUntouched() {
        assertArrayEquals(intArrayOf(10, 20, 810, 620), FreeformScale.visual(10, 20, 810, 620, 1f))
        assertArrayEquals(intArrayOf(10, 20, 810, 620), FreeformScale.logical(10, 20, 810, 620, 1f))
    }

    @Test fun badScaleFallsBackToOne() {
        assertEquals(1f, FreeformScale.sane(null), 0f)
        assertEquals(1f, FreeformScale.sane(0f), 0f)
        assertEquals(1f, FreeformScale.sane(-0.5f), 0f)
        assertEquals(1f, FreeformScale.sane(Float.NaN), 0f)
        assertEquals(1f, FreeformScale.sane(1.4f), 0f)
        assertEquals(0.7f, FreeformScale.sane(0.7f), 0f)
    }
}
