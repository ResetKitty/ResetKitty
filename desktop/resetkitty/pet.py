"""Floating animated tabby. Sprites are rendered offline from the site's original SVG."""
import ctypes as c
import json
import math
from pathlib import Path
import time
import tkinter as tk

WIDTH, HEIGHT = 120, 102
CAT_HEIGHT, ROW_HEIGHT = 76, 26
KEY = '#ff00f7'
MUTED_BAR = "#a9acae"
CHARGE_MS = 100
CHARGE_STILL = 21  # Landed, holding a full battery.

# One cell is two source pixels. The cuff joins the orange foreleg below.
_PAW = (
    '    ####    ',
    '  ##wwww##  ',
    ' #wwppwwww# ',
    '#wwwppwwppw#',
    '#wppwwwwppw#',
    '#wppwppwwww#',
    '#wwwppppwww#',
    '#wwppppppww#',
    ' #wppwwppw# ',
    ' #wwwwwwww# ',
    '  #wwwwww#  ',
    '   #oooo#   ',
)
_INK = {'#':'#492f23', 'o':'#faa853', 'd':'#d97832',
        'w':'#fff1cf', 'p':'#ef796a', '*':'#f4ab36'}


def _reach_frame(body, x, y, amount, happy, mirror):
    """Draw the arm in left-paw coordinates, then reflect the whole pose."""
    image = body.copy()
    # Quadratic curve from shoulder to wrist. The elbow trails the paw.
    elbow_x = min(42, x+3)
    elbow_y = min(62, 54+(y-40)*.24)
    arm = []
    for step in range(22):
        t = step/21
        u = 1-t
        arm.append((round((46*u*u + 2*t*u*elbow_x + x*t*t)/2)*2,
                    round((52*u*u + 2*t*u*elbow_y + y*t*t)/2)*2))
    for radius, color in ((7, '#'), (4, 'o')):
        for i, (cx,cy) in enumerate(arm):
            ink = 'd' if color=='o' and 8<=i<=11 else color
            image.put(_INK[ink], to=(cx-radius,cy-radius,cx+radius,cy+radius))
    # The paw opens as the cat reaches out. Keep the pads legible at 50%.
    edge = [round((i-6)*(1.35+.65*amount)) for i in range(13)]
    for j,row in enumerate(_PAW):
        for i, color in enumerate(row):
            if color!=' ':
                image.put(_INK[color],to=(x+edge[i],y+edge[j],x+edge[i+1],y+edge[j+1]))
    if happy:
        if x>=35:
            glints=((x-21,y-13,5),(x-13,y-21,3))
        elif y<21:
            glints=((x+6,y+17,4),(x-10,y+16,3))
        else:
            glints=((x-12,y-16,5),(x+1,y-19,3))
        for px, py, radius in glints:
            if px<radius or py<radius:continue
            image.put(_INK['*'],to=(px-radius,py-1,px+radius,py+2))
            image.put(_INK['*'],to=(px-1,py-radius,px+2,py+radius))
    return image.subsample(-1,1) if mirror else image


class Rect(c.Structure):
    _fields_ = [('x',c.c_short),('y',c.c_short),('w',c.c_ushort),('h',c.c_ushort)]


