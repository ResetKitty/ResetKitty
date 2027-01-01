"""On an isolated Tk display with synthetic quota. No user data, CLI or network."""
from pathlib import Path
import os
import tempfile
import time
import tkinter as tk
from unittest.mock import patch
from resetkitty import app, clocks, limits


def run():
    shots=os.environ.get('RK_SHOTS')
    def pump():
        root.update()
        root.update_idletasks()
        assert not errors,errors

    def grab(name,*widgets):
        if not shots:return
        from PIL import ImageGrab
        pump()
        left=min(w.winfo_rootx() for w in widgets)
        top=min(w.winfo_rooty() for w in widgets)
        right=max(w.winfo_rootx()+w.winfo_width() for w in widgets)
        bottom=max(w.winfo_rooty()+w.winfo_height() for w in widgets)
        ImageGrab.grab((left,top,right,bottom)).save(Path(shots)/(name+'.png'))

    def all_zones():
        w.clock_menu.invoke('end')
        pump()
        assert w.page=='zones'
        assert len(w.zone_view.get_children())==len(clocks.KEYS)
        assert root.winfo_height()<=root.winfo_screenheight()
        assert root.winfo_width()<570
        w.zone_entry.focus_force()
        pump()

    def search(q):
        w.zone_entry.delete(0,'end')
        w.zone_entry.insert(0,q)
        pump()
        return w.zone_view.get_children()

    with tempfile.TemporaryDirectory() as tmp, patch.object(app.Window,'start'), \
            patch.object(limits,'detect',return_value=('/example/codex',[])), \
            patch.object(app.startup,'enabled',return_value=False), \
            patch.object(limits,'read_limits',side_effect=AssertionError):
        errors=[]
        root=tk.Tk()
        if shots:
            import subprocess
            subprocess.run(['xsetroot','-solid','#dce7df'],check=True)
        root.report_callback_exception=lambda *error:errors.append(str(error[1]))
        home=Path(tmp)
        cfg=app.Options(home)
        cfg.welcome=cfg.personal=cfg.zh=True
        cfg.motion=cfg.public=cfg.updates=False
        cfg.position=[690,440]
        w=app.Window(root,cfg,app.monitor.DEFAULT)
        try:
            now=int(time.time())
            data=limits.Windows(primary=dict(minutes=300,used=31,resets=now+5250),
                                secondary=dict(minutes=10080,used=75,resets=now+183000))
            data.account_id='sample'
            data.allowed=True
            w.alerts.accept('personal',data,now)
            w.open_panel()
            root.focus_force()
            pump()
            assert cfg.clock=='local'
            w.clock_menu.post(w.clock_button.winfo_rootx()+w.clock_button.winfo_width()-w.clock_menu.winfo_reqwidth(),
                              w.clock_button.winfo_rooty()+24)
            pump()
            assert w.clock_menu.index('end')<18
            grab('quick',root,w.clock_menu)
            w.clock_menu.unpost()
            w.vars['resume5'].set(True)
            all_zones()
            grab('all',root)
            assert not search('no-city-by-that-name')
            w.zone_entry.event_generate('<Return>')
            pump()
            assert w.page=='zones'
            assert 'Asia/Hong_Kong' in search('UTC+8')
            grab('offset',root)
            assert search('纽约')[0]=='America/New_York'
            w.zone_entry.event_generate('<Return>')
            pump()
            assert w.page=='settings' and cfg.clock=='America/New_York'
            assert app.Options(home).clock==cfg.clock
            assert w.vars['resume5'].get() and not app.Options(home).resume5
            assert '纽约' in w.quota_hint(app.FIVE)
            all_zones()
            assert search('kathmandu')[0]=='Asia/Kathmandu'
            view=w.zone_view
            x,y,width,height=view.bbox('Asia/Kathmandu')
            for event in ('<ButtonPress-1>','<ButtonRelease-1>'):
                view.event_generate(event,x=x+20,y=y+height//2)
                pump()
            assert w.page=='settings' and cfg.clock=='Asia/Kathmandu'
            assert 'UTC+05:45' in w.quota_hint(app.FIVE)
            assert 'UTC+05:45' in w.clock_menu.entrycget(2,'accelerator')
            for lang in app.strings.LANGS:
                w.language_change(lang)
                pump()
                all_zones()
                if lang=='en':grab('all-en',root)
                assert 'America/Los_Angeles' in search('San Francisco')
                w.zone_entry.event_generate('<Escape>')
                pump()
                assert w.page=='settings' and cfg.clock=='Asia/Kathmandu'
                assert w.vars['resume5'].get()
            all_zones()
            w.language_change('zh')
            pump()
            assert w.zone_view.selection()==('Asia/Kathmandu',)
            w.hide()
            pump()
            w.clock_menu.invoke(0)
            assert app.Options(home).clock=='local'
            assert w.vars['resume5'].get()
            assert not errors,errors
            print('PASS time zones: shortcuts, saved selection, draft retained, search by offset/alias, keyboard/mouse, 9 languages')
        finally:
            w.quit()


if __name__=='__main__':run()
