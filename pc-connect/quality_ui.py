"""Advanced single-stream controls; capability claims are explicitly unverified."""
import tkinter as tk
from tkinter import ttk
from stream_quality import MODES,plan
class QualityWindow:
    def __init__(self,host):
        self.host=host
        self.win=tk.Toplevel(host);self.win.title("DroidDesk · Performance Lab");self.win.geometry("790x790")
        ttk.Label(self.win,text="Performance Lab · 60 FPS / 4K",font=("Arial",18,"bold")).pack(anchor="w",padx=15,pady=12)
        ttk.Label(self.win,text="Android Desktop dùng cấu hình Cân bằng / Tiết kiệm / Chất lượng cao. Ultra và Lab chỉ thử nghiệm riêng; không bảo đảm FPS thực tế.",wraplength=680).pack(anchor="w",padx=15)
        form=ttk.Frame(self.win);form.pack(fill="x",padx=15,pady=10)
        for label,var,values in (("Chất lượng",host.ultra_mode,("Tắt",*MODES)),("Codec",host.video_codec,("h264","h265")),("Hướng",host.ultra_orientation,("Ngang","Dọc")),("Video buffer (ms)",host.video_buffer,("0","50","100")),("GPU decode",host.decoder,("auto","native","disabled")),("Audio buffer (ms)",host.audio_buffer,("50","100","200"))):
            row=ttk.Frame(form);row.pack(fill="x",pady=3)
            ttk.Label(row,text=label,width=20).pack(side="left")
            ttk.Combobox(row,textvariable=var,values=values,state="readonly",width=22).pack(side="left")
        ttk.Checkbutton(form,text="Ghi FPS thực tế từ scrcpy",variable=host.measure_fps).pack(anchor="w",pady=4)
        ttk.Checkbutton(form,text="Thích ứng nhiệt/RAM cho phiên mới",variable=host.adaptive).pack(anchor="w",pady=4)
        ttk.Label(self.win,textvariable=host.sensor_label,wraplength=740).pack(anchor="w",padx=15)
        extra=ttk.Frame(self.win);extra.pack(fill="x",padx=15,pady=6)
        ttk.Button(extra,text="Đọc nhiệt / RAM khả dụng",command=host.sample_resources).pack(side="left")
        ttk.Button(extra,text="Kết nối lại âm thanh",command=host.toggle_audio_only).pack(side="left",padx=6)
        row=ttk.Frame(self.win);row.pack(fill="x",padx=15)
        ttk.Button(row,text="Đọc năng lực encoder",command=host.probe_caps).pack(side="left")
        ttk.Button(row,text="Đọc FPS phiên đang chạy",command=host.show_fps).pack(side="left",padx=6)
        ttk.Button(row,text="Đo nhiệt / RAM",command=host.measure_resources).pack(side="left",padx=6)
        lab=ttk.LabelFrame(self.win,text="Experimental Engine · bộ Lab riêng (mặc định tắt)");lab.pack(fill="x",padx=15,pady=5)
        ttk.Checkbutton(lab,text="Smart Suspend thử nghiệm",variable=host.lab_suspend).pack(anchor="w")
        ttk.Checkbutton(lab,text="Adaptive FPS thử nghiệm",variable=host.lab_adaptive).pack(anchor="w")
        actions=ttk.Frame(lab);actions.pack(fill="x")
        ttk.Button(actions,text="Chọn thư mục Lab",command=host.choose_lab).pack(side="left",padx=3)
        ttk.Button(actions,text="Chạy một app Lab",command=host.launch_lab).pack(side="left",padx=3)
        ttk.Button(actions,text="Xuất báo cáo Ultra",command=host.export_ultra_report).pack(side="left",padx=3)
        self.report=tk.Text(self.win,wrap="word",height=12);self.report.pack(fill="both",expand=True,padx=15,pady=10)
        self.refresh()
    def refresh(self):
        if not self.win.winfo_exists():return
        rows=self.host.encoder_caps.get(self.host.serial.get(),[])
        lines=["Chỉ báo cáo năng lực do Android khai báo; chưa phải benchmark.",""]
        if not rows:lines.append("Chưa có dữ liệu. Đóng các luồng và chọn Đọc năng lực encoder.")
        for codec in ("h264","h265"):
            lines.append(codec.upper())
            for mode in MODES:
                for portrait in (False,True):
                    try:
                        size,fps,bitrate,encoder=plan(rows,mode,codec,portrait)
                        lines.append(f"  {mode} {'dọc' if portrait else 'ngang'}: khai báo hỗ trợ · {encoder}")
                    except ValueError:pass
        lines.append("\nGPU auto: thử phần cứng, có fallback phần mềm; native: bắt buộc VideoToolbox/D3D11VA. Chỉ áp dụng phiên mới. Thu nhỏ chưa dừng encoder.")
        self.report.configure(state="normal");self.report.delete("1.0","end");self.report.insert("1.0","\n".join(lines));self.report.configure(state="disabled")
