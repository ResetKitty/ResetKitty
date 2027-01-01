"""The desktop cat's context menu. No native menu theme or external images."""
import math
import tkinter as tk
from tkinter import font

if __package__:
    from . import pet
else:
    import pet


PAPER, INK, LINE = '#fffdf8', '#372c27', '#e2d1bc'
GREEN, RUST = '#187351', '#a74525'
# Nine pixels wide at 2×. Each glyph uses a dark outline and a lighter fill.
_ICONS = {
    'settings': ('#995220', '#ffb45d', (
        '..###....', '###o#####', '..###....', '.........', '.....###.',
        '######o##', '.....###.')),
    'size': ('#995220', '#ffc880', (
        '......###','.......o#','......#.#','.....#...','....#....',
        '...#.....','#.#......','#o.......','###......')),
    'tray': (GREEN, '#8dd6a5', (
        '....#....', '....#....', '....#....', '..#.#.#..', '...###...',
        '#...#...#', '#.......#', '#ooooooo#', '#########')),
    'site': ('#316c64', '#a6dfbe', (
        '...###...', '.##o#o##.', '.#o#o#o#.', '#oo#o#oo#', '#########',
        '#oo#o#oo#', '.#o#o#o#.', '.##o#o##.', '...###...')),
    'quit': (RUST, '#e8834a', (
        '....o....', '..#...#..', '.#..o..#.', '#...o...#', '#...o...#',
        '#.......#', '.#.....#.', '..#...#..', '...###...')),
}


def _rounded(cv, x, y, right, bottom, r, **kw):
    return cv.create_polygon(x+r,y, right-r,y, right,y, right,y+r,
                             right,bottom-r, right,bottom, right-r,bottom,
                             x+r,bottom, x,bottom, x,bottom-r, x,y+r, x,y,
                             smooth=True, splinesteps=12, **kw)


def _icon(cv, name, x, y):
    outline, accent, pixels = _ICONS[name]
    for row, line in enumerate(pixels):
        top = y-len(pixels)+row*2
        for col, pixel in enumerate(line):
            if pixel != '.':
                left = x-9+col*2
                cv.create_rectangle(left,top,left+2,top+2,outline='',
                                    fill=outline if pixel=='#' else accent)


def close(owner):
    menu = getattr(owner, 'context_menu', None)
    if menu is not None:
        menu.dismiss()


def show(owner, event):
    close(owner)
    # Do not steal a modal dialog's grab, even if called programmatically.
    if owner.root.grab_current() is not None:
        return 'break'
    menu = _Menu(owner)
    owner.context_menu = menu
    try:
        menu.open(event)
    except tk.TclError:
        # Some window managers deny a grab while switching desktops.
        menu.dismiss()
    except Exception:
        menu.dismiss()
        raise
    return 'break'


