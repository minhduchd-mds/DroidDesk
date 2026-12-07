"""Experimental control protocol; matching patched client/server required."""
from common import JAVA,replace
def apply(root):
    java=JAVA+"control/"
    replace(root,java+"ControlMessage.java","    public static final int TYPE_SCAN_FILE = 22;","""    public static final int TYPE_SCAN_FILE = 22;
    public static final int TYPE_DDLAB_SUSPEND = 23;
    public static final int TYPE_DDLAB_RESUME = 24;
    public static final int TYPE_DDLAB_BACKGROUND = 25;
    public static final int TYPE_DDLAB_FOREGROUND = 26;""")
    replace(root,java+"ControlMessageReader.java","            case ControlMessage.TYPE_RESET_VIDEO:","""            case ControlMessage.TYPE_DDLAB_SUSPEND:
            case ControlMessage.TYPE_DDLAB_RESUME:
            case ControlMessage.TYPE_DDLAB_BACKGROUND:
            case ControlMessage.TYPE_DDLAB_FOREGROUND:
            case ControlMessage.TYPE_RESET_VIDEO:""")
    replace(root,java+"Controller.java","            case ControlMessage.TYPE_RESET_VIDEO:\n                resetVideo();","""            case ControlMessage.TYPE_DDLAB_SUSPEND:
            case ControlMessage.TYPE_DDLAB_RESUME:
            case ControlMessage.TYPE_DDLAB_BACKGROUND:
            case ControlMessage.TYPE_DDLAB_FOREGROUND:
                if (surfaceCapture instanceof NewDisplayCapture && surfaceCapture.getCaptureControl() != null) {
                    CaptureControl cc = surfaceCapture.getCaptureControl();
                    if (type == ControlMessage.TYPE_DDLAB_SUSPEND || type == ControlMessage.TYPE_DDLAB_RESUME) {
                        cc.setSuspended(type == ControlMessage.TYPE_DDLAB_SUSPEND);
                    } else {
                        cc.setBackground(type == ControlMessage.TYPE_DDLAB_BACKGROUND);
                    }
                }
                return true;
            case ControlMessage.TYPE_RESET_VIDEO:
                resetVideo();""")
    replace(root,"app/src/control_msg.h","    SC_CONTROL_MSG_TYPE_SCAN_FILE,","""    SC_CONTROL_MSG_TYPE_SCAN_FILE,
    SC_CONTROL_MSG_TYPE_DDLAB_SUSPEND,
    SC_CONTROL_MSG_TYPE_DDLAB_RESUME,
    SC_CONTROL_MSG_TYPE_DDLAB_BACKGROUND,
    SC_CONTROL_MSG_TYPE_DDLAB_FOREGROUND,""")
    replace(root,"app/src/control_msg.c","        case SC_CONTROL_MSG_TYPE_RESET_VIDEO:\n        case SC_CONTROL_MSG_TYPE_CAMERA_ZOOM_IN:","""        case SC_CONTROL_MSG_TYPE_DDLAB_SUSPEND:
        case SC_CONTROL_MSG_TYPE_DDLAB_RESUME:
        case SC_CONTROL_MSG_TYPE_DDLAB_BACKGROUND:
        case SC_CONTROL_MSG_TYPE_DDLAB_FOREGROUND:
        case SC_CONTROL_MSG_TYPE_RESET_VIDEO:
        case SC_CONTROL_MSG_TYPE_CAMERA_ZOOM_IN:""")
    replace(root,"app/src/control_msg.c",'        case SC_CONTROL_MSG_TYPE_RESET_VIDEO:\n            LOG_CMSG("reset video");','''        case SC_CONTROL_MSG_TYPE_DDLAB_SUSPEND:
        case SC_CONTROL_MSG_TYPE_DDLAB_RESUME:
        case SC_CONTROL_MSG_TYPE_DDLAB_BACKGROUND:
        case SC_CONTROL_MSG_TYPE_DDLAB_FOREGROUND:
            LOG_CMSG("DroidDesk lab control %u", (unsigned) msg->type);
            break;
        case SC_CONTROL_MSG_TYPE_RESET_VIDEO:
            LOG_CMSG("reset video");''')
