"""Xvfb test of the full desktop UI with synthetic quota readings and no network."""
if __name__ == '__main__':
    from pathlib import Path
    from resetkitty import app
    import tempfile
    from unittest.mock import patch
    import tkinter as tk
    import time
    import sys
    import traceback
    from PIL import ImageGrab
    p=Path("build")
    p.mkdir(exist_ok=True)
    fails=[]
    def pump():
        for _ in range(7):
            root.update()
            time.sleep(.016)
        assert not fails,fails
    def capture(x,y,w,h,name):
        pump()
        ImageGrab.grab(bbox=(x,y,x+w,y+h)).save(p/(name+'.png'))
    def panel(name):
        pump()
        capture(root.winfo_rootx(),root.winfo_rooty(),root.winfo_width(),root.winfo_height(),name)
    def bubble(name):
        pump()
        win=w.popup
        left=min(cat.x,win.winfo_rootx())-25
        top=min(cat.y,win.winfo_rooty())-20
        right=max(cat.x+cat.width,win.winfo_rootx()+win.winfo_width())+25
        bottom=max(cat.y+cat.height,win.winfo_rooty()+win.winfo_height())+20
        capture(left,top,right-left,bottom-top,name)
        canvas=win.winfo_children()[0]
        for tag in (canvas.find_withtag('words')[-1],'close'):
            x1,y1,x2,y2=canvas.bbox(tag)
            for kind in ('<Motion>','<Button-1>','<ButtonRelease-1>'):
                canvas.event_generate(kind,x=(x1+x2)//2,y=(y1+y2)//2)
            pump()
            assert w.popup is (None if tag=='close' else win)
            assert root.state()=='withdrawn' and w.page is None
    def sample(used,week,account='local',allowed=True):
        snap=app.limits.Windows(primary=dict(minutes=300,used=used,resets=now+13500),secondary=dict(minutes=10080,used=week,resets=now+66000))
        snap.allowed=allowed
        snap.account_id=account
        snap.expiries=(now+70000,)
        snap.credit_count=1
        return snap
    def err(typ,e,tb):
        traceback.print_exception(typ,e,tb)
        fails.append(str(e))
    with tempfile.TemporaryDirectory() as tmp, patch.object(app.Window,'start'),patch.object(app.limits,'detect',return_value=('/example/codex',[])),patch.object(app.startup,'enabled',return_value=False),patch.object(app.startup,'change',side_effect=AssertionError):
        root=tk.Tk()
        root.report_callback_exception=err
        root.configure(bg='#fffdf8')
        root.tk.call('tk','appname','test')
        import subprocess
        subprocess.run(['xsetroot','-solid','#dce7df'],check=True)
        cfg=app.Options(Path(tmp))
        cfg.zh=True
        cfg.welcome=cfg.personal=True
        cfg.position=[990,560]
        now=int(time.time())
        w=app.Window(root,cfg,app.monitor.DEFAULT)
        cat=w.companion
        w.open_panel('settings')
        w.set_scale(150)
        pump()
        assert cat.scale==150 and cat.width==180,(cat.scale,cat.width)
        w.language_change('en')
        pump()
        assert 'scale' not in w.vars and cfg.scale==150 and cat.scale==150
        w.language_change('zh')
        pump()
        panel('scale-zh')
        w.set_scale(100)
        pump()
        assert cat.scale==100
        w.set_scale(175)
        pump()
        w.hide()
        pump()
        assert cat.scale==175 and app.Options(Path(tmp)).scale==175
        w.open_panel('settings')
        w.set_scale(150)
        pump()
        w.apply.invoke()
        pump()
        assert cat.scale==app.Options(Path(tmp)).scale==150
        w.hide()
        w.set_scale(125)
        assert cat.scale==app.Options(Path(tmp)).scale==125
        for size in app.SIZES:
            w.set_scale(size)
            pump()
            assert cat.width==round(120*size/100)
        w.set_scale(125)
        for i,used in enumerate((43,46,49,52)):
            result=sample(used,35)
            messages=w.alerts.accept('personal',result,now-900+300*i)
            for msg in messages:w.show(*msg)
            pump()
        assert len(w.history)==1,len(w.history)
        bubble('cloud-ticket')
        assert w.pace_text() and '1 小时 20 分钟' in w.pace_text()[1],w.pace_text()
        w.open_panel()
        panel('quota-zh')
        w.hide()
        w.speak_pace()
        bubble('cloud-time')
        for used,week in ((96,85),(1,85),(2,96),(2,3)):
            w.results.put(('personal',w.epoch['personal'],sample(used,week),None))
            for _ in range(5):pump()
            if used==1:
                assert not w.popup and not w.celebrate
            else:
                assert w.popup
                bubble('cloud-'+str(week))
        w.open_panel()
        for size in app.SIZES:
            w.set_scale(size)
            pump()
            for minutes,count in [(300,1),(10080,0),(300,1),(10080,2)]:
                w.eyes[minutes].event_generate('<Button-1>')
                pump()
                assert cat.row_count==count and cat.height==round((76+count*26)*size/100),(size,minutes,count,cat.row_count,cat.height,cat.scale, w.eyes[minutes].winfo_ismapped())
            assert cat.x>=0 and cat.y>=0
        w.set_scale(125)
        w.open_history()
        panel('history-zh')
        assert len(w.history)==4,len(w.history)
        for _ in range(50):
            w.history.appendleft((now,'Example','sample'))
        assert len(w.history)==40
        w.open_history(99)
        pump()
        assert w.history_index==7
        w.clear_history()
        pump()
        assert not w.history and w.history_index==0
        w.open_panel()
        assert not fails
        w.quit()
        print('PASS immediate size save, 7 sizes × 4 bar configurations, language change, 5-hour silence, weekly, pace, ticket cloud, history cap, paging and clearing.')
