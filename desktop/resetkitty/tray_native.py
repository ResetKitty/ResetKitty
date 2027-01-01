"""A temporary restore icon for the Windows tray or macOS status bar.

Call create on Tk's main thread and hide the app only if it returns a handle.
Restoring closes the icon. Call close explicitly on other exits as well.
"""
import ctypes as c
from pathlib import Path
import time
import tkinter as tk


def _photo(root, pixels):
    image = tk.PhotoImage(master=root, file=str(Path(__file__).with_name("icon.png")))
    return image.subsample(max(1, image.width() // pixels))


class _Tray:
    def __init__(self, root, restore):
        self.root = root
        self.restore = restore
        self.timer = self.binding = None
        self.closed = self.requested = False
        self.next_check = 0

    def _activate(self):
        # Native callbacks must return before destroying the icon or invoking Tk.
        self.requested = True

    def _destroyed(self, event):
        if event.widget is self.root:
            self.close()

    def _watch(self):
        self.timer = None
        if self.closed:
            return
        if not self.requested and time.monotonic() >= self.next_check:
            try:
                self.requested = not self._present()
            except (OSError, tk.TclError, RuntimeError):
                self.requested = True
            self.next_check = time.monotonic() + 5
        if not self.requested:
            self.timer = self.root.after(120, self._watch)
            return
        self.close()
        try:
            self.restore()
        except Exception:
            self.root.deiconify()
            self.root.lift()
            raise

    def close(self):
        if self.closed:
            return
        self.closed = True
        try:
            if self.timer:
                self.root.after_cancel(self.timer)
            if self.binding:
                self.root.unbind("<Destroy>", self.binding)
        except (tk.TclError, RuntimeError):
            pass
        self._remove()


class _Aqua(_Tray):
    # Bundled Tk 9 delegates this to its native NSStatusItem implementation.
    command = image = None
    installed = False

    def _call(self, *args):
        return self.root.tk.call("tk", "systray", *args)

    def _install(self):
        if self.root.tk.getboolean(self._call("exists")):
            return False
        self.image = _photo(self.root, 16)
        self.command = self.root.register(self._activate)
        self._call("create", "-image", self.image, "-text", "ResetKitty",
                   "-button1", self.command)
        self.installed = True
        return self._present()

    def _present(self):
        return (self.root.tk.getboolean(self._call("exists"))
                and str(self._call("configure", "-button1")) == self.command)

    def _remove(self):
        try:
            if self.installed and self._present():
                self._call("destroy")
        except (tk.TclError, RuntimeError):
            pass
        if self.command:
            try:
                self.root.deletecommand(self.command)
            except (tk.TclError, RuntimeError):
                pass
        self.image = None


def _bind(fn, result, *args):
    fn.restype, fn.argtypes = result, args
    return fn


class _Windows(_Tray):
    # Tk 8.6 on Windows predates "tk systray". Own a separate hidden window
    # instead of replacing Tk's WNDPROC. Tk dispatches its messages on this thread.
    _message = 0x8000 + 77  # WM_APP + 77
    _live = {}  # Pin the ctypes callback for as long as its class is registered.
    window = atom = icon = None
    installed = own_icon = False

    def _load_icon(self):
        try:
            photo = _photo(self.root, 32)
            png = self.root.tk.call(str(photo), "data", "-format", "png")
            if isinstance(png, bytes) and png.startswith(b"\x89PNG\r\n\x1a\n"):
                create_icon = _bind(self.user.CreateIconFromResourceEx, c.c_void_p,
                                    c.c_void_p, c.c_uint, c.c_int, c.c_uint,
                                    c.c_int, c.c_int, c.c_uint)
                icon = create_icon(c.create_string_buffer(png), len(png), 1, 0x30000, 32, 32, 0)
                if icon:
                    self.own_icon = True
                    return icon
        except (OSError, tk.TclError):
            pass
        # Shared IDI_APPLICATION. Do not call DestroyIcon on this handle.
        return _bind(self.user.LoadIconW, c.c_void_p, c.c_void_p, c.c_void_p)(None, 32512)

    def _install(self):
        ptr, uint, text = c.c_void_p, c.c_uint, c.c_wchar_p
        sig = (ptr, uint, c.c_size_t, c.c_ssize_t)
        proc_type = c.WINFUNCTYPE(c.c_ssize_t, *sig)

        class WindowClass(c.Structure):
            _fields_ = [("style", uint), ("wndProc", proc_type), ("clsExtra", c.c_int),
                        ("wndExtra", c.c_int), ("instance", ptr), ("icon", ptr),
                        ("cursor", ptr), ("background", ptr), ("menu", text), ("name", text)]

        class NotifyIconData(c.Structure):
            _fields_ = [("size", uint), ("window", ptr), ("id", uint), ("flags", uint),
                        ("message", uint), ("icon", ptr), ("tip", c.c_wchar * 128),
                        ("state", uint), ("stateMask", uint), ("info", c.c_wchar * 256),
                        ("version", uint), ("title", c.c_wchar * 64), ("infoFlags", uint),
                        ("guid", c.c_ubyte * 16), ("balloon", ptr)]

        user = self.user = c.WinDLL("user32")
        kernel, shell = c.WinDLL("kernel32"), c.WinDLL("shell32")
        self._notify = _bind(shell.Shell_NotifyIconW, c.c_int, uint, c.POINTER(NotifyIconData))
        self._default = _bind(user.DefWindowProcW, c.c_ssize_t, *sig)
        self._restarted = _bind(user.RegisterWindowMessageW, uint, text)("TaskbarCreated")
        self.icon = self._load_icon()
        if not self.icon:
            return False
        self.instance = _bind(kernel.GetModuleHandleW, ptr, text)(None)
        self.name = f"ResetKittyTray{id(self):x}"
        self._proc = proc_type(self._dispatch)
        cls = WindowClass(wndProc=self._proc, instance=self.instance, name=self.name)
        self.atom = _bind(user.RegisterClassW, c.c_ushort, c.POINTER(WindowClass))(c.byref(cls))
        if not self.atom:
            return False
        self._live[self.atom] = self
        make_window = _bind(user.CreateWindowExW, ptr, uint, text, text, uint,
                            c.c_int, c.c_int, c.c_int, c.c_int, ptr, ptr, ptr, ptr)
        self.window = make_window(0x80, self.name, "", 0x80000000, 0, 0, 0, 0,
                                  None, None, self.instance, None)
        if not self.window:
            return False
        # NIF_MESSAGE | NIF_ICON | NIF_TIP. Keep the standard mouse message protocol.
        self.data = NotifyIconData(size=c.sizeof(NotifyIconData), window=self.window, id=1,
                                   flags=7, message=self._message, icon=self.icon, tip="ResetKitty")
        self.installed = bool(self._notify(0, c.byref(self.data)))  # NIM_ADD
        return self.installed

    def _dispatch(self, hwnd, message, wp, lp):
        if message == self._message:
            if wp == 1 and lp in (0x0202, 0x0400, 0x0401):  # left up, keyboard select
                self._activate()
            return 0
        if message == 0x0082:  # WM_NCDESTROY
            self.window = None
            self._activate()
        elif message and message == self._restarted:
            self._activate()
        return self._default(hwnd, message, wp, lp)

    def _present(self):
        # Explorer can drop an icon even without sending TaskbarCreated.
        return self.window and self._notify(1, c.byref(self.data))  # NIM_MODIFY

    def _remove(self):
        if self.installed:
            self._notify(2, c.byref(self.data))  # NIM_DELETE
        if self.window:
            _bind(self.user.DestroyWindow, c.c_int, c.c_void_p)(self.window)
        if self.atom:
            unregister = _bind(self.user.UnregisterClassW, c.c_int, c.c_wchar_p, c.c_void_p)
            if unregister(self.name, self.instance):
                self._live.pop(self.atom, None)
        if self.own_icon:
            _bind(self.user.DestroyIcon, c.c_int, c.c_void_p)(self.icon)


def create(root, restore):
    """Return an installed icon, or None so the caller keeps the UI accessible."""
    kind = {"aqua": _Aqua, "win32": _Windows}.get(root.tk.call("tk", "windowingsystem"))
    if kind is None or not callable(restore) or _Windows._live:
        return None
    tray = kind(root, restore)
    try:
        if tray._install():
            tray.binding = root.bind("<Destroy>", tray._destroyed, add="+")
            tray.timer = root.after(120, tray._watch)
            return tray
    except (OSError, AttributeError, tk.TclError, RuntimeError, c.ArgumentError):
        pass
    tray.close()
    return None
