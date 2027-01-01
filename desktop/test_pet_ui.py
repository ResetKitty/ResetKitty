"""xvfb-run -a python -B test_pet_ui.py. No network, real credentials or startup entries."""
from pathlib import Path
import os,sys,time,json,tempfile
from unittest.mock import patch
import tkinter as tk
from resetkitty import app, startup
from test_kitty_monitor import row

def simulate(home):
    now=int(time.time())
    root=tk.Tk()
    root.withdraw()
    app.FONT='Noto Sans CJK SC'
    failures=[]
    root.report_callback_exception=lambda typ,err,tb:failures.append((typ,err))
    cfg=app.Options(home)
    cfg.zh=True
    url=app.monitor.DEFAULT
    data={'checked':now,'events':[]}
    with patch.object(app.monitor,'read_feed',return_value=data) as feed, \
         patch.object(app.monitor,'read_version',return_value=app.VERSION) as release, \
         patch.object(app.limits,'read_limits',return_value={'primary':row(38,now+3600),'secondary':row(48,now+86400,length=10080)}) as cli, \
         patch.object(app.webbrowser,'open') as browser,patch.object(app.messagebox,'askokcancel',return_value=True), patch.object(app.limits,'detect',return_value=('/example/bin/codex',[])) as detect, patch.object(app.monitor,'delivered',return_value=False):
        w=app.Window(root,cfg,url)
        cat=w.companion
        def pump(t=.25):
            end=time.monotonic()+t
            while time.monotonic()<end:
                root.update()
                time.sleep(.01)
            assert not failures,failures
        def wait():
            for n in range(35):
                pump(.05)
                if not w.pending and cat.row_count==len(w.badge_rows()):return
            raise RuntimeError('Worker timed out')
        def check_bubble():
            pop=w.popup
            canvas=pop.winfo_children()[0]
            queue=list(w.notices)
            def click(tag):
                x1,y1,x2,y2=canvas.bbox(tag)
                for kind in ('<Motion>','<Button-1>','<ButtonRelease-1>'):
                    canvas.event_generate(kind,x=(x1+x2)//2,y=(y1+y2)//2)
                pump(.06)
            click(canvas.find_withtag('words')[-1])
            assert w.popup is pop and pop.winfo_viewable() and w.notices==queue
            click('close')
            assert not pop.winfo_exists() and bool(w.popup)==bool(queue)
            assert root.state()=='withdrawn' and w.page is None
            browser.assert_not_called()
        def snap(win,name):
            if 'preview' in sys.argv:
                from PIL import ImageGrab
                pump()
                x,y=win.winfo_rootx(),win.winfo_rooty()
                ImageGrab.grab(bbox=(x,y,x+win.winfo_width(),y+win.winfo_height())).save('build/'+name+'.png')
        pump(.7)
        assert w.page=='settings' and not cfg.welcome and not w.vars['login'].get()
        assert w.apply.cget('text')==cfg.t('start')
        assert w.recent.winfo_viewable() and 'scale' not in w.vars and not hasattr(w,'cancel')
        assert not cli.called and not feed.called and not release.called
        assert cat.shape and cat.win.winfo_viewable()
        assert not w.window_checks[300].winfo_viewable()
        w.personal_switch.invoke()
        assert not w.window_checks[300].winfo_viewable()
        pump(.55)
        assert set(w.eyes)=={300,10080} and len(w.badge_rows())==2
        assert not w.path_entry.winfo_viewable() and cli.call_count==1
        w.add_buttons[300].invoke()
        assert len(w.inputs)==3
        w.inputs[-1].insert(0,'50')
        w.add_buttons[10080].invoke()
        w.alert_inputs[10080][-1].insert(0,'60')

        for i,lang in enumerate(app.strings.LANGS):
            w.languages.invoke(i)
            pump(.04)
            assert cfg.lang==lang
            assert [v.get() for v in w.inputs]==['50','80','95'] and [v.get() for v in w.alert_inputs[10080]]==['60','80','95']
            assert root.winfo_width()<570 and root.winfo_height()<800
            snap(root,'setup-'+lang)
        w.language_change('zh')
        for period in (300,10080):
            w.alert_inputs[period][0].master.winfo_children()[-1].invoke()
            assert len(w.alert_inputs[period])==2
        pump()  # Let the newly translated panel finish discovery and layout.
        w.header.event_generate('<Motion>',warp=True,x=8,y=8)
        pump(.5)
        assert root.winfo_containing(*root.winfo_pointerxy()) is w.header
        assert w.tip and w.tip.winfo_viewable()
        assert w.tip.winfo_children()[0].cget('text').replace('\n','')==cfg.raw('hintMotion')
        root.event_generate('<Motion>',warp=True,x=2,y=2)
        pump(.05)
        assert w.tip is None
        w.inputs[1].delete(0,'end');w.inputs[1].insert(0,'101')
        w.apply.invoke()
        assert not cfg.welcome and w.warn.cget('text')
        w.inputs[1].delete(0,'end');w.inputs[1].insert(0,'95')
        for k in ('personal','login'):w.vars[k].set(True)
        w.apply.invoke()
        wait()
        assert startup.enabled() and w.page is None and not w.errors
        assert root.state()=='withdrawn' and cat.win.winfo_viewable()
        assert cli.call_count==1
        w.open_panel()
        pump()
        assert w.apply.cget('text')==cfg.t('save')
        assert w.status()[2]==52 and '7d' in w.status()[1]
        assert not w.popup
        snap(root,'quota-zh')
        assert set(w.eyes)=={300,10080} and cat.height==128
        assert [r[1] for r in w.badge_rows()]==[62,52]
        for minutes,height,rows in [(10080,102,[62]),(300,76,[]),(10080,102,[52]),(300,128,[62,52])]:
            w.eyes[minutes].event_generate('<Button-1>')
            pump(.13)
            assert cat.height==height and [r[1] for r in w.badge_rows()]==rows,(cat.height,w.badge_rows())
            assert cfg.five and cfg.week and cfg.levels==(80,95)
            saved=app.Options(home)
            assert (saved.show5,saved.show7)==(cfg.show5,cfg.show7)
            if height==102 and rows==[52]:snap(root,'quota-week')
        detect.return_value=(None,[('VS Code','/example/codex')])
        w.open_panel('settings')
        pump()
        assert w.vars['client'].get()=='/example/codex'
        counts=cli.call_count
        with patch.object(app.messagebox,'askokcancel',return_value=False):
            w.apply.invoke()
        assert w.page=='settings' and not cfg.client and cli.call_count==counts
        detect.return_value=(None,[('VS Code','/example/codex'),('Codex app','/example/app')])
        w.open_panel('settings')
        pump()
        assert w.vars['client'].get()==''
        w.apply.invoke()
        assert w.warn.cget('text') and cli.call_count==counts
        w.source_menu.invoke(1)
        w.apply.invoke()
        wait()
        cli.assert_called_with('/example/codex')
        detect.return_value=('/example/bin/codex',[('VS Code','/example/codex')])
        w.open_panel('settings')
        pump()
        assert w.source_button.winfo_viewable() and w.vars['client'].get()=='/example/codex'
        w.source_menu.invoke(0)
        pump()
        assert not w.source_button.winfo_viewable()
        w.apply.invoke()
        wait()
        cli.assert_called_with()
        w.open_panel('settings')
        w.add_buttons[300].invoke()
        w.inputs[2].insert(0,'60')
        w.window_checks[10080].invoke()
        snap(root,'settings-zh')
        w.apply.invoke()
        assert cfg.levels==(60,80,95) and cfg.weekly==(80,95) and not cfg.week
        w.open_panel('settings')
        w.inputs[0].master.winfo_children()[-1].invoke()
        w.window_checks[10080].invoke()
        w.apply.invoke()
        assert cfg.levels==(80,95) and cfg.week
        for mood in ['wave','love','fish','yarn','stretch']:
            w.play()
            assert w.status()[0]==mood
        w.preview_until=0
        w.hide();pump()
        assert root.state()=='withdrawn' and cat.win.winfo_viewable()
        x0,y0=cat.x,cat.y
        def event(key,x,y):
            cat.canvas.event_generate(key,rootx=x,rooty=y,x=40,y=88)
        event('<ButtonPress-1>',x0+40,y0+88)
        event('<B1-Motion>',x0-130,y0-120)
        event('<ButtonRelease-1>',x0-130,y0-120)
        pump()
        assert [cat.x,cat.y]==[x0-170,y0-208] and app.Options(home).position==[cat.x,cat.y]
        assert root.state()=='withdrawn'
        event('<ButtonPress-1>',cat.x+40,cat.y+88)
        event('<ButtonRelease-1>',cat.x+40,cat.y+88)
        pump()
        assert root.state()=='withdrawn' and w.page is None
        pump(.8)
        w.bring_settings()
        pump()
        assert root.state()=='normal' and w.page=='settings'
        w.language_change()
        snap(root,'quota-en')
        w.language_change()
        w.hide()
        for used,pose,alert in [(72,'idle',False),(80,'grumpy',True),(84,'grumpy',False),(95,'low',True),(100,'empty',False),(5,'excited',False)]:
            cli.return_value={'primary':row(used,now+3600)}
            w.check('personal');wait();pump()
            assert w.status()[0]==pose and cat.mode==pose,(pose,w.status(),cat.mode)
            assert bool(w.popup)==alert
            if used==72:
                w.open_panel('settings')
                assert not w.window_checks[10080].winfo_viewable() and len(w.badge_rows())==1
                w.hide();w.hide()
            if alert:
                snap(w.popup,'alert-'+str(used))
                check_bubble()
        assert not w.popup
        release.return_value='99.0.0'
        w.check('updates');wait();pump()
        assert w.popup
        check_bubble()
        w.check('updates');wait()
        assert not w.popup
        data['events']=[dict(day='2026-12-30',id='2100000000000000001',ts=now)]
        w.check('public');wait();pump()
        assert w.popup
        check_bubble()
        w.check('public');wait()
        assert not w.popup
        with patch.object(w,'make_tray') as make_tray:
            w.to_tray()
            w.show('First','One')
            w.show('Second','Two')
            pump()
            assert len(w.notices)==1 and [msg[1] for msg in list(w.history)[:2]]==['Second','First']
            for body in ('One','Two'):
                canvas=w.popup.winfo_children()[0]
                assert body in [canvas.itemcget(item,'text') for item in canvas.find_withtag('words')]
                check_bubble()
                assert w.tray is make_tray.return_value and not cat.win.winfo_ismapped()
            assert not w.popup and not w.notices
            w.restore_tray()
        w.open_panel('settings')
        for name in ('updates','personal','public'):w.vars[name].set(False)
        w.apply.invoke()
        counts=cli.call_count,feed.call_count,release.call_count
        w.check()
        pump()
        assert counts==(cli.call_count,feed.call_count,release.call_count)
        (home/'options.tmp').write_text('x')
        (home/'unrelated').write_text('preserve')
        with patch.object(app.messagebox,'askokcancel',return_value=False):
            w.cleanup()
            assert startup.enabled() and cfg.path.exists()
        w.cleanup()
        assert (home/'unrelated').exists() and not (home/'options.tmp').exists()
        assert not startup.enabled() and not cfg.path.exists()
        print('PASS UI: first run, private defaults, opt-in, autostart, usage, 9 languages, independent rules, 12 poses, drag, click, thresholds, recovery, site, version, opt-out, cleanup')

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        with patch.dict(os.environ,{'XDG_CONFIG_HOME':tmp+'/cfg','RESETKITTY_LAUNCHER':tmp+'/猫 demo/ResetKitty'}):
            simulate(Path(tmp))
