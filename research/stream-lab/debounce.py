"""Coalesce short focus excursions before requesting an encoder reset."""
from common import JAVA,replace
def apply(root):
    p=JAVA+"video/CaptureControl.java"
    replace(root,p,"    private boolean background;","""    private boolean background;
    private java.util.concurrent.ScheduledExecutorService labExecutor;
    private java.util.concurrent.ScheduledFuture<?> pendingBackground;
    private long focusGeneration;""")
    replace(root,p,"""    public synchronized void setBackground(boolean value) {
        if (background != value) {
            background = value;
            reset(RESET_REASON_CLIENT_RESET);
        }
    }""","""    public synchronized void setBackground(boolean value) {
        if ((reset & RESET_REASON_TERMINATED) != 0) {
            return;
        }
        long generation = ++focusGeneration;
        if (pendingBackground != null) {
            pendingBackground.cancel(false);
            pendingBackground = null;
        }
        if (value == background) {
            return;
        }
        if (!value) {
            background = false;
            reset(RESET_REASON_CLIENT_RESET);
            return;
        }
        if (labExecutor == null) {
            labExecutor = java.util.concurrent.Executors.newSingleThreadScheduledExecutor(r -> {
                Thread t = new Thread(r, "ddlab-focus");
                t.setDaemon(true);
                return t;
            });
        }
        pendingBackground = labExecutor.schedule(() -> {
            synchronized (CaptureControl.this) {
                if (generation == focusGeneration && (reset & RESET_REASON_TERMINATED) == 0) {
                    pendingBackground = null;
                    background = true;
                    if (!suspended) {
                        reset(RESET_REASON_CLIENT_RESET);
                    }
                }
            }
        }, 900, java.util.concurrent.TimeUnit.MILLISECONDS);
    }""")
    replace(root,p,"        reset |= reason;\n        notifyAll();","""        reset |= reason;
        if ((reason & RESET_REASON_TERMINATED) != 0) {
            ++focusGeneration;
            if (labExecutor != null) {
                labExecutor.shutdownNow();
            }
        }
        notifyAll();""")
