"""Run on an isolated desktop with xvfb-run -a python -B test_paw_ui.py."""
from types import SimpleNamespace
import time
import tkinter as tk
from unittest.mock import Mock

from resetkitty.pet import Pet


def pad(frame):
    """The average position of the three toes and the central pink pad."""
    points = [(x,y) for y in range(0,frame.height(),2) for x in range(0,frame.width(),2)
              if frame.get(x,y)==(239,121,106)]
    assert points
    return tuple(sum(axis)/len(axis) for axis in zip(*points))


def simulate():
    root = tk.Tk()
    root.withdraw()
    failures = []
    root.report_callback_exception = lambda kind,error,tb: failures.append((kind,error))
    rows = [('5h   82%',82,'#8de8b7'), ('7d   61%',61,'#f7c473')]
    cfg = SimpleNamespace(scale=100, motion=True, position=[90,75])
    owner = SimpleNamespace(root=root, cfg=cfg, tray=None, badge_rows=lambda:rows,
                            status=lambda:('sleep',), save=Mock(), toggle_panel=Mock(),
                            menu=Mock(), wheel_size=Mock())
    cat = Pet(owner)
    cat.win.winfo_pointerxy = pointer = Mock(return_value=(108,98))

    def pump(seconds=.04):
        until = time.monotonic()+seconds
        while time.monotonic()<until:
            root.update()
            time.sleep(.004)
        assert not failures,failures

    def mouse(name,x,y):
        cat.canvas.event_generate(name, x=x, y=y, rootx=cat.x+x, rooty=cat.y+y)

    def tap(x,y):
        mouse('<ButtonPress-1>',x,y)
        mouse('<ButtonRelease-1>',x,y)

    def unchanged():
        assert root.state()=='withdrawn' and root.winfo_children()==[cat.win]
        assert owner.toggle_panel.call_count==owner.save.call_count==0
        assert cfg.position==[90,75] and (cat.x,cat.y)==(90,75)

    try:
        pump()
        assert cat.shape and cat.win.winfo_viewable()
        tap(20,45)
        pump(.22)
        first = pad(cat.current)
        assert first[0]<35 and first[1]<30,first
        pointer.return_value = (126,134)
        pump(.18)
        next_pad = pad(cat.current)
        assert next_pad[0]>first[0]+4 and next_pad[1]>first[1]+12,(first,next_pad)
        assert cat.row_count==2 and cat.canvas.itemcget(cat.label,'text')==rows[0][0]
        assert len(cat.shape.cache)<=len(cat.images)+1
        unchanged()
        pump(.46)
        assert cat._paw_timer is None and cat.current in cat.images.values()
        assert set(cat.shape.cache)==set(cat.images.values())
        unchanged()
        print('PASS left tap, short pointer tracking, return to rest, two quota bars, no popups')

        cfg.motion=False
        pointer.reset_mock()
        tap(93,43)
        hold=cat.current
        assert pad(hold)[0]>85
        pump(.18)
        assert cat.current==hold
        pump(.32)
        assert cat._paw_timer is None and not pointer.called
        unchanged()
        print('PASS mirrored paw and single still reaction when motion is off')

        tap(92,89)
        assert cat._paw_timer is not None
        rows.pop()
        cat.refresh_badges()
        assert cat.row_count==1 and cat.current in cat.shape.cache
        rows.clear()
        cat.refresh_badges()
        assert cat.row_count==0 and cat.current in cat.shape.cache
        for scale in (50,75,125,150,175,200,100):
            cat.set_scale(scale)
            assert cat._paw_timer is None
            tap(cat.width-1,1)
            assert cat.current.width()==cat.width
            assert cat.current in cat.shape.cache
            assert len(cat.shape.cache)<=len(cat.images)+1
        owner.tray=object()
        cat.win.withdraw()
        pump()
        assert cat._paw_timer is None and not cat.win.winfo_viewable()
        owner.tray=None
        cat.paint()
        cat.win.deiconify()
        pump()
        assert cat.win.winfo_viewable() and cat.current in cat.images.values()
        unchanged()
        print('PASS badges, scaling, X11 shape cache and tray interruption')

        tap(22,54)
        tap(102,53)
        assert pad(cat.current)[0]>85
        mouse('<ButtonPress-1>',50,54)
        mouse('<B1-Motion>',81,75)
        mouse('<ButtonRelease-1>',50,54)
        pump()
        assert not cat._paw_timer and cat.drag is None
        assert cfg.position==[121,96] and (cat.x,cat.y)==(121,96)
        owner.save.assert_called_once_with()
        owner.toggle_panel.assert_not_called()
        mouse('<Button-3>',65,42)
        owner.menu.assert_called_once()
        print('PASS repeated tap, drag saves once, right click still opens menu')
    finally:
        cat.close()
        root.destroy()


if __name__=='__main__':
    simulate()
