"""On-demand XEmbed tray icon. Own the window on a separate XCB connection.

The tray manager may destroy its children at any time. A private connection
keeps such errors local and leaves Tk's X11 connection and handlers alone.
"""
import ctypes as c
import struct
import time
import tkinter as tk


# The same 16-pixel tabby as the application's window icon.
_CAT = (
    '................', '.###........###.', '.#o##......##o#.', '.#po##....##op#.',
    '.#poo######oop#.', '.#ooododdodooo#.', '.#ooododdodooo#.', '##oooooddooooo##',
    '#ooo##oooo##ooo#', '#ooo##oooo##ooo#', '#opp##wwww##ppo#', '#wwwwww##wwwwww#',
    '###wwwwwwwwww###', '..###wwwwww###..', '....########....', '................',
)
_COLORS = {'#': 0x492f23, 'o': 0xfaa853, 'p': 0xec8f73, 'w': 0xfff1cf, 'd': 0xd97832}


class _Cookie(c.Structure):
    _fields_ = [('sequence', c.c_uint)]


class _Screens(c.Structure):
    _fields_ = [('data', c.POINTER(c.c_uint32)), ('remaining', c.c_int), ('offset', c.c_int)]


def _library():
    x = c.CDLL('libxcb.so.1')
    ptr, u, half, byte = c.c_void_p, c.c_uint32, c.c_uint16, c.c_uint8

    def api(name, result, *args):
        fn = getattr(x, 'xcb_' + name)
        fn.argtypes, fn.restype = args, result

    api('connect', ptr, c.c_char_p, c.POINTER(c.c_int))
    api('disconnect', None, ptr)
    api('connection_has_error', c.c_int, ptr)
    api('get_file_descriptor', c.c_int, ptr)
    api('get_setup', ptr, ptr)
    api('setup_roots_iterator', _Screens, ptr)
    api('screen_next', None, c.POINTER(_Screens))
    api('generate_id', u, ptr)
    api('flush', c.c_int, ptr)
    api('poll_for_event', ptr, ptr)
    for name, args in (('intern_atom', (byte, half, c.c_char_p)), ('get_selection_owner', (u,)),
                       ('query_tree', (u,)), ('get_window_attributes', (u,)),
                       ('translate_coordinates', (u, u, c.c_short, c.c_short))):
        api(name, _Cookie, ptr, *args)
        api(name + '_reply', ptr, ptr, _Cookie, ptr)
    api('create_window', _Cookie, ptr, byte, u, u, c.c_short, c.c_short,
        half, half, half, half, u, u, ptr)
    api('change_property', _Cookie, ptr, byte, u, u, u, byte, u, ptr)
    api('send_event', _Cookie, ptr, byte, u, u, ptr)
    api('create_gc', _Cookie, ptr, u, u, u, ptr)
    api('change_gc', _Cookie, ptr, u, u, ptr)
    api('poly_fill_rectangle', _Cookie, ptr, u, u, u, ptr)
    return x


