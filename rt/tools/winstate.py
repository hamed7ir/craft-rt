# Craft RT test helper: the top-level windows of a process with their state (shown/minimized/maximized), rect
# and title, read-only.   python -I winstate.py <pid>
import ctypes, ctypes.wintypes as wt, sys

pid = int(sys.argv[1])
u = ctypes.windll.user32
SW = {1: 'normal', 2: 'minimized', 3: 'maximized'}


class WINDOWPLACEMENT(ctypes.Structure):
    _fields_ = [('length', wt.UINT), ('flags', wt.UINT), ('showCmd', wt.UINT), ('ptMinPosition', wt.POINT),
                ('ptMaxPosition', wt.POINT), ('rcNormalPosition', wt.RECT)]


def each(hwnd, _):
    p = wt.DWORD()
    u.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
    if p.value == pid:
        r = wt.RECT()
        u.GetWindowRect(hwnd, ctypes.byref(r))
        wp = WINDOWPLACEMENT()
        wp.length = ctypes.sizeof(wp)
        u.GetWindowPlacement(hwnd, ctypes.byref(wp))
        n = u.GetWindowTextLengthW(hwnd)
        b = ctypes.create_unicode_buffer(n + 1)
        u.GetWindowTextW(hwnd, b, n + 1)
        c = ctypes.create_unicode_buffer(256)
        u.GetClassNameW(hwnd, c, 256)
        print('hwnd %#x visible=%d iconic=%d show=%s rect=(%d,%d)-(%d,%d) normal=(%d,%d)-(%d,%d) class=%r title=%r' % (
            hwnd, u.IsWindowVisible(hwnd), u.IsIconic(hwnd), SW.get(wp.showCmd, wp.showCmd), r.left, r.top, r.right,
            r.bottom, wp.rcNormalPosition.left, wp.rcNormalPosition.top, wp.rcNormalPosition.right,
            wp.rcNormalPosition.bottom, c.value, b.value))
    return True


u.EnumWindows(ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)(each), 0)
