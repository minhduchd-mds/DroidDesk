import unittest
import tkinter as tk
from dashboard_model import connection_counts, session_rows, catalog_summary
from dashboard import Dashboard
from catalog_table import visible_apps,can_open
from glass_art import png
from control_policy import action_state,selected_state,status_text,stacked_layout,compact_controls

class Proc:
    def __init__(self,exit=None):self.exit=exit
    def poll(self):return self.exit

class DashboardModelTests(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(connection_counts({"a":"device","b":"unauthorized","c":"offline","d":"recovery"}),(1,1,1))
    def test_sessions_are_owned_live_and_selected(self):
        a=("a","com.droiddesk.workspace");b=("a","audio-only")
        p={a:(Proc(),None),b:(Proc(),None),("b","phone"):(Proc(),None),("a","dead"):(Proc(1),None)}
        rows=session_rows(p,{a:("Cân bằng","1280x720/120",15)},{},"a","com.droiddesk.workspace",{b:10})
        self.assertEqual([k for k,v in rows],[a,b])
        self.assertEqual(rows[0][1],("Desktop Android","Cân bằng","1280x720/120","15","Có tiến trình"))
        self.assertEqual(rows[1][1][-1],"Đang đóng")
        self.assertEqual(session_rows(p,{},{},"","com.droiddesk.workspace",{}),[])
    def test_catalog_counts(self):
        self.assertEqual(catalog_summary(["a","b"],{"a":{"icon":"x"},"b":{"icon":None}}),"2 ứng dụng  ·  1 icon thật")

class ControlPolicyTests(unittest.TestCase):
    def test_open_and_busy(self):
        self.assertFalse(action_state(False,False,False,False)["open"])
        self.assertTrue(action_state(True,True,False,False)["open"])
        self.assertFalse(action_state(True,True,True,False)["open"])
        self.assertFalse(action_state(True,False,False,True)["open"])
        self.assertFalse(action_state(True,True,False,False)["device"])
    def test_selected_session(self):
        key=("A","com.demo.app");p={key:(Proc(),None)}
        self.assertEqual(selected_state(key,"A",p,{},False),{"focus":True,"close":True})
        self.assertEqual(selected_state(key,"B",p,{},False),{"focus":False,"close":False})
        self.assertEqual(selected_state(key,"A",p,{key:1},False),{"focus":False,"close":False})
        self.assertEqual(selected_state(key,"A",p,{},True),{"focus":False,"close":True})
        self.assertEqual(selected_state(None,"A",p,{},False),{"focus":False,"close":False})
    def test_layout_breakpoint(self):
        self.assertTrue(stacked_layout(900))
        self.assertFalse(stacked_layout(1000))
    def test_height_budget(self):
        self.assertTrue(compact_controls(650,58,40,75,260))
        self.assertFalse(compact_controls(800,58,40,75,260))
        self.assertTrue(compact_controls(800,80,60,110,400))
    def test_status_preview(self):
        self.assertEqual(status_text("a\n b"),"a b")
        self.assertEqual(status_text("abcdefgh",5),"abcd…")

class GlassCatalogTests(unittest.TestCase):
    def test_catalog_scope(self):
        c={"com.example.one":{"label":"Một","icon":""},"com.example.two":{"label":"Hai","icon":""}}
        self.assertEqual(visible_apps(list(c),c,"hai","desktop"),["com.example.two"])
        self.assertTrue(can_open("com.example.one","A","A",{"A":"device"},c,list(c),False,"desktop"))
        self.assertFalse(can_open("com.example.one","B","A",{"B":"device"},c,list(c),False,"desktop"))
        self.assertFalse(can_open("com.example.one","A","A",{"A":"device"},{},list(c),False,"desktop"))
        self.assertFalse(can_open("com.example.one","A","A",{"A":"device"},c,list(c),True,"desktop"))
    def test_png_signature(self):
        b=png(2,2,lambda x,y:(0,0,0,255))
        self.assertEqual(b[:8],b"\x89PNG\r\n\x1a\n")
        self.assertTrue(b.endswith(b"IEND\xaeB\x60\x82"))

class DashboardWidgetTests(unittest.TestCase):
    def test_real_widgets_and_actions_without_adb(self):
        try:root=tk.Tk()
        except tk.TclError as e:self.skipTest("No graphical Tk display: "+str(e))
        try:
            root.withdraw();root.geometry("1120x800")
            for name,value in {"serial":"A","profile":"Tablet","audio_mode":"Máy tính","codec":"aac","performance":"Cân bằng",
                               "window_stats":"0/3 video","sensor_label":"Chưa đo","audio_status":"Chưa kết nối","status":"Sẵn sàng","error_text":""}.items():
                setattr(root,name,tk.StringVar(root,value=value))
            for name in ("screen_off","keep_awake"):setattr(root,name,tk.BooleanVar(root,value=False))
            root.exiting=False;root.busy=False;root.adb="test";root.scrcpy="test"
            root.states={"A":"device"};root.packages=[];root.catalog={};root.loaded_serial="A"
            root.desktop_package="com.droiddesk.workspace";root.processes={};root.session_configs={};root.terminate_deadlines={}
            calls=[]
            for name in ("device_changed","refresh","refresh_apps","pair_wifi","connect_wifi","test_connection","test_window",
                         "diagnose_usb","restart_adb","encoder_report","show_quality","recover_desktop","open_native_files",
                         "show_sessions","show_lifecycle","mirror","measure_resources","sample_resources","export_ultra_report","toggle_audio_only",
                         "window_action","request_close_stream","open_catalog_package"):
                setattr(root,name,lambda *a,n=name,**k:calls.append((n,a)))
            view=Dashboard(root,{"Tablet":"1280x800"},("Máy tính","Điện thoại"),{"Cân bằng":{}})
            root.update_idletasks()
            self.assertFalse(view.primary.instate(["disabled"]))
            pkg="com.example.app";root.packages=[pkg];root.catalog={pkg:{"label":"Test app","icon":""}}
            view.tick();view.catalog_view.tree.selection_set(pkg);view.update_selection()
            self.assertFalse(view.open_app_button.instate(["disabled"]))
            # Measure a mapped window, not merely hidden widget construction.
            root.deiconify()
            for w,h in ((1120,800),(1000,650),(1120,800)):
                if root.winfo_screenwidth()<w or root.winfo_screenheight()<h+35:continue
                root.geometry(f"{w}x{h}")
                root.update_idletasks();root.update();root.update_idletasks()
                print(f"layout {w}x{h}: actual={root.winfo_width()}x{root.winfo_height()}, compact={view.compact}, controls={view.top.winfo_height()}, table={view.catalog_view.tree.winfo_height()}")
                if h==650:self.assertTrue(view.compact)
                self.assertTrue(view.primary.winfo_ismapped())
                self.assertLessEqual(view.primary.winfo_reqheight(),54)
                self.assertGreaterEqual(view.catalog_view.tree.winfo_height(),65)
                self.assertLessEqual(view.catalog_view.tree.winfo_rooty()+view.catalog_view.tree.winfo_height(),root.winfo_rooty()+root.winfo_height())
                self.assertTrue(view.catalog_view.tree.bbox(pkg),"First app row must be visible without scrolling page")
            menu=view.build_tools_menu()
            try:
                self.assertEqual(menu.entrycget(0,"label"),"Ghép cặp Wi-Fi")
                menu.invoke(0);self.assertEqual(calls[-1][0],"pair_wifi")
                root.states={};menu.destroy();menu=view.build_tools_menu()
                self.assertEqual(menu.entrycget(2,"state"),"disabled")
            finally:menu.destroy()
            root.states={"A":"device"};view.tick()
            view.open_app_button.invoke();self.assertEqual(calls[-1],("open_catalog_package",(pkg,)))
            view.tabs.select(1);root.update_idletasks();view.update_selection()
            self.assertTrue(view.open_app_button.instate(["disabled"]))
            view.primary.invoke()
            self.assertEqual(calls[-1][0],"recover_desktop")
            key=("A",root.desktop_package);root.processes[key]=(Proc(),None)
            root.session_configs[key]=("Cân bằng","1280x720/120",15)
            view.tick()
            self.assertIn("Về Desktop",view.primary.cget("text"))
            item=view.tree.get_children()[0];view.tree.selection_set(item);view.update_selection()
            view.focus.invoke();self.assertEqual(calls[-1],("window_action",(key,"focus")))
            root.busy=True;view.tick()
            self.assertTrue(view.primary.instate(["disabled"]))
            self.assertTrue(view.focus.instate(["disabled"]))
            self.assertFalse(view.end.instate(["disabled"]))
            root.busy=False;root.terminate_deadlines[key]=100;view.tick()
            self.assertTrue(view.end.instate(["disabled"]))
            self.assertIn("Đang đóng",view.primary.cget("text"))
            root.terminate_deadlines.clear();root.states={};root.processes={};view.tick()
            self.assertFalse(view.catalog_view.tree.get_children())
            self.assertTrue(view.primary.instate(["disabled"]))
            self.assertFalse(view.tree.get_children())
        finally:
            root.exiting=True;root.destroy()