class Shape:
    """Clip both drawing and input to the non-transparent sprite pixels on X11."""
    def __init__(self, window):
        x = self.x = c.CDLL('libX11.so.6')
        ext = self.ext = c.CDLL('libXext.so.6')
        ptr, wid = c.c_void_p, c.c_ulong
        x.XOpenDisplay.argtypes = [c.c_char_p]
        x.XOpenDisplay.restype = ptr
        x.XCloseDisplay.argtypes = x.XFlush.argtypes = [ptr]
        x.XFree.argtypes = [ptr]
        x.XQueryTree.argtypes = [ptr, wid, c.POINTER(wid), c.POINTER(wid), c.POINTER(c.POINTER(wid)), c.POINTER(c.c_uint)]
        ext.XShapeQueryExtension.argtypes = [ptr, c.POINTER(c.c_int),c.POINTER(c.c_int)]
        ext.XShapeCombineRectangles.argtypes = [ptr,wid,c.c_int,c.c_int,c.c_int,c.POINTER(Rect),c.c_int,c.c_int,c.c_int]
        self.d = x.XOpenDisplay(None)
        if not self.d:
            raise OSError('No display')
        if not ext.XShapeQueryExtension(self.d,c.byref(c.c_int()),c.byref(c.c_int())):
            self.close()
            raise OSError('No Shape extension')
        window.update_idletasks()
        root, parent, children, count = wid(),wid(),c.POINTER(wid)(),c.c_uint()
        inner = window.winfo_id()
        ok = x.XQueryTree(self.d,inner,c.byref(root),c.byref(parent),c.byref(children),c.byref(count))
        if children:
            x.XFree(children)
        self.target = parent.value if ok and parent.value not in (0,root.value) else inner
        self.cache = {}

    def prepare(self, frame, source, badges):
        # Read the 120×76 source once, not every enlarged pixel. Nearest-neighbor
        # sampling maps both edges of each opaque run to ceil(edge * scale).
        w, off = source.width(), frame.width()
        edge = [(i*off+w-1)//w for i in range(w+1)]
        rects = []
        for y in range(source.height()):
            if edge[y]==edge[y+1]:
                continue
            start = None
            for x in range(w+1):
                if x<w and not source.transparency_get(x,y):
                    if start is None:
                        start=x
                elif start is not None:
                    if edge[x]>edge[start]:
                        rects.append((edge[start],edge[y],edge[x]-edge[start],edge[y+1]-edge[y]))
                    start=None
        # Each prefix is the complete shape for 0, 1, or 2 visible pills.
        counts = [len(rects)]
        for badge in badges:
            rects.extend(badge)
            counts.append(len(rects))
        self.cache[frame] = (Rect*len(rects))(*(Rect(*r) for r in rects)),counts

    def clip(self, frame, count):
        mask,counts=self.cache[frame]
        self.ext.XShapeCombineRectangles(self.d,self.target,0,0,0,mask,counts[count],0,0)
        self.x.XFlush(self.d)

    def close(self):
        if self.d:
            self.x.XCloseDisplay(self.d)
            self.d=None


class Pet:
    def __init__(self,owner):
        self.owner = owner
        self.cfg = owner.cfg
        self.win = tk.Toplevel(owner.root)
        w=self.win
        w.withdraw()
        w.title('ResetKitty')
        w.overrideredirect(True)
        w.attributes('-topmost',True)
        system=w.tk.call('tk','windowingsystem')
        bg=KEY if system=='win32' else '#fffefa'
        if system=='win32':
            w.attributes('-transparentcolor',KEY)
        elif system=='aqua':
            w.attributes('-transparent',True)
            bg='systemTransparent'
        w.config(bg=bg)
        self.canvas = cv = tk.Canvas(w,width=WIDTH,height=HEIGHT,bg=bg,
                                      highlightthickness=0,bd=0,cursor='hand2')
        cv.pack()
        self.top=cv.create_image(0,0,anchor='nw')
        self.badges=[]
        for i in range(2):
            tag=f'badge{i}'
            cv.create_polygon(0,0,0,0,0,0,fill='#372c27',outline='#372c27',width=1,tags=(tag,'pill'+str(i)))
            label=cv.create_text(0,0,anchor='w',fill='#fff9ec',tags=tag)
            track=cv.create_rectangle(0,0,0,0,fill='#655650',outline='',tags=tag)
            bar=cv.create_rectangle(0,0,0,0,outline='',fill='#86ddb4',tags=tag)
            self.badges.append((tag,label,bar,track))
        _,self.label,self.bar,self.track=self.badges[0]
        get_rows=getattr(owner,'badge_rows',None)
        self.row_count=min(2,len(tuple(get_rows()))) if get_rows else 1
        self.layout(getattr(self.cfg, 'scale', 100))
        self.x,self.y=self.cfg.position or (w.winfo_screenwidth()-self.width-55,w.winfo_screenheight()-self.height-95)
        self.move(self.x,self.y)
        self.images={}
        self.src=json.loads(Path(__file__).with_name('sprites.json').read_text(encoding='ascii'))
        self.mode=''
        self.index=0
        self.drag=None
        self.shape=None
        self.current=None
        self._paw_timer=None
        self._charge_start=None
        self._bodies={}
        cv.bind('<ButtonPress-1>',self.down)
        cv.bind('<B1-Motion>',self.motion)
        cv.bind('<ButtonRelease-1>',self.up)
        cv.bind('<Button-3>',owner.menu)
        cv.bind('<Button-4>',lambda e:owner.wheel_size(1))
        cv.bind('<Button-5>',lambda e:owner.wheel_size(-1))
        cv.bind('<MouseWheel>',lambda e:owner.wheel_size(1 if e.delta>0 else -1))
        w.bind('<Unmap>',self._unmap)
        if system=='aqua':
            cv.bind('<Button-2>',owner.menu)
            cv.bind('<Control-Button-1>',owner.menu)
        w.deiconify()
        w.update_idletasks()
        if system=='x11':
            try:
                self.shape=Shape(w)
            except (AttributeError,OSError,tk.TclError):
                pass
        self.animate()

    def layout(self, percent):
        self.scale = percent if type(percent) is int and percent in range(50,201,25) else 100
        s = self.scale/100
        self.width=round(WIDTH*s)
        self.height=round((CAT_HEIGHT+ROW_HEIGHT*self.row_count)*s)
        cv = self.canvas
        cv.configure(width=self.width,height=self.height)
        self.rows = None
        self.badge_masks = []
        self.gauges = []
        for i,(_,label,_,track) in enumerate(self.badges):
            # Derive each pill and its click-through mask from the same rounded ends.
            cy, radius = round((88+ROW_HEIGHT*i)*s),round(12*s)
            mask=[]
            for y in range(cy-radius,cy+radius):
                inset=round(4*s+radius-math.sqrt(radius**2-(y+.5-cy)**2))
                mask.append((inset,y,self.width-2*inset,1))
            self.badge_masks.append(mask)
            points = [(x,y) for x,y,_,_ in mask]+[(x+w,y) for x,y,w,_ in reversed(mask)]
            cv.coords('pill'+str(i), *(n for pair in points for n in pair))
            text_x=round((10 if s<1 else 12)*s)
            cv.coords(label,text_x,cy)
            cv.itemconfigure(label,font=('Arial',-max(9 if s==.5 else 10,round(12*s)),'bold'))
            start = 44 if s==.5 else round((80 if s<1 else 74)*s)
            end = self.width-text_x-1
            half = max(1,round(3*s))
            self.gauges.append((start,cy-half,end,cy+half))
            cv.coords(track,*self.gauges[-1])
        self.gauge=self.gauges[0]

    def refresh_badges(self, status=None):
        get_rows=getattr(self.owner,'badge_rows',None)
        rows=tuple(get_rows())[:2] if get_rows else ((status or self.owner.status())[1:],)
        if self.rows==rows:
            return
        self.rows=rows
        cv=self.canvas
        for i,(tag,label,bar,_) in enumerate(self.badges):
            if i>=len(rows):
                cv.itemconfigure(tag,state='hidden')
                continue
            text,remaining,color=rows[i]
            x,y,end,bottom=self.gauges[i]
            cv.itemconfigure(tag,state='normal')
            muted=color==MUTED_BAR
            bg='#52565a' if muted else '#372c27'
            cv.itemconfigure('pill'+str(i),fill=bg,outline=bg)
            cv.itemconfigure(label,fill='#ededed' if muted else '#fff9ec')
            cv.itemconfigure(self.badges[i][3],fill='#747679' if muted else '#655650')
            cv.itemconfigure(label,text=' '.join(text.split()) if self.scale<100 else text)
            if cv.bbox(label)[2]>x-1:
                cv.itemconfigure(label,text=f'{remaining}%' if remaining is not None else '—')
            fill=round((end-x)*max(0,min(100,remaining or 0))/100)
            cv.coords(bar,x,y,x+fill,bottom)
            cv.itemconfigure(bar,fill=color,state='normal' if remaining else 'hidden')
        if len(rows)!=self.row_count:
            self.row_count=len(rows)
            old=self.height
            self.height=round((CAT_HEIGHT+ROW_HEIGHT*self.row_count)*self.scale/100)
            cv.configure(height=self.height)
            # Changing rows leaves the cat in place, except at the screen edge.
            x,y=self.anchor
            self.move(x-self.width//2,y-old)
            self.anchor=x,y+self.height-old
            if self.shape and self.current:
                self.shape.clip(self.current,self.row_count)

    def set_scale(self, percent):
        if percent == self.scale:
            return
        # Preserve the original anchor across temporary screen-edge clamps.
        anchor = self.anchor
        self.layout(percent)
        self.move(anchor[0]-self.width//2,anchor[1]-self.height)
        self.anchor = anchor
        self.drag = None
        self.reset_frames()
        self.paint()

    def move(self,x,y):
        self.x=max(0,min(x,self.win.winfo_screenwidth()-self.width))
        self.y=max(0,min(y,self.win.winfo_screenheight()-self.height))
        self.anchor = self.x+self.width//2,self.y+self.height
        self.win.geometry(f'{self.width}x{self.height}+{self.x}+{self.y}')

    def down(self,event):
        self.stop_charge()
        self.drag=event.x_root,event.y_root,self.x,self.y,False

    def motion(self,event):
        if not self.drag:
            return
        a,b,x,y,moved=self.drag
        dx,dy=event.x_root-a,event.y_root-b
        if moved or abs(dx)+abs(dy)>4:
            if not moved and self._paw_timer:
                self._stop_reach()
                self.paint()
            self.drag=a,b,x,y,True
            self.move(x+dx,y+dy)

    def up(self,event):
        if not self.drag:
            return
        self.motion(event)
        moved=self.drag[-1]
        self.drag=None
        if moved:
            # A drag is permanent even if the size preview is cancelled.
            # Store its anchor in the saved size's coordinate system.
            s=self.cfg.scale/100
            w=round(WIDTH*s)
            h=round((CAT_HEIGHT+ROW_HEIGHT*self.row_count)*s)
            self.cfg.position=[max(0,min(self.anchor[0]-w//2,self.win.winfo_screenwidth()-w)),
                               max(0,min(self.anchor[1]-h,self.win.winfo_screenheight()-h))]
            self.owner.save()
        else:
            self.reach(event.x_root,event.y_root)

    def _body(self, happy):
        if happy not in self._bodies:
            # Keep the waving sprite's planted feet, torso and tail. Leave the
            # waving arm out so the moving paw can occupy its entire arc.
            body=tk.PhotoImage(master=self.win,width=WIDTH,height=CAT_HEIGHT)
            wave=tk.PhotoImage(master=self.win,data=self.src['wave'][0],format='png')
            for x,y,bottom in ((35,8,41),(41,41,58),(38,58,68)):
                body.tk.call(body,'copy',wave,'-from',x,y,107,bottom,'-to',x,y)
            if not happy:
                eyes=tk.PhotoImage(master=self.win,data=self.src['excited'][0],format='png')
                body.tk.call(body,'copy',eyes,'-from',39,24,81,37,'-to',39,24)
            self._bodies[happy]=body
        return self._bodies[happy]

    def _stop_reach(self):
        if self._paw_timer is not None:
            self.win.after_cancel(self._paw_timer)
            self._paw_timer=None
            if self.shape:self.shape.cache.pop(self.current,None)
            self.current=None

    def _unmap(self,event):
        self._stop_reach()
        self.stop_charge()

    def stop_charge(self):
        self._charge_start=None

    def charge(self):
        """Play once, never queue behind a user's gesture or a hidden pet."""
        if self.owner.tray is not None or self.drag or self._paw_timer is not None:
            return
        self._charge_start=time.monotonic()
        self.paint()

    def reach(self,x_root,y_root):
        """Bat once at the pointer, without moving the window or the pointer."""
        self.stop_charge()
        self._stop_reach()
        if self.owner.tray is not None:return
        mirror=x_root>=self.x+self.width/2
        scale=self.scale/100
        start=time.monotonic()
        motion=self.cfg.motion
        target=[46,52]
        previous=None

        def step():
            nonlocal previous
            elapsed=time.monotonic()-start
            if self.owner.tray is not None or elapsed>=.74 or (not motion and self._paw_timer):
                self._stop_reach()
                self.paint()
                return
            # Follow only for the short catch, then relax with the last aim.
            if elapsed<.46:
                px,py=(x_root,y_root) if elapsed<.065 else self.win.winfo_pointerxy()
                px,py=(px-self.x)/scale,(py-self.y)/scale
                if mirror:px=WIDTH-px
                # Keep the eyes visible and the paw above the quota rows.
                ty=max(14,min(60,py-5))
                tx=max(14,min(26+.8*max(0,ty-34),px))
                gain=1 if elapsed<.065 else .42
                target[0]+=(tx-target[0])*gain
                target[1]+=(ty-target[1])*gain
            amount=1.0
            if motion:
                progress=min(1,elapsed/.20,(.74-elapsed)/.25)
                amount=progress*progress*(3-2*progress)
            arc=math.sin(math.pi*amount)
            x=round(46+(target[0]-46)*amount-4*arc)
            y=round(52+(target[1]-52)*amount-9*arc)
            happy=not motion or .16<=elapsed<.53
            pose=x,y,amount,happy
            if pose!=previous:
                source=_reach_frame(self._body(happy),x,y,amount,happy,mirror)
                if self.shape and previous is not None:
                    self.shape.cache.pop(self.current,None)
                self._display(self._scale_image(source))
                previous=pose
            self._paw_timer=self.win.after(32 if motion else 420,step)
        step()

    def reset_frames(self):
        self._stop_reach()
        self.current = None
        self.images.clear()
        if self.shape:
            self.shape.cache.clear()

    def _scale_image(self,source):
        # Reduce the ratio first. Tk scales with nearest-neighbor sampling.
        divisor=math.gcd(self.scale,100)
        up,down=self.scale//divisor,100//divisor
        frame=source.zoom(up) if up!=1 else source
        if down!=1:
            frame=frame.subsample(down)
        if self.shape:
            self.shape.prepare(frame,source,self.badge_masks)
        return frame

    def _display(self,frame):
        if frame!=self.current:
            self.canvas.itemconfigure(self.top,image=frame)
            if self.shape:
                self.shape.clip(frame,self.row_count)
            self.current=frame

    def paint(self):
        status=self.owner.status()
        self.refresh_badges(status)
        if self._paw_timer is not None:return
        mood=status[0]
        # Elapsed time avoids looping or restarting on window resizes.
        if self._charge_start is not None:
            elapsed=time.monotonic()-self._charge_start
            frame=int(elapsed*1000/CHARGE_MS)
            if frame>=len(self.src['charge']):
                self.stop_charge()
            else:
                mood='charge'
        if mood!=self.mode:
            self.reset_frames()
            self.index,self.mode=0,mood
        frames=self.src[mood]
        if mood=='charge':
            key=frames[frame if self.cfg.motion else CHARGE_STILL]
        else:
            key=frames[self.index%len(frames)] if self.cfg.motion else frames[0]
        if key not in self.images:
            source=tk.PhotoImage(master=self.win,data=key,format='png')
            self.images[key]=self._scale_image(source)
        self._display(self.images[key])

    def animate(self):
        if self.owner.tray is not None:
            self.win.after(600,self.animate)
            return
        self.paint()
        self.index+=1
        interval=CHARGE_MS if self.mode=='charge' else 125
        self.win.after(interval if self.cfg.motion else 600,self.animate)

    def close(self):
        self._stop_reach()
        if self.shape:
            self.shape.close()
        self.win.destroy()


def cloud_width(screen, panel):
    # Reserve the same strip when laying out the panel and the notification.
    # Allow for the vertical scrollbar appearing after the first quota read.
    return min(378,max(240,screen-max(460,panel)-32))


def cloud(owner, title, body, on_close):
    """A non-modal thought bubble. Window owns dismissal and the notification queue."""
    from tkinter import font

    cat = owner.companion
    pop = tk.Toplevel(owner.root)
    pop.withdraw()
    pop.title('ResetKitty')
    pop.overrideredirect(True)
    pop.attributes('-topmost', True)
    system = pop.tk.call('tk', 'windowingsystem')
    bg, paper, edge = '#fffdf5', '#fffdf5', '#c59669'
    recovered=hasattr(getattr(owner,'cfg',None),'t') and title==owner.cfg.t('resume5Title')
    if recovered:
        paper,edge='#e8faee','#21835e'
    if system == 'win32':
        pop.attributes('-transparentcolor', KEY)
        bg = KEY
    elif system == 'aqua':
        pop.attributes('-transparent', True)
        bg = 'systemTransparent'
    pop.configure(bg=bg)
    cv = tk.Canvas(pop, bg=bg, highlightthickness=0, bd=0)
    cv.pack()
    sw, sh = pop.winfo_screenwidth(), pop.winfo_screenheight()
    family = {'win32': 'Segoe UI', 'aqua': 'Helvetica Neue'}.get(system, 'Noto Sans CJK SC')
    if system == 'x11' and family not in font.families(pop):
        # X core fonts in some non-Xft Tk builds cannot resolve CJK family names.
        family = 'Helvetica'
    heading = font.Font(root=pop, family=family, size=-15, weight='bold')
    detail = font.Font(root=pop, family=family, size=-14)
    # Keep named fonts alive for as long as their canvas items exist.
    cv.fonts = (heading, detail)
    limit = min(cloud_width(sw,owner.root.winfo_reqwidth())-98, max(96, sw-110))
    longest_line = max((detail.measure(line) for line in body.splitlines()), default=0)
    text_width = min(limit, max(142, heading.measure(title)+5, longest_line+5))
    width = min(sw, text_width+98)
    # Keep both quota changes (or the date and its qualifier) on intact lines.
    if '\n' not in body and detail.measure(body)>text_width and '·' in body:
        part1, _, part2 = body.rpartition('·')
        body = part1.rstrip()+'\n'+part2.lstrip()
    center = width//2
    for value, face, color in ((title, heading, '#116744' if recovered else '#4e3021'), (body, detail, '#655042')):
        y = cv.bbox('words')[3]+3 if cv.bbox('words') else 0
        cv.create_text(center, y, text=value, anchor='n', justify='center', font=face,
                       width=text_width, fill=color, tags='words')
    height = cv.bbox('words')[3]+60
    tail = 34
    cv.configure(width=width, height=height+tail)
    cv.move('words', 0, 33)
    # The upper and lower envelopes of overlapping puffs form a single silhouette.
    # The same columns drive the X11 mask, so its corners are click-through.
    def profile(x):
        radius = min(42, width*.14)
        margin = min(x, width-1-x)
        end = math.sqrt(max(0, 1-max(0, 1-(margin-2)/radius)**2))
        top = height*.49-(height*.49-24)*end
        low = height*.51+(height*.49-23)*end
        for mid, span, peak, rise in ((.22,.145,10,34),(.46,.17,2,40),(.72,.17,10,37)):
            f = (x/width-mid)/span
            if abs(f)<1:
                top = min(top, peak+rise*(1-math.sqrt(1-f*f)))
        for mid, span, depth in ((.185,.125,9),(.39,.14,5),(.605,.14,9),(.80,.12,5)):
            f = (x/width-mid)/span
            if abs(f)<1:
                low = max(low, height-depth-29*(1-math.sqrt(1-f*f)))
        return round(top), round(low)

    spans = [(x, *profile(x)) for x in range(2, width-2)]
    outline = [(x, a) for x,a,b in spans] + [(x, b) for x,a,b in reversed(spans)]
    cv.create_polygon(outline, fill=paper, outline=edge, width=2, joinstyle='round', tags='puff')
    cv.tag_lower('puff')
    # A paw at the same level as the dismiss button balances the heading.
    cx, cy = width-33, 46
    for dx,dy,r in ((0,3,5),(-7,0,2),(-3,-5,2),(3,-5,2),(7,0,2)):
        px, py = 33+dx, cy+dy
        cv.create_oval(px-r,py-r,px+r,py+r,fill='#21835e' if recovered else '#e6a365',outline='')
    cv.create_oval(cx-10, cy-10, cx+10, cy+10, fill='#f8ebdc', outline='', tags='close')
    for sign in (-1,1):
        cv.create_line(cx-3, cy-3*sign, cx+3, cy+3*sign, width=2, capstyle='round',
                       fill='#8c6044', tags='close')
    cv.addtag_all('bubble')
    shape = None
    previous = None

    def follow(event=None, force=False):
        nonlocal previous
        x = max(0, min(cat.x+cat.width//2-width//2, sw-width))
        if owner.tray is not None:
            pop.geometry(f'{width}x{height+tail}+{max(0,sw-width-18)}+{max(0,sh-height-tail-62)}')
            above=True
        else:
            above = cat.y >= height+tail or cat.y > sh-cat.y-cat.height
        y = cat.y-height-tail if above else cat.y+cat.height
        y = max(0, min(y, sh-height-tail))
        if owner.tray is None:pop.geometry(f'{width}x{height+tail}+{x}+{y}')
        tip = max(20, min(width-20, cat.x+cat.width//2-x))
        if previous == (above,tip) and not force:
            return
        offset = 0 if above else tail
        old_offset = tail if previous and not previous[0] else 0
        cv.move('bubble', 0, offset-old_offset)
        previous = (above,tip)
        cv.delete('dots')
        columns = [(i,a+offset-1,1,b-a+3) for i,a,b in spans]
        direction = -1 if tip>width//2 else 1
        for dx,dy,r in (() if owner.tray is not None else ((13,9,8),(2,25,5))):
            px = tip+direction*dx
            py = height+dy if above else tail-dy
            cv.create_oval(px-r,py-r,px+r,py+r,fill=paper,outline=edge,width=2,tags='dots')
            for i in range(-r,r+1):
                half = round(math.sqrt(r*r-i*i))+1
                columns.append((px+i,py-half,1,2*half+1))
        if shape:
            mask = (Rect*len(columns))(*(Rect(*col) for col in columns))
            shape.ext.XShapeCombineRectangles(shape.d,shape.target,0,0,0,mask,len(mask),0,0)
            shape.x.XFlush(shape.d)

    # Read-only except for the close button. A drag onto or off the × is not a click.
    pressed = False

    def over_close(event):
        return any('close' in cv.gettags(i)
                   for i in cv.find_overlapping(event.x, event.y, event.x, event.y))

    def press(event):
        nonlocal pressed
        pressed = over_close(event)

    def release(event):
        nonlocal pressed
        close = pressed and over_close(event)
        pressed = False
        if close:
            on_close()

    # Count only time spent away from the bubble, with no polling while paused.
    remaining = 12.0
    started = 0.0
    timer = None

    def pause(event):
        nonlocal remaining, timer
        if timer is not None:
            pop.after_cancel(timer)
            timer = None
            remaining = max(0, remaining - (time.monotonic() - started))

    def resume(event=None):
        nonlocal timer, started
        if timer is None:
            started = time.monotonic()
            timer = pop.after(max(1, math.ceil(1000 * remaining)), on_close)

    def cleanup(event):
        if event.widget is pop:
            if timer is not None:
                pop.after_cancel(timer)
            if cat.win.winfo_exists():
                cat.win.unbind('<Configure>', binding)
            if shape:
                shape.close()

    cv.tag_bind('close', '<Enter>', lambda _:cv.configure(cursor='hand2'))
    cv.tag_bind('close', '<Leave>', lambda _:cv.configure(cursor=''))
    cv.bind('<ButtonPress-1>', press)
    cv.bind('<ButtonRelease-1>', release)
    cv.bind('<Enter>', pause)
    cv.bind('<Leave>', resume)
    resume()
    follow()
    pop.deiconify()
    pop.update_idletasks()
    if system == 'x11':
        try:
            shape = Shape(pop)
            follow(force=True)
        except (AttributeError, OSError, tk.TclError):
            pass
    binding = cat.win.bind('<Configure>', follow, add='+')
    pop.bind('<Destroy>', cleanup)
    return pop
