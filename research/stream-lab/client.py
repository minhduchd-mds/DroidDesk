"""Opt-in SDL event integration. Never enabled in stock Connect."""
from common import replace
def apply(root):
    p="app/src/screen.c"
    replace(root,p,"#include <string.h>","#include <string.h>\n#include <stdlib.h>")
    replace(root,p,"void\nsc_screen_handle_event(struct sc_screen *screen, const SDL_Event *event) {","""static void
ddlab_send(struct sc_screen *screen, enum sc_control_msg_type type,
           const char *variable) {
    const char *enabled = getenv(variable);
    if (!enabled || strcmp(enabled, "1") || !screen->video
            || !screen->controller || screen->disconnected) {
        return;
    }
    struct sc_control_msg msg = {.type = type};
    if (sc_controller_push_msg(screen->controller, &msg)) {
        LOGI("DDLAB REQUEST %u", (unsigned) type);
    } else {
        LOGW("DDLAB control queue unavailable");
    }
}

void
sc_screen_handle_event(struct sc_screen *screen, const SDL_Event *event) {""")
    replace(root,p,"        case SDL_EVENT_WINDOW_RESTORED:\n            if (screen->video","""        case SDL_EVENT_WINDOW_MINIMIZED:
            ddlab_send(screen, SC_CONTROL_MSG_TYPE_DDLAB_SUSPEND, "DROIDDESK_LAB_SUSPEND");
            return;
        case SDL_EVENT_WINDOW_FOCUS_LOST:
            ddlab_send(screen, SC_CONTROL_MSG_TYPE_DDLAB_BACKGROUND, "DROIDDESK_LAB_ADAPTIVE");
            break;
        case SDL_EVENT_WINDOW_FOCUS_GAINED:
            ddlab_send(screen, SC_CONTROL_MSG_TYPE_DDLAB_FOREGROUND, "DROIDDESK_LAB_ADAPTIVE");
            break;
        case SDL_EVENT_WINDOW_RESTORED:
            ddlab_send(screen, SC_CONTROL_MSG_TYPE_DDLAB_RESUME, "DROIDDESK_LAB_SUSPEND");
            if (screen->video""")
