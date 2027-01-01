"""Run with xvfb-run -a python -B test_popup_ui.py. Uses synthetic settings only."""
from pathlib import Path
from types import SimpleNamespace
import sys
import tkinter as tk
from unittest.mock import patch

from resetkitty import pet, popup, strings


class Owner:
    tray = None
    context_menu = None

    def __init__(self,root):
        self.root = root
        self.cfg = SimpleNamespace(welcome=True,lang='en',motion=False,position=[24,24],scale=100)
        self.cfg.t = lambda key: strings.display(strings.STRINGS[key][self.cfg.lang])
        self.actions = []
        self.companion = pet.Pet(self)

    def status(self):
        return ('excited','5h  72%',72,'#86ddb4')

    def badge_rows(self):
        return [self.status()[1:],('7d  36%',36,'#ffb95e')]

    def menu(self,event):
        return popup.show(self,event)

    def tray_key(self):
        return 'tray'

    def record(self,key):
        assert self.context_menu is None and self.root.grab_current() is None
        self.actions.append(key)

    def set_scale(self,size):
        if size in range(50,201,25):
            self.companion.set_scale(size)
            self.cfg.scale=size

    def bring_settings(self): self.record('settings')
    def to_tray(self): self.record('tray')
    def open_site(self): self.record('site')
    def quit(self): self.record('quit')


