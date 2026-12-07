"""Read-only admission policy: adjust new streams, never change running codecs."""
import re
from stream_metrics import thermal_status
from process_inspector import mem_available_kib
def battery_temperature(output):
    m=re.search(r"(?m)^\s*temperature:\s*(-?\d+)\s*$",output)
    if not m:return None
    c=int(m[1])/10
    return c if -20<=c<=90 else None
def snapshot(run,adb,serial):
    def shell(*args):
        try:return run([adb,"-s",serial,"shell",*args],timeout=5)
        except Exception:return ""
    return {"thermal":thermal_status(shell("dumpsys","thermalservice")),
        "available_kib":mem_available_kib(shell("cat","/proc/meminfo")),
        "battery_c":battery_temperature(shell("dumpsys","battery"))}
def admission(profile,ultra,active,sample,adaptive=True):
    t=sample.get("thermal");m=sample.get("available_kib");b=sample.get("battery_c")
    if (t is not None and t>=4) or (b is not None and b>=48):
        raise ValueError("Thiết bị quá nóng theo ngưỡng bảo thủ; không mở thêm luồng. Đợi nguội.")
    warm=(t is not None and t>=3) or (b is not None and b>=43)
    low=m is not None and m<512*1024
    if ultra and (warm or low):
        raise ValueError("Tạm chặn Ultra do nhiệt hoặc RAM khả dụng thấp. Chọn cấu hình thường.")
    if adaptive and not ultra and (warm or low or active>=2):
        return "Tiết kiệm","Giảm chất lượng phiên mới: nhiệt/RAM/số luồng."
    if adaptive and not ultra and active>=1 and profile=="Chất lượng cao":
        return "Cân bằng","Ưu tiên ổn định đa nhiệm."
    return profile,""
def describe(sample):
    t=sample.get("thermal");m=sample.get("available_kib");b=sample.get("battery_c")
    return f"Thermal: {t if t is not None else 'không rõ'} · RAM khả dụng: {round(m/1024) if m is not None else 'không rõ'} MiB · Pin: {b if b is not None else 'không rõ'} °C"
