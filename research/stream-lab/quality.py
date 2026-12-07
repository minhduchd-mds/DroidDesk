"""Experimental focus-driven cap changes via encoder reconfiguration, not in-place setParameters."""
from common import JAVA,replace
def apply(root):
    p=JAVA+"video/SurfaceEncoder.java"
    replace(root,p,"                capture.prepare();\n                Size size = capture.getSize();","""                boolean background = captureControl.isBackground();
                int requestedBitRate = background ? Math.min(videoBitRate, Math.max(250000, videoBitRate / 3)) : videoBitRate;
                float requestedFps = background ? (maxFps > 0 ? Math.min(maxFps, 15) : 15) : maxFps;
                format = createFormat(codec.getMimeType(), requestedBitRate, requestedFps, codecOptions);
                capture.prepare();
                Size size = capture.getSize();""")
    replace(root,p,"                    mediaCodecStarted = true;\n                    if (wasSuspended)","""                    mediaCodecStarted = true;
                    Ln.i("DDLAB PROFILE " + (background ? "background" : "foreground") + " bitrate=" + requestedBitRate + " fps_cap=" + requestedFps);
                    if (wasSuspended)""")