class _Icon:
    def __init__(self, root, restore):
        self.root, self.restore = root, restore
        self.timer = self.fd = self.conn = None
        self.width = self.height = 24
        self.x = _library()
        self.free = c.CDLL(None).free
        self.free.argtypes, self.free.restype = [c.c_void_p], None

    def _reply(self, name, *args):
        cookie = getattr(self.x, 'xcb_' + name)(self.conn, *args)
        raw = getattr(self.x, 'xcb_' + name + '_reply')(self.conn, cookie, None)
        if not raw:
            raise OSError('X11 tray window unavailable')
        try:
            return c.string_at(raw, 32)
        finally:
            self.free(raw)

    def _atom(self, name):
        data = name.encode('ascii')
        return struct.unpack_from('=I', self._reply('intern_atom', 0, len(data), data), 8)[0]

    def _owner(self):
        return struct.unpack_from('=I', self._reply('get_selection_owner', self.selection), 8)[0]

    def _embedded(self):
        parent = struct.unpack_from('=I', self._reply('query_tree', self.window), 12)[0]
        # A dock request alone does not imply that a clickable icon exists.
        return (parent not in (0, self.screen_root) and
                self._reply('get_window_attributes', self.window)[26] == 2)  # Viewable

    def _on_screen(self):
        # A tray can map an unallocated GtkSocket at (-9999, -9999).
        # Permit a temporarily retracted panel just past the screen edge.
        coords = self._reply('translate_coordinates', self.window, self.screen_root, 0, 0)
        x, y = struct.unpack_from('=hh', coords, 12)
        return (-128 <= x < self.root.winfo_screenwidth()+128 and
                -128 <= y < self.root.winfo_screenheight()+128)

    def dock(self):
        screen = c.c_int()
        x = self.x
        d = self.conn = x.xcb_connect(self.root.winfo_screen().encode(), c.byref(screen))
        if not d or x.xcb_connection_has_error(d):
            return False
        screens = x.xcb_setup_roots_iterator(x.xcb_get_setup(d))
        if not 0 <= screen.value < screens.remaining:
            return False
        for _ in range(screen.value):
            x.xcb_screen_next(c.byref(screens))
        self.screen_root = screens.data[0]
        self.selection = self._atom(f'_NET_SYSTEM_TRAY_S{screen.value}')
        self.owner = self._owner()
        if not self.owner:
            return False
        win = self.window = x.xcb_generate_id(d)
        # Background, ButtonPress/Release, Exposure and StructureNotify.
        attrs = struct.pack('=II', 0xfff9ed, (1 << 2) | (1 << 3) | (1 << 15) | (1 << 17))
        x.xcb_create_window(d, 0, win, self.screen_root, 0, 0, 24, 24, 0, 1, 0,
                            (1 << 1) | (1 << 11), attrs)
        self.gc = x.xcb_generate_id(d)
        x.xcb_create_gc(d, self.gc, win, 0, None)
        for name, value in ((39, b'ResetKitty'), (67, b'resetkitty\0ResetKitty\0')):
            x.xcb_change_property(d, 0, win, name, 31, 8, len(value), value)
        # WM_NORMAL_HINTS. Without a minimum size XFCE may allocate no cell.
        hints = struct.pack('=I16xII32xII4x', (1 << 4) | (1 << 8), 16, 16, 24, 24)
        x.xcb_change_property(d, 0, win, 40, 41, 32, 18, hints)
        info = self._atom('_XEMBED_INFO')
        x.xcb_change_property(d, 0, win, info, info, 32, 2, struct.pack('=II', 0, 1))
        # ClientMessage, CurrentTime, SYSTEM_TRAY_REQUEST_DOCK, window id.
        event = struct.pack('=BBHII5I', 33, 32, 0, self.owner,
                            self._atom('_NET_SYSTEM_TRAY_OPCODE'), 0, 0, win, 0, 0)
        x.xcb_send_event(d, 0, self.owner, 0, event)
        deadline = time.monotonic() + 0.6
        while not (self._embedded() and self._on_screen()):
            if time.monotonic() >= deadline or self._owner() != self.owner:
                return False
            time.sleep(0.015)
        if self._owner() != self.owner:
            return False
        self._paint()
        self.fd = x.xcb_get_file_descriptor(d)
        self.root.tk.createfilehandler(self.fd, tk.READABLE, self._events)
        # Replies during docking can put events in libxcb's queue without
        # leaving any readable bytes on its file descriptor.
        self.timer = self.root.after(0, self._check)
        return True

    def _paint(self):
        w, h = self.width, self.height
        size = min(w, h)
        edge = [round(i * size / 16) for i in range(17)]
        groups = {0xfff9ed: struct.pack('=hhHH', 0, 0, w, h)}
        groups.update({rgb: bytearray() for rgb in _COLORS.values()})
        for y, line in enumerate(_CAT):
            for x, color in enumerate(line):
                if color in _COLORS:
                    groups[_COLORS[color]] += struct.pack(
                        '=hhHH', (w-size)//2+edge[x], (h-size)//2+edge[y],
                        edge[x+1]-edge[x], edge[y+1]-edge[y])
        for color, rects in groups.items():
            self.x.xcb_change_gc(self.conn, self.gc, 4, struct.pack('=I', color))
            self.x.xcb_poly_fill_rectangle(self.conn, self.window, self.gc, len(rects)//8, bytes(rects))
        self.x.xcb_flush(self.conn)

    def _events(self, *_):
        repaint = False
        while self.conn:
            ptr = self.x.xcb_poll_for_event(self.conn)
            if not ptr:
                break
            try:
                event = c.string_at(ptr, 32)
            finally:
                self.free(ptr)
            kind = event[0] & 127
            if kind in (0, 17) or (kind == 5 and event[1] == 1):  # error, destroy, left release
                return self._restore()
            if kind == 22:  # ConfigureNotify
                self.width, self.height = struct.unpack_from('=HH', event, 20)
                repaint = True
            if kind == 12:  # Expose
                repaint = True
        if self.conn and self.x.xcb_connection_has_error(self.conn):
            return self._restore()
        if self.conn and repaint:
            self._paint()

    def _check(self):
        self.timer = None
        try:
            live = self._owner() == self.owner and self._embedded()
        except OSError:
            live = False
        if not live:
            return self._restore()
        self._events()
        if self.conn:
            self.timer = self.root.after(1000, self._check)

    def _restore(self):
        if self.conn:
            self.close()
            self.restore()

    def close(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None
        if self.fd is not None:
            self.root.tk.deletefilehandler(self.fd)
            self.fd = None
        if self.conn:
            self.x.xcb_disconnect(self.conn)
            self.conn = None


def create(root, restore):
    """Return a docked icon or None. Call on Tk's thread before hiding the pet."""
    if root.tk.call('tk', 'windowingsystem') != 'x11':
        return None
    icon = None
    docked = False
    try:
        icon = _Icon(root, restore)
        docked = icon.dock()
        return icon if docked else None
    except (OSError, tk.TclError):
        return None
    finally:
        if icon is not None and not docked:
            icon.close()
