"""One explicitly checked whole-device output stream per device, separate from video."""
def audio_requested(mode):
    return mode in ("Máy tính","Cả hai (Android 13+)")
def audio_state(owners,serial):
    return any(k[0]==serial and k[1]=="audio-only" for k in owners)
def audio_api_ok(api,duplicate):
    if api<30:raise ValueError("Âm thanh PC cần Android 11+. Mở khóa điện thoại trước.")
    if duplicate and api<33:raise ValueError("Phát cả hai cần Android 13+. Chọn Máy tính.")
