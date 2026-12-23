"""Normalize host window options against scrcpy CLI constraints."""
def compatible_window_args(args):
    if any(a.startswith(("--window-width=","--window-height=")) for a in args):
        return [a for a in args if a!="--flex-display"]
    return list(args)
def encoder_failed(lines):
    """Điện thoại không mã hoá nổi độ phân giải này (khác với lỗi tạm thời: thử lại đúng mức cũ là được)."""
    text="\n".join(lines).lower()
    return any(k in text for k in ("encoder","mediacodec","codecexception","could not configure","video capture","capture/encoding"))

def launch_error(lines,code):
    candidates=[l.strip() for l in lines if "ERROR" in l.upper() or "Exception" in l]
    if not candidates:candidates=[l.strip() for l in lines if l.strip()]
    return f"Không mở được cửa sổ (exit {code})"+(" · "+candidates[-1][:500] if candidates else " · Không có log lỗi")
