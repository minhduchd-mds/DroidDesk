import json,os,tempfile,unittest
from pathlib import Path
import tkinter as tk
from tkinter import ttk
from mxui_commands import fold,filter_commands
from mxui_prefs import load_mode,save_mode,switch_message,load_auto_open,save_auto_open
from mxui_dashboard import MxuiDashboard,OPEN_GRACE

class Proc:
    def __init__(self,exit=None):self.exit=exit
    def poll(self):return self.exit

class PureTests(unittest.TestCase):
    def test_fold_vietnamese(self):
        self.assertEqual(fold("Đóng ứng dụng"),"dong ung dung")
        self.assertEqual(fold("Wi-Fi"),"wifi")
    def test_filter(self):
        cmds=[{"label":"Chẩn đoán USB / ADB","keywords":"bao cao"},{"label":"Kết nối Wi-Fi","keywords":""},{"label":"Ghép cặp Wi-Fi","keywords":""}]
        self.assertEqual([c["label"] for c in filter_commands("chan doan",cmds)],["Chẩn đoán USB / ADB"])
        self.assertEqual(len(filter_commands("wifi",cmds)),2)
        self.assertEqual(len(filter_commands("",cmds)),3)
        self.assertEqual(filter_commands("zzzz",cmds),[])
    def test_prefs_roundtrip_and_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            p=os.path.join(d,"sub","ui.json")
            self.assertEqual(load_mode(p,env={}),"mxui")
            save_mode("legacy",p);self.assertEqual(load_mode(p,env={}),"legacy")
            self.assertEqual(load_mode(p,env={"DROIDDESK_UI":"mxui"}),"mxui")
            Path(p).write_text("{hỏng",encoding="utf-8");self.assertEqual(load_mode(p,env={}),"mxui")
            Path(p).write_text(json.dumps({"ui":"khác"}),encoding="utf-8");self.assertEqual(load_mode(p,env={}),"mxui")
            with self.assertRaises(ValueError):save_mode("khác",p)
        self.assertIn("MXUI",switch_message("mxui"))
    def test_auto_open_flag(self):
        with tempfile.TemporaryDirectory() as d:
            p=os.path.join(d,"ui.json")
            self.assertTrue(load_auto_open(p))
            save_auto_open(False,p);self.assertFalse(load_auto_open(p))
            save_mode("legacy",p);self.assertFalse(load_auto_open(p));self.assertEqual(load_mode(p,env={}),"legacy")
            Path(p).write_text(json.dumps({"auto_open":"x"}),encoding="utf-8");self.assertTrue(load_auto_open(p))

def labels(menu):return [menu.entrycget(i,"label") for i in range(menu.index("end")+1) if menu.type(i)=="command"]
def widgets(w):
    for c in w.winfo_children():
        yield c;yield from widgets(c)

