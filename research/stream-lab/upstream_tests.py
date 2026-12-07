from common import replace
def apply(root):
    p="server/src/test/java/com/genymobile/scrcpy/control/ControlMessageReaderTest.java"
    replace(root,p,"public class ControlMessageReaderTest {","""public class ControlMessageReaderTest {

    @Test
    public void testDroidDeskLabControl() throws IOException {
        byte[] bytes = {23, 24, 25, 26};
        ControlMessageReader reader = new ControlMessageReader(new ByteArrayInputStream(bytes));
        for (int expected = 23; expected <= 26; ++expected) {
            Assert.assertEquals(expected, reader.read().getType());
        }
    }""")
    p=root/"server/src/test/java/com/genymobile/scrcpy/video/CaptureControlLabTest.java"
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text("""package com.genymobile.scrcpy.video;

import org.junit.Assert;
import org.junit.Test;

public class CaptureControlLabTest {
    @Test
    public void testStateAndTermination() throws Exception {
        CaptureControl c = new CaptureControl();
        c.setSuspended(true);
        Assert.assertTrue(c.isSuspended());
        Assert.assertTrue(c.isResetRequested());
        c.setBackground(true);
        c.setBackground(false);
        Assert.assertFalse(c.isBackground());
        c.setSuspended(false);
        Assert.assertTrue(c.awaitResume());
        c.setSuspended(true);
        c.reset(CaptureControl.RESET_REASON_TERMINATED);
        Assert.assertFalse(c.awaitResume());
    }
}
""",encoding="utf-8")
    replace(root,"app/tests/test_control_msg_serialize.c","int main(int argc, char *argv[]) {","""static void test_ddlab_controls(void) {
    for (unsigned type = 23; type <= 26; ++type) {
        struct sc_control_msg msg = {.type = type};
        uint8_t buf[SC_CONTROL_MSG_MAX_SIZE];
        assert(sc_control_msg_serialize(&msg, buf) == 1);
        assert(buf[0] == type);
    }
}

int main(int argc, char *argv[]) {""")
    replace(root,"app/tests/test_control_msg_serialize.c","    test_serialize_scan_file();\n    return 0;","    test_serialize_scan_file();\n    test_ddlab_controls();\n    return 0;")
