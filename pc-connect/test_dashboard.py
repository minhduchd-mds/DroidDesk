import unittest
import tkinter as tk
from dashboard_model import connection_counts, session_rows, catalog_summary
from dashboard import Dashboard
from connect_theme import ACCENT, BG, FG, ICON_PNG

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

class DashboardWidgetTests(unittest.TestCase):
    def test_real_widgets_and_actions_without_adb(self):
        try:root=tk.Tk()
        except tk.TclError as e:self.skipTest("No graphical Tk display: "+str(e))
        try:
            root.geometry("1024x768")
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
                         "window_action","request_close_stream"):
                setattr(root,name,lambda *a,n=name,**k:calls.append((n,a)))
            view=Dashboard(root,{"Tablet":"1280x800"},("Máy tính","Điện thoại"),{"Cân bằng":{}})
            root.update_idletasks()
            self.assertEqual((BG,FG,ACCENT),("#f5faff","#14243c","#155bd7"))
            self.assertEqual(len(ICON_PNG),8)
            self.assertTrue(view.primary.winfo_ismapped())
            self.assertTrue(view.audio_retry.winfo_ismapped())
            self.assertFalse(view.advanced_body.winfo_ismapped())
            view.advanced.invoke();root.update_idletasks()
            self.assertTrue(view.advanced_open)
            self.assertTrue(view.advanced_body.winfo_ismapped())
            view.advanced.invoke();root.update_idletasks()
            self.assertFalse(view.advanced_body.winfo_ismapped())
            self.assertFalse(view.primary.instate(["disabled"]))
            view.audio_retry.invoke()
            self.assertEqual(calls[-1][0],"toggle_audio_only")
            view.primary.invoke()
            self.assertEqual(calls[-1][0],"recover_desktop")
            key=("A",root.desktop_package);root.processes[key]=(Proc(),None)
            root.session_configs[key]=("Cân bằng","1280x720/120",15)
            view.tick()
            self.assertIn("Về Desktop",view.primary.cget("text"))
            item=view.tree.get_children()[0];view.tree.selection_set(item);view.update_selection()
            view.focus.invoke();self.assertEqual(calls[-1],("window_action",(key,"focus")))
            view.minimize.invoke();self.assertEqual(calls[-1],("window_action",(key,"minimize")))
            view.end.invoke();self.assertEqual(calls[-1],("request_close_stream",(key,)))
            audio=("A","audio-only");root.processes[audio]=(Proc(),None);view.tick()
            audio_item=next(i for i,k in view.row_keys.items() if k==audio)
            view.tree.selection_set(audio_item);view.update_selection()
            self.assertTrue(view.focus.instate(["disabled"]))
            self.assertTrue(view.minimize.instate(["disabled"]))
            self.assertFalse(view.end.instate(["disabled"]))
            root.states={};root.processes={};view.tick()
            self.assertTrue(view.primary.instate(["disabled"]))
            self.assertFalse(view.tree.get_children())
        finally:
            root.exiting=True;root.destroy()
