"""Release the actual codec on suspend, retain display object; task continuity is experimental."""
from common import JAVA,replace
def apply(root):
    video=JAVA+"video/"
    replace(root,video+"CaptureControl.java","    private int reset = 0;","""    private int reset = 0;
    private boolean suspended;
    private boolean background;

    public synchronized boolean isSuspended() {
        return suspended;
    }
    public synchronized boolean isBackground() {
        return background;
    }

    public synchronized void setSuspended(boolean value) {
        if (suspended != value) {
            suspended = value;
            reset(RESET_REASON_CLIENT_RESET);
        }
    }

    public synchronized void setBackground(boolean value) {
        if (background != value) {
            background = value;
            reset(RESET_REASON_CLIENT_RESET);
        }
    }

    public synchronized boolean awaitResume() throws java.io.IOException {
        while (suspended && (reset & RESET_REASON_TERMINATED) == 0) {
            try {
                wait();
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                throw new java.io.IOException("Interrupted during suspend", e);
            }
        }
        return (reset & RESET_REASON_TERMINATED) == 0;
    }""")
    replace(root,video+"CaptureControl.java","        reset |= reason;","        reset |= reason;\n        notifyAll();")
    replace(root,video+"NewDisplayCapture.java","    @Override\n    public void stop() {","""    // Lab: preserve the VirtualDisplay object, but Android may still hide or restart its task.
    public synchronized void detachForSuspend() {
        if (virtualDisplay != null) {
            virtualDisplay.setSurface(null);
        }
    }

    @Override
    public void stop() {""")
    replace(root,video+"SurfaceEncoder.java","            do {\n                int resetReasons","""            boolean wasSuspended = false;
            do {
                if (captureControl.isSuspended() && capture instanceof NewDisplayCapture) {
                    ((NewDisplayCapture) capture).detachForSuspend();
                    mediaCodec.release();
                    mediaCodec = null;
                    Ln.i("DDLAB RELEASED");
                    if (!captureControl.awaitResume() || stopped.get()) {
                        break;
                    }
                    mediaCodec = createMediaCodec(codec, encoderName);
                    wasSuspended = true;
                }
                int resetReasons""")
    replace(root,video+"SurfaceEncoder.java","                    mediaCodecStarted = true;","""                    mediaCodecStarted = true;
                    if (wasSuspended) {
                        Ln.i("DDLAB RECREATED");
                        wasSuspended = false;
                    }""")
    replace(root,video+"SurfaceEncoder.java","                    if (captureStarted) {\n                        capture.stop();","""                    if (captureStarted) {
                        if (captureControl.isSuspended() && capture instanceof NewDisplayCapture) {
                            ((NewDisplayCapture) capture).detachForSuspend();
                        }
                        capture.stop();""")
    replace(root,video+"SurfaceEncoder.java","            mediaCodec.release();\n            capture.release();","""            try {
                if (mediaCodec != null) {
                    mediaCodec.release();
                }
            } finally {
                capture.release();
            }""")
