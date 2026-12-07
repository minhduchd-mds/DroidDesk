"""Keep the experimental encoder method within upstream style limits and guard cleanup."""
from common import JAVA,replace
def apply(root):
    p=JAVA+"video/SurfaceEncoder.java"
    replace(root,p,"""                if (captureControl.isSuspended() && capture instanceof NewDisplayCapture) {
                    ((NewDisplayCapture) capture).detachForSuspend();
                    mediaCodec.release();
                    mediaCodec = null;
                    Ln.i("DDLAB RELEASED");
                    capture.reportLabState(1);""","""                if (captureControl.isSuspended() && capture instanceof NewDisplayCapture) {
                    releaseForLabSuspend(mediaCodec);
                    mediaCodec = null;""")
    replace(root,p,"""                    if (captureStarted) {
                        if (captureControl.isSuspended() && capture instanceof NewDisplayCapture) {
                            ((NewDisplayCapture) capture).detachForSuspend();
                        }
                        capture.stop();
                    }
                    if (mediaCodecStarted) {
                        try {
                            mediaCodec.stop();
                        } catch (IllegalStateException e) {
                            // ignore (just in case)
                        }
                    }
                    mediaCodec.reset();
                    if (surface != null) {
                        surface.release();
                    }""","""                    cleanupIteration(mediaCodec, surface, captureStarted, mediaCodecStarted);""")
    replace(root,p,"    private boolean prepareRetry(MediaCodecInfo.VideoCapabilities caps, Size currentSize) {","""    private void releaseForLabSuspend(MediaCodec mediaCodec) {
        ((NewDisplayCapture) capture).detachForSuspend();
        mediaCodec.release();
        Ln.i("DDLAB RELEASED");
        capture.reportLabState(1);
    }

    private void cleanupIteration(MediaCodec mediaCodec, Surface surface, boolean captureStarted, boolean mediaCodecStarted) {
        try {
            if (captureStarted) {
                if (captureControl.isSuspended() && capture instanceof NewDisplayCapture) {
                    ((NewDisplayCapture) capture).detachForSuspend();
                }
                capture.stop();
            }
            if (mediaCodecStarted) {
                try {
                    mediaCodec.stop();
                } catch (IllegalStateException e) {
                    // Vendor codec may already have stopped.
                }
            }
            mediaCodec.reset();
        } finally {
            if (surface != null) {
                surface.release();
            }
        }
    }

    private boolean prepareRetry(MediaCodecInfo.VideoCapabilities caps, Size currentSize) {""")
