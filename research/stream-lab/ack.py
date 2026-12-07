"""Session-local actual codec state reports over the existing reverse control channel."""
from common import JAVA,replace
def apply(root):
    control=JAVA+"control/"
    video=JAVA+"video/"
    replace(root,control+"DeviceMessage.java","    public static final int TYPE_UHID_OUTPUT = 2;","""    public static final int TYPE_UHID_OUTPUT = 2;
    public static final int TYPE_DDLAB_STATE = 3;

    public static DeviceMessage createLabState(int state) {
        DeviceMessage event = new DeviceMessage();
        event.type = TYPE_DDLAB_STATE;
        event.id = state;
        return event;
    }""")
    replace(root,control+"DeviceMessageWriter.java","            case DeviceMessage.TYPE_CLIPBOARD:","""            case DeviceMessage.TYPE_DDLAB_STATE:
                dos.writeByte(msg.getId());
                break;
            case DeviceMessage.TYPE_CLIPBOARD:""")
    replace(root,video+"SurfaceCapture.java","    private CaptureControl captureControl;","""    private CaptureControl captureControl;
    public interface LabStateListener {
        void onState(int state);
    }

    private LabStateListener labStateListener;

    public void setLabStateListener(LabStateListener listener) {
        labStateListener = listener;
    }

    public void reportLabState(int state) {
        if (labStateListener != null) {
            labStateListener.onState(state);
        }
    }""")
    replace(root,control+"Controller.java","        this.surfaceCapture = surfaceCapture;","""        this.surfaceCapture = surfaceCapture;
        if (sender != null && surfaceCapture instanceof NewDisplayCapture) {
            surfaceCapture.setLabStateListener(state -> sender.send(DeviceMessage.createLabState(state)));
        }""")
    replace(root,video+"SurfaceEncoder.java",'                    Ln.i("DDLAB RELEASED");','                    Ln.i("DDLAB RELEASED");\n                    capture.reportLabState(1);')
    replace(root,video+"SurfaceEncoder.java",'                        Ln.i("DDLAB RECREATED");','                        Ln.i("DDLAB RECREATED");\n                        capture.reportLabState(2);')
    replace(root,video+"SurfaceEncoder.java",'                    Ln.i("DDLAB PROFILE " + (background ? "background" : "foreground") + " bitrate=" + requestedBitRate + " fps_cap=" + requestedFps);','                    Ln.i("DDLAB PROFILE " + (background ? "background" : "foreground") + " bitrate=" + requestedBitRate + " fps_cap=" + requestedFps);\n                    if (capture instanceof NewDisplayCapture) {\n                        capture.reportLabState(background ? 3 : 4);\n                    }')
    replace(root,"app/src/device_msg.h","    DEVICE_MSG_TYPE_UHID_OUTPUT,","    DEVICE_MSG_TYPE_UHID_OUTPUT,\n    DEVICE_MSG_TYPE_DDLAB_STATE,")
    replace(root,"app/src/device_msg.h","    union {\n","    union {\n        uint8_t lab_state;\n")
    replace(root,"app/src/device_msg.c","        case DEVICE_MSG_TYPE_CLIPBOARD: {","""        case DEVICE_MSG_TYPE_DDLAB_STATE:
            if (len < 2) {
                return 0;
            }
            if (buf[1] < 1 || buf[1] > 4) {
                return -1;
            }
            msg->lab_state = buf[1];
            return 2;
        case DEVICE_MSG_TYPE_CLIPBOARD: {""")
    replace(root,"app/src/receiver.c","        case DEVICE_MSG_TYPE_CLIPBOARD: {","""        case DEVICE_MSG_TYPE_DDLAB_STATE:
            LOGI("DDLAB ACK STATE %u", (unsigned) msg->lab_state);
            break;
        case DEVICE_MSG_TYPE_CLIPBOARD: {""")
