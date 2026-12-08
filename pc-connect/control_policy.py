"""Pure UX action policy for owned sessions. No device commands."""
def session_alive(processes,key,closing):
    return key in processes and key not in closing and processes[key][0].poll() is None

def action_state(ready,busy,desktop_alive,desktop_closing):
    return {"open":bool(ready and not desktop_closing and (not busy or not desktop_alive)),
            "device":bool(ready and not busy),
            "tools":not busy}

def selected_state(key,serial,processes,closing,busy):
    live=bool(key and key[0]==serial and session_alive(processes,key,closing))
    return {"focus":bool(live and not busy and key[1]!="audio-only"),"close":live}

def status_text(text,limit=160):
    value=" ".join(str(text).split())
    return value if len(value)<=limit else value[:limit-1]+"…"

def stacked_layout(width):
    return width < 960

# Budget in Tk logical pixels. Retain full controls only when the table can fit.
CATALOG_MIN=190
FULL_MIN_HEIGHT=760
def compact_controls(height,header,device,footer,full_controls):
    return height < max(FULL_MIN_HEIGHT,header+device+footer+full_controls+CATALOG_MIN+36)