class _Menu(tk.Toplevel):
    def __init__(self, owner):
        super().__init__(owner.root)
        self.withdraw()
        self.owner = owner
        self.previous = owner.root.focus_get()
        self.active = self.pressed = self.shape = None
        self.size_focus = None
        self.items = []
        if owner.cfg.welcome:
            self.items.extend([('settings',owner.bring_settings),
                               (owner.tray_key(),owner.to_tray),
                               ('site',owner.open_site)])
        self.size_index = 1 if owner.cfg.welcome else 0
        self.items.insert(self.size_index, ('size',None))
        self.items.append(('quit',owner.quit))
        self.overrideredirect(True)
        self.attributes('-topmost',True)
        system = self.tk.call('tk','windowingsystem')
        bg = PAPER
        if system == 'win32':
            self.attributes('-transparentcolor',pet.KEY)
            bg = pet.KEY
        elif system == 'aqua':
            self.attributes('-transparent',True)
            bg = 'systemTransparent'
        self.configure(bg=bg)
        self.canvas = tk.Canvas(self,bg=bg,bd=0,highlightthickness=0,takefocus=True)
        self.canvas.pack()
        family = {'win32':'Segoe UI', 'aqua':'Helvetica Neue'}.get(system,'Noto Sans CJK SC')
        self.face = font.Font(root=self,family=family,size=-14)
        self.bind('<Destroy>',self.cleanup)
        self.bind('<Unmap>',self.unmapped)
        self.bind('<FocusOut>',self.focus_out)
        self.bind('<KeyPress>',self.key)
        self.bind('<Motion>',self.hover)
        self.bind('<Leave>',lambda _:self.select(None))
        self.bind('<ButtonPress>',self.press)
        self.bind('<ButtonRelease-1>',self.release)

    def open(self,event):
        cv, cfg = self.canvas, self.owner.cfg
        cat = self.owner.companion
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        left, right = cat.x, sw-cat.x-cat.width
        above, below = cat.y, sh-cat.y-cat.height
        rtl = cfg.lang=='ar'
        labels = [cfg.t(k).strip(' ↗') for k,_ in self.items]
        gap = 8
        self.size_font = font.Font(root=self,family=self.face.actual('family'),size=-13,weight='bold')
        natural = max(178 if len(labels)>1 else 120, max(map(self.face.measure,labels))+70)
        natural = max(natural, self.face.measure(labels[self.size_index])+182)
        width = min(natural,sw-2*gap)
        side = max(left,right)-2*gap
        if width>side>=165 and max(above,below)<175:
            width = side  # Wrap long translations on a short screen.
        self.bounds, self.labels = [], []
        self.size_x = 67 if rtl else width-67
        y = 7
        for i, ((key,_),text) in enumerate(zip(self.items,labels)):
            if key=='quit' and i:
                cv.create_line(16,y+4,width-16,y+4,fill='#ecdfcf')
                y += 9
            label = cv.create_text(width-46 if rtl else 46,0,anchor='e' if rtl else 'w',
                                   justify='right' if rtl else 'left',text=text,font=self.face,
                                   fill=RUST if key=='quit' else INK,width=max(42,width-(174 if key=='size' else 66)))
            box = cv.bbox(label)
            h = max(36,box[3]-box[1]+12)
            middle = y+h//2
            cv.move(label,0,middle)
            self.labels.append(label)
            self.bounds.append((y,y+h))
            _icon(cv, 'tray' if key=='macTray' else key, width-25 if rtl else 25, middle)
            if key=='size':
                self.size_y = middle
                self.draw_size()
            if key=='site':
                a = 22 if rtl else width-22
                cv.create_line(a-4,middle+4,a+4,middle-4,fill='#8c7969',width=1.5)
                cv.create_line(a-3,middle-4,a+4,middle-4,a+4,middle+3,fill='#8c7969',width=1.5)
            y += h
        self.width, self.height = width, y+7
        cv.configure(width=width,height=self.height)
        self.background = bg = _rounded(cv,1,1,width-2,self.height-2,14,fill=PAPER,outline=LINE)
        cv.tag_lower(bg)
        if side>=width:
            x = left-width-gap if left>right else cat.x+cat.width+gap
            y = event.y_root-self.height//2
        else:
            x = cat.x+(cat.width-width)//2
            y = above-self.height-gap if above>below else cat.y+cat.height+gap
        x = max(0,min(max(gap,x),sw-width-gap))
        y = max(0,min(max(gap,y),sh-self.height-gap))
        self.geometry(f'{width}x{self.height}+{x}+{y}')
        self.deiconify()
        self.lift()
        self.update_idletasks()
        if self.tk.call('tk','windowingsystem')=='x11':
            self.round_corners()
        cv.grab_set_global()
        cv.focus_set()
        # An override-redirect window is not focused by X11, even with a
        # keyboard grab. Only request focus for this explicit menu gesture.
        if self.focus_get() is None:
            cv.focus_force()
        self.after(60000,self.dismiss)  # Bound a grab if the desktop loses focus events.

    def draw_size(self):
        cv, value = self.canvas, self.owner.companion.scale
        cv.delete('scale')
        x,y = self.size_x, self.size_y
        for dx,sign,disabled in ((-38,'−',value<=50),(38,'+',value>=200)):
            _rounded(cv,x+dx-12,y-12,x+dx+12,y+12,6,fill='#f2eee6' if disabled else '#e1f1e8',
                     outline='',tags='scale')
            cv.create_text(x+dx,y-1,text=sign,fill='#bcb6ac' if disabled else GREEN,
                           font=self.face,tags='scale')
        cv.create_text(x,y,text=f'{value}%',fill=INK,font=self.size_font,tags='scale')

    def size_step(self,x):
        dx = x-self.size_x
        if abs(dx)>54:return None
        return -1 if dx < -23 else 1 if dx > 23 else 0

    def resize(self,step):
        if step is None:return
        percent = self.owner.companion.scale+step*25 if step else 100
        if 50<=percent<=200:
            # Tk on Windows can briefly move focus to the resizing cat. Retain
            # this explicit menu grab through the native window update only.
            if self.tk.call('tk','windowingsystem')=='win32':
                if self.size_focus is not None:self.after_cancel(self.size_focus)
                self.size_focus = self.after(70,self.finish_size)
            self.owner.set_scale(percent)
            self.draw_size()
            self.lift()

    def finish_size(self):
        self.size_focus = None
        if self.grab_current() is not self.canvas or self.focus_get() is self.canvas:return
        if self.winfo_containing(*self.winfo_pointerxy()) is self.canvas:
            self.canvas.focus_force()
        else:
            self.dismiss()

    def round_corners(self):
        try:
            self.shape = shape = pet.Shape(self)
        except (OSError,AttributeError,tk.TclError):
            return
        mask = (pet.Rect*self.height)()
        for y in range(self.height):
            d = max(0,12-min(y,self.height-1-y))
            inset = round(12-math.sqrt(144-d*d))
            mask[y] = pet.Rect(inset,y,self.width-2*inset,1)
        shape.ext.XShapeCombineRectangles(shape.d,shape.target,0,0,0,mask,len(mask),0,0)
        shape.x.XFlush(shape.d)

    def hit(self,event):
        if 0<=event.x<self.width:
            for i,(start,end) in enumerate(self.bounds):
                if start<=event.y<end:
                    return i
        return None

    def select(self,index):
        if index==self.active:
            return
        self.active = index
        cv = self.canvas
        cv.delete('hover')
        cv.configure(cursor='hand2' if index is not None else '')
        if index is not None:
            top,bottom = self.bounds[index]
            fill = '#fce7dc' if self.items[index][0]=='quit' else '#ffedcf'
            mark = _rounded(cv,7,top,self.width-7,bottom,8,fill=fill,outline='',tags='hover')
            cv.tag_lower(mark)
            cv.tag_lower(self.background)

    def hover(self,event):
        self.select(self.hit(event))

    def press(self,event):
        self.pressed = self.hit(event)
        if self.pressed==self.size_index:
            self.pressed_step = self.size_step(event.x)
        if event.num!=1 or self.pressed is None:
            self.dismiss()
        else:
            self.select(self.pressed)
        return 'break'

    def release(self,event):
        if self.pressed is not None and self.pressed==self.hit(event):
            if self.pressed==self.size_index:
                step = self.size_step(event.x)
                if step==self.pressed_step:self.resize(step)
                self.pressed = None
            else:
                self.invoke(self.pressed)
        else:
            self.dismiss()
        return 'break'

    def key(self,event):
        key = event.keysym
        n = len(self.items)
        if key in ('Escape','F10'):
            self.dismiss()
        elif self.active==self.size_index and key in ('Left','Right','minus','plus','equal'):
            self.resize(-1 if key in ('Left','minus') else 1)
        elif key in ('Return','KP_Enter','space'):
            if self.active is not None:
                self.invoke(self.active)
        elif key in ('Home','End'):
            self.select(0 if key=='Home' else n-1)
        elif key in ('Up','Down','Tab','ISO_Left_Tab'):
            back = key in ('Up','ISO_Left_Tab') or key=='Tab' and event.state&1
            i = self.active if self.active is not None else (0 if back else -1)
            self.select((i+(-1 if back else 1))%n)
        return 'break'

    def invoke(self,index):
        if index==self.size_index:
            self.resize(0)
            return
        command = self.items[index][1]
        self.dismiss()
        command()

    def focus_out(self,event):
        if event.widget is self.canvas and self.size_focus is None:
            self.after_idle(self.dismiss)

    def unmapped(self,event):
        if event.widget is self:
            self.dismiss()

    def cleanup(self,event):
        if event.widget is self:
            if self.owner.context_menu is self:
                self.owner.context_menu = None
            if self.shape:
                self.shape.close()

    def dismiss(self):
        if self.owner.context_menu is not self:
            return
        self.owner.context_menu = None
        try:
            if self.grab_current() is self.canvas:
                self.canvas.grab_release()
            if self.focus_get() is self.canvas and self.previous and self.previous.winfo_viewable():
                self.previous.focus_set()
        finally:
            self.destroy()
