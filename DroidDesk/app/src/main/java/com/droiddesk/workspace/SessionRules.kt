package com.droiddesk.workspace

/** Monotonic, foreground-only debounce; never equates USB enumeration with video output. */
internal class StableDisplayGate(private val settleMs: Long = 1200L) {
    private var candidate: String? = null
    private var since = 0L
    fun reset() { candidate = null; since = 0L }
    fun ready(key: String?, now: Long): Boolean {
        if (key == null) { reset(); return false }
        if (key != candidate || now < since) { candidate = key; since = now; return false }
        return now - since >= settleMs
    }
}

internal data class ObservedBounds(val left: Int, val top: Int, val right: Int, val bottom: Int) {
    val valid get() = right > left && bottom > top
    fun overlaps(other: ObservedBounds): Boolean =
        maxOf(left, other.left) < minOf(right, other.right) &&
        maxOf(top, other.top) < minOf(bottom, other.bottom)
}

internal enum class PlacementEvidence { UNAVAILABLE, OVERLAPPING, SEPARATE }
internal fun placementEvidence(a: ObservedBounds?, b: ObservedBounds?): PlacementEvidence =
    if (a == null || b == null || !a.valid || !b.valid) PlacementEvidence.UNAVAILABLE
    else if (a.overlaps(b)) PlacementEvidence.OVERLAPPING else PlacementEvidence.SEPARATE
