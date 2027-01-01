"""Recoverable removal of a verified portable copy, on explicit UI confirmation only."""
import ctypes as c
import os
from pathlib import Path
import subprocess
import sys

if __package__:
    from . import inventory
else:
    import inventory

HERE=Path(__file__).resolve().parent
# Bind confirmation to the executable that started this session, even after a rename.
_SINGLE = inventory.single_file()

def _linux(folder):
    # Use the desktop's own trash service. Unsupported volumes must fail closed.
    subprocess.run(['/usr/bin/gio','trash','--',str(folder)],cwd=folder.parent,check=True,timeout=30,
                   stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

def _mac(folder):
    # Foundation handles volume-specific trash directories and duplicate names.
    c.CDLL('/System/Library/Frameworks/Foundation.framework/Foundation')
    objc=c.CDLL('/usr/lib/libobjc.A.dylib')
    ptr=c.c_void_p
    for func in (objc.objc_getClass,objc.sel_registerName):
        func.argtypes=[c.c_char_p]
        func.restype=ptr
    def send(target,selector,signature=(),args=(),result=ptr):
        if not target:raise OSError('Missing Objective-C object')
        call=c.CFUNCTYPE(result,ptr,ptr,*signature)(('objc_msgSend',objc))
        return call(target,objc.sel_registerName(selector),*args)
    string=send(objc.objc_getClass(b'NSString'),b'stringWithUTF8String:',(c.c_char_p,),(os.fsencode(folder),))
    url=send(objc.objc_getClass(b'NSURL'),b'fileURLWithPath:',(ptr,),(string,))
    manager=send(objc.objc_getClass(b'NSFileManager'),b'defaultManager')
    if not url or not send(manager,b'trashItemAtURL:resultingItemURL:error:',(ptr,ptr,ptr),(url,None,None),c.c_bool):
        raise OSError('Trash unavailable')

def _windows(folder):
    # Ask Explorer to recycle the verified application. Allow cancellation and OS prompts.
    # Never fall back to a direct file deletion or a delayed cleanup task.
    from uuid import UUID
    if sys.getwindowsversion()[:2] < (6,2):raise OSError('Windows 8 or later required')
    # Explorer may offer permanent removal for a network or removable drive.
    if c.WinDLL('kernel32').GetDriveTypeW(c.c_wchar_p(folder.anchor)) != 3:
        raise OSError('Not a fixed drive')
    ptr,hr=c.c_void_p,c.c_long
    ole=c.WinDLL('ole32')
    shell=c.WinDLL('shell32')
    def guid(value):
        return (c.c_ubyte*16).from_buffer_copy(UUID(value).bytes_le)
    def check(result):
        if result<0:raise OSError('Explorer could not recycle this application')
    def method(obj,index,*types):
        address=c.cast(obj,c.POINTER(c.POINTER(ptr))).contents[index]
        return c.WINFUNCTYPE(hr,ptr,*types)(address)
    create=ole.CoCreateInstance
    create.argtypes=[ptr,ptr,c.c_uint32,ptr,c.POINTER(ptr)]
    create.restype=hr
    parse=shell.SHCreateItemFromParsingName
    parse.argtypes=[c.c_wchar_p,ptr,ptr,c.POINTER(ptr)]
    parse.restype=hr
    op,item=ptr(),ptr()
    check(ole.CoInitializeEx(None,2))
    try:
        check(create(guid('3ad05575-8857-4850-9277-11b85bdb8e09'),None,1,
                     guid('947aab5f-0a5c-4c13-b4d6-4bf7836fc9f8'),c.byref(op)))
        check(parse(str(folder),None,guid('43826d1e-e718-42ee-bc55-a1e261c37bfe'),c.byref(item)))
        # FOFX_RECYCLEONDELETE | FOFX_ADDUNDORECORD | FOF_WANTNUKEWARNING
        check(method(op,5,c.c_uint32)(op,0x00080000|0x20000000|0x4000))
        check(method(op,18,ptr,ptr)(op,item,None))
        check(method(op,21)(op))
        aborted=c.c_int()
        check(method(op,22,c.POINTER(c.c_int))(op,c.byref(aborted)))
        if aborted.value:raise OSError('Cancelled')
    finally:
        if item:method(item,2)(item)
        if op:method(op,2)(op)
        ole.CoUninitialize()

def portable(home):
    if getattr(sys, 'frozen', False):
        if _SINGLE and inventory.single_file() == _SINGLE:
            return _SINGLE[0]
        return None
    return inventory.portable_root(HERE,home)

def _missing(path):
    # Only a confirmed absence is safe. Keep dangling links and propagate access errors.
    try:os.lstat(path)
    except FileNotFoundError:return True
    return False

def finish(home,approved):
    """Called after the UI and lock close. Verify again before the OS move."""
    if not approved:return False
    try:
        folder=portable(home)
        if folder is None or folder!=approved or not _missing(home):return False
        system={'win32':_windows,'darwin':_mac,'linux':_linux}.get(sys.platform)
        if not system:return False
        os.chdir(folder.parent)
        system(folder)
        return _missing(folder)
    except (OSError,ValueError,AttributeError,c.ArgumentError,subprocess.SubprocessError):
        return False
