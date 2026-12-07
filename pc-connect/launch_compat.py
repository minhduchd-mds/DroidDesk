"""Normalize host window options against scrcpy CLI constraints."""
def compatible_window_args(args):
    if any(a.startswith(("--window-width=","--window-height=")) for a in args):
        return [a for a in args if a!="--flex-display"]
    return list(args)
def launch_error(lines,code):
    candidates=[l.strip() for l in lines if "ERROR" in l.upper() or "Exception" in l]
    if not candidates:candidates=[l.strip() for l in lines if l.strip()]
    return f"Không mở được cửa sổ (exit {code})"+(" · "+candidates[-1][:500] if candidates else " · Không có log lỗi")
