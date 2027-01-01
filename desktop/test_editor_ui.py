"""Run on an isolated X display. Neither a real CLI nor a network is used."""
def run(home):
    import tkinter as tk
    import time
    from unittest.mock import patch
    from resetkitty import app
    root=tk.Tk()
    errors=[]
    root.report_callback_exception=lambda kind,err,tb:errors.append(err)
    cfg=app.Options(home)
    cfg.zh=True
    def pump(delay=.065):
        end=time.monotonic()+delay
        while time.monotonic()<end:
            root.update()
            time.sleep(.005)
        assert not errors,errors
    def snap(name):
        from PIL import ImageGrab
        x,y=root.winfo_rootx(),root.winfo_rooty()
        ImageGrab.grab(bbox=(x,y,x+root.winfo_width(),y+root.winfo_height())).save('build/'+name+'.png')
    now=int(time.time())
    with patch.object(app.Window,'start'), patch.object(app.Window,'check'), \
         patch.object(app.limits,'read_limits',return_value={'primary':dict(minutes=300,resets=now+3600,used=34)}), \
         patch.object(app.limits,'detect',return_value=('/example/codex',[])), \
         patch.object(app.startup,'enabled',return_value=False):
        w=app.Window(root,cfg,app.monitor.DEFAULT)
        pump()
        assert not w.window_checks[300].winfo_viewable()
        assert 'scale' not in w.vars and w.recent.winfo_viewable()
        snap('welcome-zh')
        w.personal_switch.invoke()
        pump(.50)
        assert w.window_checks[300].winfo_viewable()
        assert not w.window_checks[10080].winfo_viewable() and set(w.eyes)=={300}
        root.geometry('+70+40')
        pump()
        def stationary():
            pump()
            assert abs(root.winfo_x()-70)<3 and abs(root.winfo_y()-40)<3,root.geometry()
        w.add_buttons[300].invoke()
        entry=w.inputs[-1]
        entry.focus_force()
        entry.insert(0,'7')
        pump(.75)
        assert entry==w.inputs[-1] and entry.get()=='7'
        entry.insert('end','3')
        pump(.65)
        assert entry==w.inputs[-1] and entry.get()=='73'
        entry.event_generate('<Return>')
        stationary()
        assert [e.get() for e in w.inputs]==['73','80','95']
        w.language_change('en')
        stationary()
        assert w.vars['personal'].get() and w.inputs[0].get()=='73'
        w.language_change('zh')
        pump()
        w.apply.invoke()
        pump(.5)
        assert w.page is None and root.state()=='withdrawn'
        w.open_panel()
        pump()
        root.geometry('+70+40')
        stationary()
        assert cfg.personal and cfg.levels==(73,80,95)
        assert 'scale' not in w.vars
        w.set_scale(125)
        stationary()
        assert w.companion.scale==125 and app.Options(home).scale==125
        w.set_scale(100)
        stationary()
        assert w.companion.scale==100
        print('PASS stable position and draft on first use, independent cat size')
        now=int(time.time())
        def sample(minutes):
            w.alerts.windows={'primary':dict(minutes=minutes,resets=now+3600,used=34)}
            w.alerts.sample_at=now
            w.paint()
            pump()
        sample(10080)
        assert not w.window_checks[300].winfo_viewable() and w.window_checks[10080].winfo_viewable()
        assert w.window_checks[10080].winfo_rooty()>root.winfo_rooty()
        snap('weekly-only')
        sample(300)
        assert w.window_checks[300].winfo_viewable() and not w.window_checks[10080].winfo_viewable()
        w.inputs[0].delete(0,'end')
        w.personal_switch.invoke()
        pump()
        assert not w.window_checks[300].winfo_viewable()
        assert not w.personal_hint.winfo_viewable() and not w.refresh.winfo_viewable()
        w.personal_switch.invoke()
        pump()
        assert w.inputs[0].get()==''
        w.personal_switch.invoke()
        w.apply.invoke()
        stationary()
        assert not cfg.personal and app.Options(home).levels==(73,80,95)
        snap('simple-settings')
        print('PASS unavailable periods hidden, hidden invalid draft cannot block save or erase saved rules')
        w.quit()

if __name__=='__main__':
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as path:
        run(Path(path))
