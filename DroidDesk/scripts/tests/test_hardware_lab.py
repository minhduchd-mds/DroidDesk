import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import hardware_lab as h

class HardwareLabTests(unittest.TestCase):
    def test_all_capture(self):
        with tempfile.TemporaryDirectory() as d:
            runner=Mock(return_value=subprocess.CompletedProcess([],0,'data',''))
            self.assertTrue(h.capture('device',Path(d)/'capture',runner))
            self.assertEqual(runner.call_count,len(h.COMMANDS))
            self.assertEqual(runner.call_args_list[0].args[0][:3],['adb','-s','device'])
    def test_partial_capture(self):
        with tempfile.TemporaryDirectory() as d:
            runner=Mock(side_effect=[subprocess.TimeoutExpired('adb',20)]+[subprocess.CompletedProcess([],0,'','')]*(len(h.COMMANDS)-1))
            out=Path(d)/'capture';self.assertFalse(h.capture(None,out,runner))
            self.assertEqual(json.loads((out/'manifest.json').read_text())['commands']['display.txt']['status'],'unavailable')
    def test_nonzero(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(h.capture(None,Path(d)/'capture',Mock(return_value=subprocess.CompletedProcess([],1,'','error'))))
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(FileExistsError): h.capture(None,d,Mock())
    def test_resize_requires_confirmation(self):
        r=Mock()
        with self.assertRaises(ValueError): h.resize(None,1,(0,0,800,600),False,r)
        r.assert_not_called()
    def test_invalid_bounds(self):
        for rect in [(0,0,0,50),(-1,0,10,10),(0,0,20000,50),(20,20,10,10)]:
            with self.assertRaises(ValueError): h.resize(None,1,rect,True,Mock())
    def test_resize_command(self):
        r=Mock(return_value=subprocess.CompletedProcess([],0));self.assertEqual(h.resize('phone',12,(20,30,800,600),True,r),0)
        self.assertEqual(r.call_args.args[0],['adb','-s','phone','shell','am','task','resize','12','20','30','800','600'])
    def test_resize_failure(self):
        self.assertEqual(h.resize(None,1,(0,0,800,600),True,Mock(return_value=subprocess.CompletedProcess([],1))),1)

if __name__=='__main__':unittest.main()
