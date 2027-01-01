"""Run in Xvfb. Synthetic account only, no traffic, temporary settings."""
from pathlib import Path
import os
import tempfile
import time
from unittest.mock import patch
import tkinter as tk
from resetkitty import app, limits, pet


def run():
    def pump(delay=.12):
        until=time.monotonic()+delay
        while time.monotonic()<until:
            root.update()
            time.sleep(.016)
        root.update()
        assert not errors,errors

    def sample(five,week,allowed=False,only_week=False):
        now=int(time.time())
        result=limits.Windows(secondary=dict(minutes=app.WEEK,used=week,resets=now+7200))
        if not only_week:
            result['primary']=dict(minutes=app.FIVE,used=five,resets=now+18000)
        result.account_id='synthetic'
        result.allowed=allowed
        w.results.put(('personal',w.epoch['personal'],result,None))
        pump(.98)
        assert not w.errors

    def grab(name,*wins):
        if not pics:return
        from PIL import ImageGrab
        pump(.18)
        x=min(o.winfo_rootx() for o in wins)
        y=min(o.winfo_rooty() for o in wins)
        r=max(o.winfo_rootx()+o.winfo_width() for o in wins)
        b=max(o.winfo_rooty()+o.winfo_height() for o in wins)
        ImageGrab.grab(bbox=(max(0,x-16),max(0,y-16),r+16,b+16)).save(Path(pics)/(name+'.png'))

    def tip_text():
        assert w.tip is not None
        return w.tip.winfo_children()[0].cget('text')

    errors=[]
    pics=os.environ.get('RK_SHOTS')
    with tempfile.TemporaryDirectory() as tmp, patch.object(app.Window,'start'), \
            patch.object(limits,'detect',return_value=('/example/codex',[])), \
            patch.object(app.startup,'enabled',return_value=False), \
            patch.object(app.startup,'change',side_effect=AssertionError), \
            patch.object(limits,'read_limits',side_effect=AssertionError) as cli:
        root=tk.Tk()
        if pics:
            import subprocess
            subprocess.run(['xsetroot','-solid','#dce7df'],check=True)
        root.report_callback_exception=lambda *args:errors.append(args[1])
        cfg=app.Options(Path(tmp))
        cfg.welcome=cfg.personal=cfg.zh=True
        cfg.position=[735,510]
        cfg.warnings=False
        cfg.motion=False
        cfg.clock='Asia/Shanghai'
        w=app.Window(root,cfg,app.monitor.DEFAULT)
        cat=w.companion
        try:
            sample(100,100)
            w.open_panel()
            pump()
            assert not cfg.resume5 and w.resume5_switch.winfo_ismapped()
            w.resume5_switch.invoke()
            w.apply.invoke()
            pump()
            assert cfg.resume5 and app.Options(Path(tmp)).resume5
            assert w.alerts.waiting5
            sample(0,100)
            assert not w.popup and not w.history
            assert cat.rows[0][1:]==(100,pet.MUTED_BAR)
            assert cat.canvas.itemcget('pill0','fill')=='#52565a'
            assert cat.canvas.itemcget('pill1','fill')!='#52565a'
            first=w.readings.winfo_children()[0]
            canvas=next(o for o in first.winfo_children() if isinstance(o,tk.Canvas) and o.winfo_reqwidth()>100)
            canvas.event_generate('<Enter>')
            pump(.51)
            assert '周额度已用完' in tip_text() and 'UTC+08:00' in tip_text()
            grab('hover-zh',root,w.tip)
            canvas.event_generate('<Leave>')
            assert not w.tip
            grab('settings-zh',root)
            w.clock_menu.invoke(1)
            assert cfg.clock=='UTC' and app.Options(Path(tmp)).clock=='UTC'
            assert 'UTC+00:00' in w.quota_hint(app.FIVE)
            w.clock_menu.invoke(2)
            for lang in app.strings.LANGS:
                w.language_change(lang)
                pump()
                assert root.winfo_width()<570,(lang,root.winfo_width())
                assert w.resume5_switch.winfo_ismapped()
                if lang=='en':grab('settings-en',root)
            w.language_change('zh')
            w.hide()
            pump()
            cv=cat.canvas
            # Real Tk pointer movement exercises the canvas tag on the text,
            # the bar, and the gap between them, even with the panel hidden.
            cv.event_generate('<Motion>',x=48,y=88,warp=True)
            pump(.98)
            assert '周额度已用完' in tip_text()
            grab('blocked',cat.win,w.tip)
            cv.event_generate('<Motion>',x=48,y=114,warp=True)
            pump(.56)
            assert '周额度已用完' not in tip_text() and '每周' in tip_text()
            cv.event_generate('<Motion>',x=48,y=50,warp=True)
            pump()
            assert not w.tip
            sample(0,8,True)
            assert w.popup and len(w.history)==1 and w.history[0][1]==cfg.t('resume5Title')
            assert cat.mode=='charge' and cat.current==cat.images[cat.src['charge'][pet.CHARGE_STILL]]
            assert cat.canvas.itemcget('pill0','fill')!='#52565a'
            grab('ready',cat.win,w.popup)
            cloud=w.popup.winfo_children()[0]
            for tag in ['words','close']:
                box=cloud.bbox(tag)
                for key in ('<ButtonPress-1>','<ButtonRelease-1>'):
                    cloud.event_generate(key,x=(box[0]+box[2])//2,y=(box[1]+box[3])//2)
                pump()
                assert bool(w.popup)==(tag=='words')
            sample(1,9,True)
            assert not w.popup and len(w.history)==1
            w.open_panel()
            sample(0,11,True,only_week=True)
            assert not w.resume5_switch.winfo_ismapped()
            assert cfg.resume5
            assert not cli.called
            print('PASS: opt-in saved at 0%, weekly blocking, pet and panel hover, timezone, 9 languages, one green notification, weekly-only.')
        finally:
            w.quit()


if __name__=='__main__':
    run()