def run():
    root = tk.Tk()
    root.withdraw()
    errors = []
    root.report_callback_exception = lambda t,e,tb: errors.append((t,e))
    owner = Owner(root)
    cat = owner.companion
    sw, sh = root.winfo_screenwidth(),root.winfo_screenheight()

    def pump():
        root.update()
        assert not errors, errors

    def opened():
        cat.canvas.event_generate('<ButtonPress-3>',x=54,y=40)
        pump()
        menu = owner.context_menu
        assert menu and menu.winfo_viewable() and root.grab_current() is menu.canvas
        return menu

    def closed():
        pump()
        assert owner.context_menu is None and root.grab_current() is None

    def key(menu,name):
        menu.canvas.event_generate('<KeyPress-'+name+'>')
        pump()

    def xtest():
        # This optional check must only inject input into an isolated xvfb-run.
        import os
        import ctypes as c
        if 'xvfb-run.' not in os.environ.get('XAUTHORITY',''):
            raise RuntimeError('Use xvfb-run for --xtest')
        x=c.CDLL('libX11.so.6')
        xt=c.CDLL('libXtst.so.6')
        x.XOpenDisplay.restype=c.c_void_p
        display=c.c_void_p(x.XOpenDisplay(None))
        assert display
        def send(fn,*args):
            fn(display,*args,0)
            x.XSync(display,0)
            pump()
        def click(px,py,button):
            send(xt.XTestFakeMotionEvent,-1,px,py)
            for down in (1,0):
                send(xt.XTestFakeButtonEvent,button,down)
        def press(code):
            for down in (1,0):
                send(xt.XTestFakeKeyEvent,code,down)
        def launch():
            click(cat.win.winfo_rootx()+55,cat.win.winfo_rooty()+91,3)
            assert owner.context_menu
            return owner.context_menu
        try:
            launch()
            press(116)  # Down
            press(36)   # Return
            closed()
            assert owner.actions[-1]=='settings'
            launch()
            press(9)    # Escape
            closed()
            launch()
            click(sw-10,sh-10,1)
            closed()
            menu=launch()
            click(menu.winfo_rootx()+50,menu.winfo_rooty()+sum(menu.bounds[2])//2,1)
            closed()
            assert owner.actions[-1]=='tray'
            print('XTest right click, keyboard, outside click and menu selection passed')
        finally:
            x.XCloseDisplay(display)

    def preview(folder):
        from PIL import ImageGrab
        root.overrideredirect(True)
        root.geometry(f'{sw}x{sh}+0+0')
        root.configure(bg='#e4efe9')
        root.deiconify()
        pump()
        cat.set_scale(125)
        pump()
        cat.move(136,140)
        pump()
        assert (cat.win.winfo_rootx(),cat.win.winfo_rooty())==(cat.x,cat.y)
        cat.win.lift()
        pump()
        for lang in ('zh','en'):
            owner.cfg.lang = lang
            owner.menu(SimpleNamespace(y_root=cat.y+cat.height//2))
            pump()
            menu = owner.context_menu
            menu.canvas.event_generate('<Motion>',x=50,y=22)
            pump()
            right = menu.winfo_rootx()+menu.width+34
            top = min(cat.y,menu.winfo_rooty())-28
            bottom = max(cat.y+cat.height,menu.winfo_rooty()+menu.height)+28
            ImageGrab.grab(bbox=(cat.win.winfo_rootx()-34,top,right,bottom)).save(folder/f'menu-{lang}.png')
            popup.close(owner)
            closed()

    try:
        pump()
        for percent in (50,200):
            cat.set_scale(percent)
            for lang in strings.LANGS:
                owner.cfg.lang = lang
                for x,y in [(0,0),(sw,0),(0,sh),(sw,sh),((sw-cat.width)//2,(sh-cat.height)//2)]:
                    cat.move(x,y)
                    pump()
                    menu = opened()
                    assert [k for k,_ in menu.items]==['settings','size','tray','site','quit']
                    mx,my = menu.winfo_rootx(),menu.winfo_rooty()
                    assert 0<=mx<=sw-menu.width and 0<=my<=sh-menu.height,(lang,mx,my,menu.width,menu.height)
                    assert (mx+menu.width<=cat.x or cat.x+cat.width<=mx or
                            my+menu.height<=cat.y or cat.y+cat.height<=my),(lang,mx,my,cat.x,cat.y)
                    for label,(start,end) in zip(menu.labels,menu.bounds):
                        a,b,c,d = menu.canvas.bbox(label)
                        assert 0<a<c<menu.width and start<=b<d<=end,(lang,a,b,c,d)
                    popup.close(owner)
                    closed()
        print('9 languages, two scales, four corners and center passed')
        cat.set_scale(100)
        cat.move(20,20)
        owner.cfg.lang='zh'
        menu=opened()
        key(menu,'Down')
        assert menu.active==0,(menu.active,root.focus_get())
        key(menu,'Up')
        assert menu.active==4
        key(menu,'Home')
        key(menu,'Tab')
        assert menu.active==1
        key(menu,'Right')
        assert cat.scale==125 and owner.context_menu is menu
        key(menu,'Left')
        assert cat.scale==100
        def size_click(x):
            y=sum(menu.bounds[1])//2
            for event in ('<ButtonPress-1>','<ButtonRelease-1>'):
                menu.canvas.event_generate(event,x=x,y=y)
            pump()
            assert owner.context_menu is menu and not owner.actions
        # A transient native focus change during resizing must not close the menu.
        menu.size_focus=menu.after(1000,menu.finish_size)
        menu.focus_out(SimpleNamespace(widget=menu.canvas))
        pump()
        assert owner.context_menu is menu
        menu.after_cancel(menu.size_focus)
        menu.finish_size()
        assert owner.context_menu is menu and menu.size_focus is None
        for _ in range(6):size_click(menu.width-29)
        assert cat.scale==200
        for _ in range(8):size_click(menu.width-105)
        assert cat.scale==50
        size_click(menu.width-67)
        assert cat.scale==100
        key(menu,'Tab')
        key(menu,'Return')
        closed()
        assert owner.actions==['tray']
        for index,action in enumerate(('settings','size','tray','site','quit')):
            if action=='size':continue
            menu=opened()
            y=sum(menu.bounds[index])//2
            for ev in ('<Motion>','<ButtonPress-1>','<ButtonRelease-1>'):
                menu.canvas.event_generate(ev,x=50,y=y)
            closed()
            assert owner.actions[-1]==action
        assert len(owner.actions)==5
        key(opened(),'Escape')
        closed()
        menu=opened()
        menu.canvas.event_generate('<ButtonPress-1>',x=-6,y=15)
        closed()
        assert len(owner.actions)==5
        with patch.object(owner,'tray_key',return_value='macTray'):
            menu=opened()
            assert menu.items[2][0]=='macTray'
        owner.menu(SimpleNamespace(y_root=74))
        pump()
        replacement=owner.context_menu
        assert not menu.winfo_exists()
        replacement.destroy()
        closed()
        with patch.object(tk.Canvas,'grab_set_global',side_effect=tk.TclError('busy')):
            owner.menu(SimpleNamespace(y_root=0))
        closed()
        owner.cfg.welcome=False
        menu=opened()
        assert [k for k,_ in menu.items]==['size','quit']
        key(menu,'End')
        key(menu,'space')
        closed()
        assert owner.actions[-1]=='quit' and len(owner.actions)==6
        owner.cfg.welcome=True
        print('Esc, outside dismissal, keyboard, menu actions and grab cleanup passed')
        if '--xtest' in sys.argv:xtest()
        if '--preview' in sys.argv:
            preview(Path(sys.argv[sys.argv.index('--preview')+1]))
    finally:
        popup.close(owner)
        cat.close()
        root.destroy()


if __name__=='__main__':
    run()
