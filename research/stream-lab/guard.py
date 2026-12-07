"""Bound suspend wait and EOS polling; do not pretend vendor codec calls are interruptible."""
from common import JAVA,replace
def apply(root):
    p=JAVA+"video/CaptureControl.java"
    replace(root,p,"    private boolean suspended;","    private boolean suspended;\n    private boolean terminated;")
    replace(root,p,"        if (suspended != value) {","        if (!terminated && suspended != value) {")
    replace(root,p,"        if ((reset & RESET_REASON_TERMINATED) != 0) {","        if (terminated) {")
    replace(root,p,"generation == focusGeneration && (reset & RESET_REASON_TERMINATED) == 0","generation == focusGeneration && !terminated")
    replace(root,p,"""        while (suspended && (reset & RESET_REASON_TERMINATED) == 0) {
            try {
                wait();""","""        long deadline = System.nanoTime() + java.util.concurrent.TimeUnit.MINUTES.toNanos(10);
        while (suspended && !terminated) {
            long remaining = deadline - System.nanoTime();
            if (remaining <= 0) {
                reset(RESET_REASON_TERMINATED);
                return false;
            }
            try {
                java.util.concurrent.TimeUnit.NANOSECONDS.timedWait(this, remaining);""")
    replace(root,p,"        return (reset & RESET_REASON_TERMINATED) == 0;","        return !terminated;")
    replace(root,p,"            ++focusGeneration;\n            if (labExecutor","            terminated = true;\n            ++focusGeneration;\n            if (labExecutor")
    replace(root,p,"        this.runningMediaCodec = runningMediaCodec;","""        this.runningMediaCodec = runningMediaCodec;
        if (runningMediaCodec != null && reset != 0) {
            try {
                runningMediaCodec.signalEndOfInputStream();
            } catch (IllegalStateException e) {
                // Vendor codec may reject EOS; polling guard handles pending reset.
            }
        }""")
    p=JAVA+"video/SurfaceEncoder.java"
    replace(root,p,"        boolean eos;\n        do {\n            int outputBufferId = codec.dequeueOutputBuffer(bufferInfo, -1);","""        boolean eos;
        long resetSeenAt = 0;
        do {
            int outputBufferId = codec.dequeueOutputBuffer(bufferInfo, 100_000);
            if (captureControl.isResetRequested()) {
                long now = SystemClock.elapsedRealtime();
                if (resetSeenAt == 0) {
                    resetSeenAt = now;
                } else if (now - resetSeenAt > 2500 && outputBufferId < 0) {
                    Ln.w("DDLAB pending EOS timeout; leaving output loop");
                    return;
                }
            }""")
