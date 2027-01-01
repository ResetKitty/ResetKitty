"""Linux/Xvfb integration. Real Tk dialogs, synthetic executable and simulated readings."""
from pathlib import Path
import os, tempfile, time, sys
import tkinter as tk
from unittest.mock import patch
from resetkitty import app

def run(home,mode):
    root=tk.Tk()
    root.withdraw()
    app.FONT='Noto Sans CJK SC'
    errors=[]
    root.report_callback_exception=lambda typ,err,tb:errors.append((typ,err))
    cfg=app.Options(home)
    cfg.lang='zh'
    cfg.public=cfg.updates=False
    target=home/'合成 样本'/'codex'
    if mode=='save':
        target.parent.mkdir()
        target.write_bytes(b'\x7fELFfixture')
        target.chmod(0o700)
    else:
        assert cfg.custom and cfg.personal and cfg.client==str(target)
    assert app.limits.manual_file(str(target)), 'Run from a private directory in your home'
    def pump():
        end=time.monotonic()+.27
        while time.monotonic()<end:
            root.update()
            time.sleep(.01)
        assert not errors,errors
    def dialog(action):
        def answer():
            name='.__tk__messagebox'
            assert root.tk.call('winfo','viewable',name)
            assert root.tk.call(name+'.msg','cget','-text').endswith('\n\n'+str(target))
            root.tk.call(name+'.'+action,'invoke')
        root.after(260,answer)
    def choose():
        name='.__tk_filedialog'
        assert root.tk.call('winfo','viewable',name)
        entry=root.getvar('::tk::dialog::file::__tk_filedialog(ent)')
        root.tk.call(entry,'delete',0,'end')
        root.tk.call(entry,'insert',0,str(target))
        root.tk.call('::tk::dialog::file::ActivateEnt',name)
    with patch.object(app.startup,'enabled',return_value=False), \
         patch.object(app.limits,'detect',return_value=(None,[])) as detect, \
         patch.object(app.limits,'read_limits',return_value={'primary':{'used':35,'resets':int(time.time())+900,'minutes':300}}) as read:
        if mode!='save':dialog(mode)
        w=app.Window(root,cfg,app.monitor.DEFAULT)
        pump()
        if mode=='save':
            assert not w.path_entry.winfo_ismapped()
            w.personal_switch.invoke()
            pump()
            assert w.path_entry.winfo_viewable() and not w.source_button.winfo_ismapped()
            w.path_entry.insert(0,'/home/demo/bin/codex')
            pump()
            if 'preview' in sys.argv:
                from PIL import ImageGrab
                x,y=root.winfo_rootx(),root.winfo_rooty()
                ImageGrab.grab(bbox=(x,y,x+root.winfo_width(),y+root.winfo_height())).save('build/cli-path-zh.png')
            w.vars['client'].set('codex --help')
            pump()
            w.apply.invoke()
            assert w.warn.cget('text') and not cfg.welcome and not read.called
            root.after(350,choose)
            w.browse_button.invoke()
            pump()
            assert w.path_entry.get()==str(target) and not read.called
            dialog('cancel')
            w.apply.invoke()
            pump()
            assert not read.called and not cfg.welcome and not cfg.client
            dialog('ok')
            w.apply.invoke()
            pump()
            assert cfg.custom and cfg.personal and cfg.client==str(target)
            read.assert_called_once_with(str(target),approval=app.limits.manual_file(target))
            print('PASS real file picker, invalid input, decline then approve, one simulated reading')
        elif mode=='cancel':
            assert w.page=='settings' and not w.approved_file and not read.called
            w.check('personal')
            pump()
            assert not read.called
            print('PASS real startup confirmation cancelled, no reads even on refresh')
        else:
            read.assert_called_once_with(str(target),approval=app.limits.manual_file(target))
            detect.return_value=('/synthetic/bin/codex',[])
            w.open_panel()
            pump()
            w.source_menu.invoke(0)
            pump()
            assert not w.path_entry.winfo_ismapped()
            w.apply.invoke()
            pump()
            assert not cfg.custom and not cfg.client and not w.approved_file and read.call_count==2
            read.assert_called_with()
            print('PASS confirmed at startup, back to automatic, cleared manual approval')
        for job in root.tk.call("after","info"):
            root.tk.call("after","cancel",job)
        w.quit()

if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as tmp:
        for mode in ('save','cancel','ok'):
            run(Path(tmp),mode)
