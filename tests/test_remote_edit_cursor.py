"""Remote cursor routing must never hide the independent remote flashlight."""
from pathlib import Path
src=(Path(__file__).resolve().parents[1]/'pimapper-modular.cpp').read_text()
assert 'set_remote_edit_mode(mode=="edit")' in src
assert 'if(key=="e"){set_remote_edit_mode(!g_editMode);return;}' in src
start=src.index('static void set_remote_edit_mode(bool enabled){')
body=src[start:src.index('// Floating O',start)]
assert 'g_remoteEditCursorSuppressed=enabled' in body
assert 'SDL_ShowCursor(SDL_DISABLE)' in body
for name in ('draw_crosshair','draw_crosshair_small','draw_timeline_cursor'):
    start=src.index('static void '+name+'(const Window& w) {')
    assert 'if(g_remoteEditCursorSuppressed)return;' in src[start:start+200]
assert 'if(ev.motion.xrel || ev.motion.yrel)g_remoteEditCursorSuppressed=false;' in src
assert 'case SDL_MOUSEBUTTONDOWN: {\n                g_remoteEditCursorSuppressed=false;' in src
assert 'const int wanted=g_remoteEditCursorSuppressed?SDL_DISABLE:' in src
start=src.index('static void draw_run_flashlight(')
end=src.index('static void draw_timeline_cursor(',start)
assert 'g_remoteEditCursorSuppressed' not in src[start:end]
assert 'if(g_remote.enabled)draw_run_flashlight(w,true);' in src
assert src.index('if(g_remote.enabled)draw_run_flashlight(w,true);') < src.index('if (!g_editMode && !g_secretMode)',src.index('if(g_remote.enabled)draw_run_flashlight(w,true);'))
print('Remote EDIT cursor hidden; independent remote lamp drawn before EDIT/RUN split.')
