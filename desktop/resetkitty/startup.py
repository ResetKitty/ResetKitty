"""An optional, visible per-user login item. No writes during discovery."""
import os
from pathlib import Path, PureWindowsPath
import plistlib
import re
import stat
import subprocess
import sys
from tempfile import NamedTemporaryFile

NAME = 'ResetKitty'
RUN = r'Software\Microsoft\Windows\CurrentVersion\Run'


def command():
    launcher = os.environ.get('RESETKITTY_LAUNCHER')
    if launcher:
        if not Path(launcher).is_absolute() or '/AppTranslocation/' in launcher:
            raise ValueError('Move the app to a permanent location first')
        return [launcher,'--startup']
    exe = Path(sys.executable)
    if os.name == 'nt' and exe.with_name('pythonw.exe').exists():
        exe = exe.with_name('pythonw.exe')
    return [str(exe),'-I','-B',str(Path(__file__).resolve().with_name('app.py')),'--startup']


def location():
    if sys.platform=='darwin':
        return Path.home()/'Library'/'LaunchAgents'/'app.resetkitty.login.plist'
    return Path(os.environ.get('XDG_CONFIG_HOME') or Path.home()/'.config')/'autostart'/'ResetKitty.desktop'


def _read(path):
    # Never follow a login-file link or migrate a file shared with another path.
    info=path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_uid!=os.getuid():
        raise ValueError('Unrecognized login file')
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as source:
        if not os.path.samestat(info,os.fstat(source.fileno())):
            raise ValueError('Login file changed')
        return source.read(65537)


def enabled(*,strict=False):
    try:
        if os.name=='nt':
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,RUN) as key:
                return winreg.QueryValueEx(key,NAME)==(subprocess.list2cmdline(command()),winreg.REG_SZ)
        return _read(location())==item()
    except FileNotFoundError:
        return False
    except (OSError,ValueError,plistlib.InvalidFileException):
        if strict:raise
        return False


def item(args=None):
    if args is None:args=command()
    if sys.platform=='darwin':
        return plistlib.dumps({'Label':'app.resetkitty.login','ProgramArguments':args,
                              'RunAtLoad':True,'LimitLoadToSessionType':'Aqua'})
    def quote(arg):
        if '\n' in arg or '\r' in arg:
            raise ValueError('Invalid application path')
        for ch in ('\\','"','$','`'):
            arg=arg.replace(ch,'\\'+ch)
        return '"'+arg.replace('%','%%').replace('\\','\\\\')+'"'
    return ('[Desktop Entry]\nType=Application\nName=ResetKitty\nTerminal=false\nExec='+
            ' '.join(quote(a) for a in args)+'\n').encode('utf8')


def _old_item(data):
    # Require our entire generated file, with only the old launcher path varying.
    # Do not run, resolve or even stat the location named in the login item.
    marker='RESETKITTY_LAUNCHER_PATH'
    prefix,_,suffix=item([marker,'--startup']).partition(marker.encode())
    if len(data)>65536 or not data.startswith(prefix) or not data.endswith(suffix):
        return False
    value=data[len(prefix):-len(suffix)].decode('utf8')
    if sys.platform=='darwin':
        value=value.replace('&lt;','<').replace('&gt;','>').replace('&amp;','&')
        known=value.endswith('/ResetKitty.app/Contents/MacOS/ResetKitty')
    else:
        value=re.sub(r'\\(.)',r'\1',value.replace('\\\\','\\').replace('%%','%'))
        known=Path(value).name in ('ResetKitty','ResetKitty-Linux-x64')
    return (known and value.isprintable() and Path(value).is_absolute()
            and '..' not in Path(value).parts and item([value,'--startup'])==data)


def _old_run(line):
    if not isinstance(line,str) or not line.isprintable():return False
    value=line.removesuffix(' --startup').strip('"')
    path=PureWindowsPath(value)
    return (path.is_absolute() and len(path.drive)==2 and '..' not in path.parts
            and path.name.lower() in ('resetkitty.exe','resetkitty-windows-x64.exe')
            and subprocess.list2cmdline([value,'--startup'])==line)


def change(wanted):
    if not wanted and not enabled(strict=True):
        return
    if os.name=='nt':
        import winreg
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,RUN,0,winreg.KEY_SET_VALUE|winreg.KEY_QUERY_VALUE) as key:
            current=subprocess.list2cmdline(command())
            try:old,kind=winreg.QueryValueEx(key,NAME)
            except FileNotFoundError:old,kind=None,winreg.REG_SZ
            if kind!=winreg.REG_SZ:
                raise ValueError('Unrecognized login item')
            if not wanted:
                if old!=current:return
                winreg.DeleteValue(key,NAME)
            elif old!=current:
                if old is not None and not _old_run(old):
                    raise ValueError('Unrecognized login item')
                winreg.SetValueEx(key,NAME,0,winreg.REG_SZ,current)
        return
    path=location()
    try:old=_read(path)
    except FileNotFoundError:old=None
    data=item()
    if not wanted:
        if old==data:path.unlink(missing_ok=True)
        return
    if old==data:return
    if old is not None and not _old_item(old):
        raise ValueError('Unrecognized login item')
    path.parent.mkdir(parents=True,exist_ok=True)
    # Publish only a completely written file. A concurrent install wins.
    out=NamedTemporaryFile(dir=path.parent,delete=False)
    tmp=Path(out.name)
    try:
        with out:out.write(data)
        if old is None:os.link(tmp,path)
        elif _read(path)==old:tmp.replace(path)
        else:raise ValueError('Login file changed')
    finally:
        tmp.unlink(missing_ok=True)