class OneWindowTests(unittest.TestCase):
    """Chỉ một cửa sổ: khung chờ Desktop C hiện ngay, nhường chỗ cho Desktop Android, quay lại khi mất kết nối."""
    def setUp(self):
        try:self.root=root=tk.Tk()
        except tk.TclError as e:self.skipTest("No graphical Tk display: "+str(e))
        os.environ["DROIDDESK_HOME"]=tempfile.mkdtemp()
        for name,value in {"serial":"A","audio_mode":"Máy tính","codec":"aac","performance":"Cân bằng","audio_status":"Chưa kết nối","status":"Sẵn sàng","error_text":""}.items():
            setattr(root,name,tk.StringVar(root,value=value))
        for name in ("screen_off","keep_awake"):setattr(root,name,tk.BooleanVar(root,value=False))
        root.exiting=False;root.busy=False;root.adb="test";root.scrcpy="test";root.states={"A":"device"}
        root.desktop_package="com.droiddesk.workspace";root.processes={};root.terminate_deadlines={};root.phone_prefs={}
        root.device_models={"A":"Redmi Note 10 Pro"};root.closed_by_phone=set();root.desktop_exit=0;root.open_stage=0
        self.key=("A",root.desktop_package);self.calls=[];self.now=[100.0];self.quits=[];self.shown=True
        for name in ("device_changed","refresh","pair_wifi","connect_wifi","test_connection","diagnose_usb","restart_adb","recover_desktop",
                     "open_native_files","toggle_audio_only","window_action"):
            setattr(root,name,lambda *a,n=name,**k:self.calls.append(n))
        root.desktop_visible=lambda proc,age:self.shown
        root.close=lambda:self.calls.append("close")
        root.quit_now=lambda:(self.quits.append(1),setattr(root,"exiting",True))
    def tearDown(self):
        os.environ.pop("DROIDDESK_HOME",None);self.root.exiting=True
        for job in self.root.tk.splitlist(self.root.tk.call("after","info")):self.root.after_cancel(job)
        self.root.destroy()
    def view(self):
        v=MxuiDashboard(self.root,{},("Máy tính","Điện thoại"),{"Cân bằng":{}});v.clock=lambda:self.now[0]
        if v.open_requested_at is not None:v.open_requested_at=self.now[0]
        self.root.update();return v
    def visible(self):
        self.root.update_idletasks();self.root.update();return self.root.state()!="withdrawn"
    def start(self):self.root.processes[self.key]=(Proc(),None)
    def opened(self):return self.calls.count("recover_desktop")

    def test_shell_shows_at_once_then_desktop_takes_its_place(self):
        v=self.view();self.assertTrue(self.visible());self.assertEqual(self.opened(),1);self.assertEqual(v.view.shell.phase,"preparing")
        self.shown=False;self.start();v.tick();self.now[0]+=2;v.tick()
        self.assertTrue(self.visible(),"Desktop chưa hiện hình thì khung chờ còn nguyên")
        self.shown=True;v.tick();self.assertFalse(self.visible())
        self.now[0]+=60;self.root.processes.clear();v.tick();self.assertEqual(self.quits,[1])
    def test_auto_open_once_per_plug(self):
        v=self.view();v.tick();v.tick();self.assertEqual(self.opened(),1)
        self.root.states={};v.tick();self.root.states={"A":"device"};v.tick();self.assertEqual(self.opened(),2)
    def test_no_phone_shows_guide_immediately(self):
        self.root.states={};self.root.serial.set("");v=self.view()
        self.assertTrue(self.visible());self.assertEqual(v.view.shell.phase,"searching");self.assertEqual(self.opened(),0)
        self.root.states={"B":"unauthorized"};v.tick();self.assertEqual(v.view.shell.phase,"unauthorized")
    def test_unplug_returns_to_shell_before_adb_notices(self):
        v=self.view();self.start();v.tick();self.now[0]+=60
        self.root.desktop_exit=2;self.root.processes.clear();v.tick()          # adb vẫn còn báo "device"
        self.assertEqual(self.quits,[]);self.assertTrue(self.visible());self.assertEqual(v.view.shell.phase,"lost")
        self.now[0]+=6;v.tick();self.assertEqual(v.view.shell.phase,"ready","máy vẫn còn đó thì phải có nút mở lại")
        self.root.states={};v.tick();self.assertEqual(v.view.shell.phase,"lost")
        self.root.states={"A":"device"};v.tick();self.assertEqual(self.opened(),2);self.assertEqual(v.view.shell.phase,"preparing")
    def test_replug_with_two_phones_leaves_lost(self):
        v=self.view();self.start();v.tick();self.now[0]+=60
        self.root.desktop_exit=2;self.root.processes.clear();self.root.states={};v.tick();self.assertEqual(v.view.shell.phase,"lost")
        self.root.serial.set("");self.root.states={"A":"device","B":"device"};v.tick();self.assertEqual(v.view.shell.phase,"choose")
    def test_replug_between_two_ticks_still_reopens(self):
        v=self.view();self.start();v.tick();self.now[0]+=60
        self.root.desktop_exit=2;self.root.processes.clear();v.tick();self.assertEqual(v.view.shell.phase,"lost")
        v.devices_left({"A"});v.tick();self.assertEqual(self.opened(),2);self.assertEqual(v.view.shell.phase,"preparing")
    def test_replug_unauthorized_leaves_lost(self):
        v=self.view();self.start();v.tick();self.now[0]+=60
        self.root.desktop_exit=2;self.root.processes.clear();self.root.states={};v.tick()
        self.root.states={"A":"unauthorized"};v.tick();self.assertEqual(v.view.shell.phase,"unauthorized")
    def test_locked_phone_waits_without_error(self):
        v=self.view();self.root.unlock_wait={"A"};v.tick();self.now[0]+=OPEN_GRACE+60;v.tick()
        self.assertEqual(v.view.shell.phase,"locked");self.assertEqual(self.root.error_text.get(),"")
        self.root.unlock_wait.clear();v.manual_open();v.tick();self.assertEqual(v.view.shell.phase,"preparing")
    def test_failure_is_shown_with_retry(self):
        v=self.view();self.start();v.tick();self.now[0]+=2
        self.root.desktop_exit=1;self.root.processes.clear();self.root.error_text.set("máy không mã hoá được");v.tick()
        self.assertEqual(self.quits,[]);self.assertEqual(v.view.shell.phase,"error");self.assertEqual(v.view.shell.main,("Thử lại","open"))
        v.act("open");self.assertEqual(self.opened(),2);self.assertEqual(self.root.error_text.get(),"")
    def test_silence_becomes_an_error_after_grace(self):
        v=self.view();self.now[0]+=OPEN_GRACE+1;v.tick();self.assertEqual(v.view.shell.phase,"error")
    def test_planned_restart_keeps_one_window(self):
        v=self.view();self.start();v.tick();self.now[0]+=60
        self.root.desktop_restarting=True;self.root.desktop_exit=1;self.root.processes.clear();v.tick()
        self.assertEqual(self.quits,[]);self.assertTrue(self.visible());self.assertEqual(v.view.shell.phase,"restarting")
        self.root.desktop_restarting=False;self.start();v.tick();self.assertFalse(self.visible())
    def test_exited_but_not_reaped_waits(self):
        v=self.view();self.start();v.tick();self.now[0]+=60;self.root.processes[self.key]=(Proc(exit=1),None);v.tick()
        self.assertEqual(self.quits,[]);self.assertIsNotNone(v.alive_since)
    def test_second_launch_focuses_the_running_desktop(self):
        class Single:
            flag=True
            def consume_show(s):r,s.flag=s.flag,False;return r
        v=self.view();self.start();v.tick();self.root.single=Single();v.tick()
        self.assertIn("window_action",self.calls);self.assertFalse(self.visible(),"không mở thêm cửa sổ thứ hai")
    def test_phone_controls_the_computer(self):
        save_auto_open(True);self.root.phone_prefs={"A":{"open":False,"auto":False}};v=self.view()
        self.assertEqual(self.opened(),0);self.assertEqual(v.view.shell.phase,"ready")   # điện thoại tắt tự mở
        self.root.phone_prefs={"A":{"open":True,"auto":False}};v.tick();v.tick();self.assertEqual(self.opened(),1)
        self.start();v.tick();self.now[0]+=60;self.root.closed_by_phone.add("A");self.root.desktop_exit=1;self.root.processes.clear();v.tick()
        self.assertEqual(self.quits,[]);self.assertEqual(v.view.shell.title,"Đã ngắt từ điện thoại");v.tick();self.assertEqual(self.opened(),1)
    def test_auto_open_off_waits_for_the_button(self):
        save_auto_open(False);v=self.view();self.assertEqual(self.opened(),0);self.assertEqual(v.view.shell.main,("Mở Desktop","open"))
    def test_content_rect_is_the_canvas(self):
        v=self.view();x,y,w,h=v.content_rect();c=v.view.canvas
        self.assertEqual((x,y,w,h),(c.winfo_rootx(),c.winfo_rooty(),c.winfo_width(),c.winfo_height()));self.assertAlmostEqual(w/h,16/9,delta=0.02)
    def test_menus_keyboard_and_settings(self):
        v=self.view();self.assertEqual([m[0] for m in v.view.menus],["DroidDesk","Tệp","Sửa","Xem","Đi","Cửa sổ","Trợ giúp"])
        for _,build in v.view.menus:
            m=build();self.assertTrue(labels(m));m.destroy()
        self.root.states={};m=v.view.menus[6][1]();self.assertEqual(m.entrycget(0,"state"),"disabled");m.destroy()
        v.act("files");self.assertNotIn("open_native_files",self.calls)                  # chưa có điện thoại: nhắc, không mở
        n=len(v.view.targets);[v.view.move_ring(1) for _ in range(n+1)];self.assertEqual(v.view.ring,0)
        v.tick();names=[t[1] for t in v.view.targets];v.view.ring=names.index("Dò lại ngay");v.view.press_ring();self.assertEqual(self.calls[-1],"refresh")
        self.root.states={"A":"device"};v.open_palette();self.root.update();v.palette.query.set("chan doan");self.root.update_idletasks()
        self.assertEqual([c["label"] for c in v.palette.items],["Chẩn đoán USB / ADB"]);v.palette.close()
        v.open_settings();self.root.update();self.assertEqual(sum(isinstance(w,ttk.Combobox) for w in widgets(v.settings_win)),4)
        v.auto_open.set(False);v.set_auto_open();self.assertFalse(load_auto_open());v.reconnect_button.invoke();self.assertEqual(self.calls[-1],"toggle_audio_only")
        v.switch_ui("legacy");self.assertEqual(load_mode(env={}),"legacy");self.assertFalse(load_auto_open())
    def test_every_phase_fits_inside_the_card(self):
        from shell_model import Facts,build
        v=self.view();ready=dict(states={"A":"device"},serial="A",device_name="Redmi Note 10 Pro\nĐã kết nối · USB")
        for f in (Facts(tools=False),Facts(),Facts(lost=True),Facts(states={"A":"unauthorized"}),Facts(states={"A":"device","B":"device"}),Facts(**ready),
                  Facts(opening=True,stage=3,updating=True,**ready),Facts(restarting=True,**ready),Facts(locked=True,**ready),Facts(error="Không mở được cửa sổ (exit 1) · "+"rất dài "*30,**ready)):
            s=build(f);v.view.show(s);self.root.update_idletasks();x0,y0,x1,y1=v.view.canvas.bbox("live")
            self.assertLessEqual(y1,v.view.top+500-8,s.phase);self.assertLessEqual(x1,v.view.left+900-20,s.phase)

if __name__=="__main__":unittest.main()
