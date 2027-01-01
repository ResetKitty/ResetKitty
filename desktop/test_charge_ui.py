"""Exercise the real quota queue and Tk pet on an isolated display, offline."""
import os
from pathlib import Path
import tempfile
import time
import tkinter as tk
from types import SimpleNamespace
from unittest.mock import patch

from resetkitty import app, limits, pet


def run():
    output = os.environ.get('RK_SHOTS')
    deadline = int(time.time()) + 14000
    with tempfile.TemporaryDirectory() as folder, patch.object(app.Window,'start'), \
            patch.object(limits,'read_limits',side_effect=AssertionError) as cli, \
            patch.object(time,'monotonic',return_value=500.) as clock:
        cfg = app.Options(Path(folder))
        cfg.welcome = cfg.personal = cfg.motion = cfg.resume5 = True
        cfg.warnings = False
        cfg.lang = 'zh'
        cfg.scale = 175
        cfg.position = [420,410]
        root = tk.Tk()
        if output:
            import subprocess
            subprocess.run(['xsetroot','-solid','#f7f2e8'],check=True)
        errors = []
        root.report_callback_exception = lambda *args: errors.append(args[1])
        window = app.Window(root,cfg,'https://example.invalid')
        cat = window.companion

        def sample(used,week,allowed,account='example'):
            data = limits.Windows(primary=dict(minutes=app.FIVE,used=used,resets=deadline),
                                  secondary=dict(minutes=app.WEEK,used=week,resets=deadline+60000))
            data.allowed,data.account_id = allowed,account
            window.results.put(('personal',window.epoch['personal'],data,None))
            window.drain()
            cat.paint()
            root.update_idletasks()
            assert not errors and not window.errors

        def capture(i):
            if not output:return
            from PIL import ImageGrab
            # Capture the actual shaped windows on Xvfb at the tested size.
            # XShape delivers Expose asynchronously when the silhouette moves.
            root.update()
            root.update()
            x = cat.x + cat.width//2
            ImageGrab.grab((x-200,cat.y-182,x+200,cat.y+258)).save(
                Path(output)/f'frame-{i:02d}.png')

        try:
            root.update()
            sample(100,100,False)
            sample(0,100,True)
            assert cat.mode!='charge' and cat.rows[0][2]==pet.MUTED_BAR
            assert not window.popup and not window.history
            sample(0,18,True)
            assert len(window.history)==1 and window.popup
            assert cat.mode=='charge' and len(cat.images)==1
            frames = cat.src['charge']
            assert len(frames)==24 and pet.CHARGE_MS==100
            for i,frame in enumerate(frames):
                clock.return_value = 500 + (i+.5)/10
                cat.paint()
                root.update_idletasks()
                assert cat.mode=='charge' and cat.current==cat.images[frame]
                assert [row[1] for row in cat.rows]==[100,82]
                capture(i)
            clock.return_value = 502.41
            cat.paint()
            assert cat.mode!='charge' and cat._charge_start is None
            assert not set(cat.images).intersection(frames)
            sample(1,19,True)
            assert len(window.history)==1 and cat.mode!='charge'
            cat.charge()
            clock.return_value += 1.45
            for percent in app.SIZES:
                cat.set_scale(percent)
                assert cat.current==cat.images[frames[14]]
                assert cat.current.width()==cat.width
                assert cat.current.height()==round(pet.CAT_HEIGHT*percent/100)
            pointer = SimpleNamespace(x_root=cat.x+65,y_root=cat.y+40)
            cat.down(pointer)
            cat.up(pointer)
            assert cat._charge_start is None and cat._paw_timer
            cat.charge()
            assert cat._charge_start is None
            cat._stop_reach()
            cat.charge()
            cat.down(pointer)
            cat.up(SimpleNamespace(x_root=pointer.x_root+40,y_root=pointer.y_root))
            assert cat._charge_start is None
            cat.charge()
            cat.win.withdraw()
            root.update()
            assert cat._charge_start is None
            window.tray = SimpleNamespace(close=lambda:None)
            cat.charge()
            assert cat._charge_start is None
            window.restore_tray()
            assert cat.mode!='charge'
            cat.charge()
            sample(0,18,True,'other')
            assert cat.mode!='charge' and not window.history and not window.popup
            assert not cli.called and not errors
            print('PASS one recovery, 24 frames, seven sizes, input, tray, account, cache and no CLI')
        finally:
            window.quit()


if __name__=='__main__':
    run()
