"""ResetKitty desktop alerts. This process owns all personal state."""
from contextlib import contextmanager
from copy import copy
from collections import deque
import json
import math
import os
from pathlib import Path
import queue
import sys
import threading
import webbrowser
import tkinter as tk
from tkinter import font, messagebox, filedialog
import time

HERE = Path(__file__).resolve().parent
if __package__:
    from . import limits, monitor, startup, pet, strings, recycle, clocks
else:
    sys.path.insert(0, str(HERE))
    import limits, monitor, startup, pet, strings, recycle, clocks


VERSION='1.8.7'
FIVE, WEEK = 300, 10080
SIZES = tuple(range(50,201,25))
CLOCKS = clocks.KEYS
stamp_text = clocks.stamp_text


def threshold_number(value):
    text=value.strip()
    if text.isdecimal() and len(text)<=3:
        number=int(text)
        if 1<=number<=100:return number
    return None


def state_folder():
    if os.environ.get('RESETKITTY_HOME'):
        return Path(os.environ['RESETKITTY_HOME'])/'.resetkitty'
    if sys.platform == 'darwin' and HERE.parent.name == 'Resources' and HERE.parents[2].suffix == '.app':
        return Path.home() / 'Library' / 'Application Support' / 'ResetKitty'
    if not __package__:
        return HERE/'.resetkitty'
    if os.name == 'nt':
        return Path(os.getenv('LOCALAPPDATA', Path.home())) / 'ResetKitty'
    if sys.platform == 'darwin':
        return Path.home() / 'Library' / 'Application Support' / 'ResetKitty'
    return Path(os.getenv('XDG_STATE_HOME', Path.home()/'.local'/'state')) / 'resetkitty'


@contextmanager
def instance(home):
    """One UI and one polling loop per desktop user."""
    with (home/'instance.lock').open('a+b') as handle:
        try:
            if os.name == 'nt':
                import msvcrt
                if not handle.tell():
                    handle.write(b'0')
                    handle.flush()
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            (home/'raise').touch()
            yield False
        else:
            yield True


class Options:
    def __init__(self, home):
        self.home = home
        self.path = home / 'options.json'
        try:
            values = json.loads(self.path.read_text('utf8'))
            if not isinstance(values, dict):
                values = {}
        except (ValueError, OSError):
            values = {}
        for key,default in dict(personal=False,public=True,updates=True,
                                motion=True,welcome=False,warnings=True,tickets=True,resume5=False).items():
            setattr(self,key,values.get(key,default) is True)
        clock=values.get('clock')
        self.clock=clock if isinstance(clock,str) and clock in CLOCKS else 'local'
        oldlang='zh' if values.get('zh') else 'en' if 'zh' in values else strings.system_language()
        code=values.get('lang')
        self._lang=code if isinstance(code,str) and code in strings.LANGS else oldlang
        self.follow_language='lang' not in values and 'zh' not in values
        # Respect a 1.2.0 pin. Otherwise show both available windows.
        self.show5=values.get('show5',values.get('badge')!=WEEK) is True
        self.show7=values.get('show7',values.get('badge')!=FIVE) is True
        saved_scale=values.get('scale')
        self.scale=saved_scale if type(saved_scale) is int and saved_scale in SIZES else 100
        self.client=values.get('client') if isinstance(values.get('client'),str) else ''
        self.custom=values.get('custom') is True
        self.five=values.get('five',True) is True
        self.week=values.get('week',True) is True
        levels=values.get('levels')
        self.levels=tuple(levels) if monitor.valid_levels(levels) else (80,95)
        weekly=values.get('weekly')
        self.weekly=tuple(weekly) if monitor.valid_levels(weekly) else self.levels
        pos=values.get('position')
        self.position=pos if isinstance(pos,list) and len(pos)==2 and all(type(x) is int for x in pos) else []
        self.notified=values.get('notified','') if isinstance(values.get('notified'),str) else ''

    def save(self):
        settings = {key: getattr(self,key) for key in ('lang','show5','show7','scale','client','custom','five','week','weekly','personal','public','updates',
                    'motion','welcome','warnings','tickets','resume5','clock','levels','position','notified')}
        if self.follow_language:settings.pop('lang')
        self._replace(json.dumps(settings).encode('utf8'))

    def _replace(self,data):
        tmp = self.path.with_suffix('.tmp')
        try:out=tmp.open('xb')
        except FileExistsError:
            # An older build may have left a partial write. Leave that file alone.
            if tmp.is_symlink() or not tmp.is_file():raise
            from tempfile import NamedTemporaryFile
            out=NamedTemporaryFile(dir=self.home,delete=False)
            tmp=Path(out.name)
        try:
            with out:out.write(data)
            tmp.replace(self.path)
        except OSError:
            tmp.unlink(missing_ok=True)
            raise

    def commit(self,login):
        # Persist the draft before changing a login item or the running monitor.
        # Retain the exact previous bytes (including older versions' fields).
        if login is not None:
            if self.path.is_symlink():raise OSError('Linked settings file')
            try:previous=self.path.read_bytes()
            except FileNotFoundError:previous=None
        self.save()
        if login is not None:
            try:startup.change(login)
            except (ValueError,OSError):
                if previous is None:self.path.unlink(missing_ok=True)
                else:self._replace(previous)
                return False
        return True

    @property
    def lang(self):return self._lang

    @lang.setter
    def lang(self,code):
        self._lang=code
        self.follow_language=False

    @property
    def zh(self): return self.lang=='zh'

    @zh.setter
    def zh(self,value): self.lang='zh' if value else 'en'

    def raw(self,key):
        return strings.STRINGS[key][self.lang]

    def t(self,key):
        return strings.display(self.raw(key))

    def interval(self, minutes):
        if minutes in (FIVE,WEEK):return self.t('five' if minutes==FIVE else 'week')
        return f'{minutes//60}h' if minutes%60==0 else f'{minutes}m'

    def visible(self,minutes):
        return self.show5 if minutes==FIVE else self.show7 if minutes==WEEK else False

    def enabled(self, minutes):
        return self.week if minutes==WEEK else self.five if minutes==FIVE else False

    def rules(self, minutes):
        return self.weekly if minutes==WEEK else self.levels


def relative_time(cfg, seconds, *, future=False):
    # UTC differences are independent of time zones and daylight saving.
    if seconds <= 0 and future:return cfg.t('expired')
    if seconds < 60:return cfg.t('soon' if future else 'justNow')
    if seconds < 3600:unit,step='Minutes',60
    elif seconds < 86400:unit,step='Hours',3600
    else:unit,step='Days',86400
    key='in'+unit if future else unit.lower()+'Ago'
    return strings.display(cfg.raw(key).format(n=int(seconds//step)))


class TicketNotice(str):
    """Retain the deadline only in memory so history never shows a stale countdown."""
    def __new__(cls,cfg,stamp,count,now):
        when=relative_time(cfg,stamp-now,future=True)
        obj=super().__new__(cls, f"{cfg.t('ticket')} × {count}  ·  {when}")
        obj.stamp,obj.count=stamp,count
        return obj

    def current(self,cfg):
        return str(TicketNotice(cfg,self.stamp,self.count,time.time()))


class Alerts:
    # A one-point wobble on either side of a threshold can span two points.
    JITTER = 2
    REARM_DROP = 50

    def __init__(self, settings, site):
        self.settings = settings
        self.site = site
        self._probed5 = {}  # In-memory only, even when toggling tracking off and on.
        self.reset('public')
        self.reset('personal')

    def reset(self, key):
        if key == 'public':
            self.feed = monitor.Confirmed()
        else:
            self.windows = {}
            self.last = {}
            self.refilled = None
            self.account_id = None
            self.pace = monitor.Pace()
            self.estimate = {}
            self.credit_seen = set()
            self.sample_at = 0
            self.last_weekly = None
            self.check_week = None
            self.peak = {}
            self.waiting5 = None
            self.resumed_from = None

    def current_windows(self, snapshot, now):
        # Keep the metadata and do not modify the client's snapshot. A stale
        # bucket cannot invalidate its fresh sibling or replace a good baseline.
        result = copy(snapshot)
        for key,row in snapshot.items():
            previous = self.last.get(row['minutes'])
            if row['resets'] <= now or (previous and row['resets'] < previous['resets']):
                del result[key]
        durations = [w['minutes'] for w in result.values()]
        for key in list(result):
            if durations.count(result[key]['minutes']) != 1:
                del result[key]
        return result

    def resume5_changed(self):
        """Enable while already out of quota, or cancel a pending reminder."""
        self.waiting5 = self.resumed_from = None
        if self.settings.personal and self.settings.resume5 and self.account_id:
            for row in self.windows.values():
                if row['minutes']==FIVE and row['used']==100 and row['resets']>time.time():
                    self.waiting5 = row['resets']

    def short_resumed(self, row, usable):
        # Only a fresh five-hour reading can complete a previously seen outage.
        if not self.account_id or not getattr(self.settings,'resume5',False):
            self.waiting5 = self.resumed_from = None
        elif row:
            if row['used']==100:
                self.waiting5 = row['resets']
            elif usable and self.waiting5 is not None:
                deadline, self.waiting5 = self.waiting5, None
                if deadline != self.resumed_from:
                    self.resumed_from = deadline
                    return True
        return False

    def claim_short_check(self, now, next_poll=None):
        """Reserve at most one last look before expiry. Only a real read can arm an alert."""
        if self._probed5 and min(self._probed5.values())<=now:
            self._probed5 = {key:t for key,t in self._probed5.items() if t>now}
        if (not self.settings.personal or not self.settings.resume5 or not self.account_id
                or getattr(self.windows,'account_id',None)!=self.account_id
                or self.account_id in self._probed5 or self.waiting5 is not None
                or not 10<=now-self.sample_at<=300):
            return False
        row = next((w for w in self.windows.values() if w['minutes']==FIVE),None)
        if not row or row['used'] not in (98,99):
            return False
        end = row['resets']
        if not 0<end-now<=30 or (next_poll is not None and next_poll<end):
            return False
        self._probed5[self.account_id] = end
        return True

    def weekly_gain(self, row, resumed, now):
        if not self.account_id or not self.settings.week or resumed:
            self.check_week = None
            return None
        if not row:
            return None
        # A single unexpected zero can be a transient snapshot. Verify it on
        # the next regular read, without delaying the meter or adding a poll.
        pending, self.check_week = self.check_week, None
        previous = pending or self.last.get(WEEK)
        if not previous or previous['used']<=row['used']:
            return None
        crossed = previous['resets']<=now<row['resets']
        if not crossed and previous['used']-row['used']<=self.JITTER:
            return None
        if not crossed and not pending and row['used']==0 and row['resets']-previous['resets']<=60:
            self.check_week = previous
            return None
        change = (row['resets'],100-previous['used'],100-row['used'])
        if change != self.last_weekly:
            self.last_weekly = change
            # A partial recovery within one window is not proof of a reset.
            reset = row['used']==0 or crossed
            return reset, change[1], change[2]
        return None

    def warning_baseline(self, minutes, row, now, usable):
        previous = self.last.get(minutes)
        if not previous or previous['resets']<=now:
            return -1
        used = row['used']
        # A clock adjustment alone is not evidence of a fresh window.
        if previous['used']-used > self.JITTER:
            if row['resets']-previous['resets']>60:
                return -1
            if not self.account_id and used:
                # Anonymous clients cannot prove continuity across large drops.
                return -1
        peak = self.peak[minutes]
        # Early resets can keep their original deadline. Require two much
        # lower samples and confirmation of usability before rearming warnings.
        if self.account_id and usable and max(previous['used'],used)<=peak-self.REARM_DROP:
            if minutes==FIVE:
                self.resumed_from = None
            return previous['used']
        return peak

    def accept(self, key, result, now):
        cfg = self.settings
        tr = cfg.t
        if not getattr(cfg, key):
            if key=='personal':
                self.reset(key)
            return []
        if key == 'personal':
            account = getattr(result, 'account_id', None)
            if self.account_id != account:
                self.reset('personal')
                self.account_id = account
            snapshot = result
            result = self.current_windows(snapshot, now)
            # Align by duration even when the server swaps primary/secondary.
            periods = {row['minutes']:row for row in result.values()}
            # A missing period must not silently lift a known block. A genuinely
            # single-period account needs no invented second period.
            usable = (getattr(result,'allowed',None) is True and len(result)==len(snapshot)
                      and all(row['used']<100 for row in periods.values())
                      and all(n in periods or (row['used']<100 and row['resets']>now)
                              for n,row in self.last.items()))
            resumed = self.short_resumed(periods.get(FIVE), usable)
            gain = self.weekly_gain(periods.get(WEEK), resumed, now)
            self.estimate = self.pace.update(result,now)
            self.sample_at = now
            # Which period recovered in this sample? The UI consumes the result
            # synchronously, before accepting another personal reading.
            self.refilled = None
            notices = []
            warn = []
            for minutes,current in periods.items():
                if minutes not in (FIVE,WEEK):
                    continue
                used = current['used']
                baseline = self.warning_baseline(minutes,current,now,usable)
                self.peak[minutes] = max(baseline, used)
                self.last[minutes] = current
                if cfg.warnings and cfg.enabled(minutes) and any(
                        baseline < level <= used for level in cfg.rules(minutes)):
                    template = cfg.raw('fiveUsed' if minutes == FIVE else 'weekUsed')
                    warn.append(strings.display(template.format(n=used)))
            self.windows = result
            if resumed:
                self.refilled = FIVE
                notices.append((tr('resume5Title'), tr('resume5Body')))
            if warn:
                notices.append((tr('usageAlert'),'\n'.join(warn)))
            if gain:
                reset,before,after = gain
                if usable:
                    self.refilled = WEEK
                notices.append((tr('refill' if reset else 'weeklyBalance'), f'{before}% → {after}%'))
            self.credit_seen = {e for e in self.credit_seen if e>now}
            if cfg.tickets:
                for stamp in getattr(result,'expiries',()):
                    if not now < stamp <= now+86400 or stamp in self.credit_seen:
                        continue
                    detail = TicketNotice(cfg,stamp,result.expiries.count(stamp),now)
                    notices.append((tr('expires'),detail))
                    self.credit_seen.add(stamp)
                    break
            return notices
        notifications = []
        for item in self.feed.compare(result, now):
            if self.site == monitor.DEFAULT and monitor.delivered(item):
                continue
            notifications.append((tr('confirmed'),
                'Tibo  ·  '+tr('separate')))
        return notifications


PAPER, INK, MUTED, LINE = '#fffdf8', '#302821', '#776b60', '#ece5da'
FONT='Noto Sans CJK SC'
GREEN, RED, ORANGE = '#197653', '#b44c28', '#a04b1a'
# A tiny hand-drawn tabby. The same icon appears on the taskbar and each popup.
CAT = [
    '................',
    '.###........###.',
    '.#o##......##o#.',
    '.#po##....##op#.',
    '.#poo######oop#.',
    '.#ooododdodooo#.',
    '.#ooododdodooo#.',
    '##oooooddooooo##',
    '#ooo##oooo##ooo#',
    '#ooo##oooo##ooo#',
    '#opp##wwww##ppo#',
    '#wwwwww##wwwwww#',
    '###wwwwwwwwww###',
    '..###wwwwww###..',
    '....########....',
    '................',
]


def tabby(master, zoom=2, happy=False):
    colors = {'#':'#492f23', 'o':'#faa853','p':'#ec8f73','w':'#fff1cf','d':'#d97832'}
    image = tk.PhotoImage(master=master, width=16, height=16)
    for y, line in enumerate(CAT):
        if happy and 8 <= y <= 10:
            line = {8:'#ooo##oooo##ooo#', 9:'#oo#oo#oo#oo#oo#', 10:'#oppowwwwwwoppo#'}[y]
        for x, value in enumerate(line):
            if value in colors:
                image.put(colors[value], (x,y))
    return image.zoom(zoom,zoom)


def text(parent, size, color=INK, bold=False, **kwargs):
    return tk.Label(parent, background=PAPER, fg=color, anchor=kwargs.pop('anchor','w'), justify='left',
                    font=(FONT, -size, 'bold' if bold else 'normal'), **kwargs)


def button(parent, action, main=False):
    bg = INK if main else '#f4f1e9'
    return tk.Button(parent, command=action, cursor='hand2', relief='flat', bd=0, padx=14, pady=7,
                     bg=bg, fg=PAPER if main else INK, activebackground='#514b42' if main else LINE,
                     activeforeground=PAPER if main else INK, font=(FONT,-14,'bold'),
                     highlightthickness=1, highlightbackground=bg, highlightcolor=ORANGE)


class QuotaTrial:
    """An opted-in preview never schedules alerts or updates persisted preferences."""
    def __init__(self):
        self.windows={}
        self.sample_at=0
        self.error=None
        self.raw=None
        self.promoted=None


class Window:
    trial=None

    def __init__(self,root,cfg,site):
        self.root,self.cfg,self.site=root,cfg,site
        self.alerts=Alerts(cfg,site)
        self.items,self.pending,self.notices={},set(),[]
        self.errors,self.results={},queue.Queue()
        self.epoch=dict(public=0,personal=0,updates=0)
        self.popup=None
        self.history=deque(maxlen=40)
        self.history_index=0
        self.new_version=None
        self.celebrate=0
        self.preview_until=0
        self.preview_index=-1
        self.tip=self.tip_timer=None
        self.rtl=cfg.lang=='ar'
        self.next_expiry=None
        self._probing5=False
        self.controls=[self.pill(False),self.pill(True),self.pill(None)]
        self.extras=[]
        self.alert_inputs={}
        self.eyes={}
        self.removal=None
        self.page=None
        self.tray=None
        self.tray_busy=False
        self.context_menu=None
        self.settings_draft=None
        self.approved_file=None
        self.clock_labels=[]
        self.started=False
        root.withdraw()
        root.title('ResetKitty')
        root.resizable(False,False)
        root.configure(bg=PAPER)
        self.cat=tabby(root,2)
        root.iconphoto(True,self.cat)
        root.protocol('WM_DELETE_WINDOW',self.hide)
        root.bind('<Escape>',lambda _:self.hide())
        root.bind('<ButtonRelease-1>',self.finish_rule_click,add='+')
        self.compact=root.winfo_screenheight()<900
        self.footer=None
        self.last_size=None
        if self.compact:
            # On a short display the content may scroll, but the actions stay
            # visible, including during an invalid edit or delayed quota load.
            self.footer=tk.Frame(root,bg=PAPER,padx=20,pady=5)
            self.footer.pack(side='bottom',fill='x')
            self.viewport=tk.Canvas(root,bg=PAPER,bd=0,highlightthickness=0)
            self.scrollbar=tk.Scrollbar(root,width=10,command=self.viewport.yview)
            self.viewport.config(yscrollcommand=self.scrollbar.set)
            self.viewport.pack(side='left',fill='both',expand=True)
            self.frame=tk.Frame(self.viewport,bg=PAPER,padx=20,pady=5)
            self.viewport.create_window(0,0,anchor='nw',window=self.frame)
            self.frame.bind('<Configure>',self.fit_content)
            self.footer.bind('<Configure>',self.fit_content)
            root.bind('<Button-4>',lambda e:self.viewport.yview_scroll(-1,'units'))
            root.bind('<Button-5>',lambda e:self.viewport.yview_scroll(1,'units'))
            root.bind('<MouseWheel>',lambda e:self.viewport.yview_scroll(-1 if e.delta>0 else 1,'units'))
            root.bind('<FocusIn>',self.reveal_focus)
        else:
            self.frame=tk.Frame(root,bg=PAPER,padx=20,pady=14)
            self.frame.pack(fill='both')
        root.bind('<Configure>',self.keep_visible)
        self.companion=pet.Pet(self)
        cv=self.companion.canvas
        for i,(tag,*_) in enumerate(self.companion.badges):
            self.hint(cv,lambda i=i:self.badge_hint(i),badge=tag)
        for event in ('<ButtonPress>','<Leave>','<Unmap>'):
            cv.bind(event,self.clear_tip,add='+')
        if cfg.welcome:
            # Portable preferences can come from another computer. A saved path
            # alone never gives permission to launch an arbitrary local binary.
            if cfg.personal and cfg.custom:
                identity=limits.manual_file(cfg.client)
                if identity and self.confirm_source(identity[0]):
                    self.approved_file=identity
                else:
                    self.errors['personal']='missing'
                    self.open_panel()
            self.start()
        else:
            self.open_panel()
        root.after(180,self.drain)
        root.after(15000,self.tick_labels)

    def save(self):
        try:
            self.cfg.save()
        except OSError:
            messagebox.showwarning('ResetKitty',self.cfg.t('saveError'),parent=self.root)

    def quota_readings(self):
        if self.trial:
            return sorted(self.trial.windows.values(),key=lambda w:w['minutes'])
        if not self.cfg.personal or 'personal' in self.errors:return []
        return sorted(self.alerts.windows.values(),key=lambda w:w['minutes'])

    def windows(self):
        now=time.time()
        return [w for w in self.quota_readings() if w['resets']>now]

    def week_blocks(self,window):
        if window['minutes']!=FIVE or window['used']>=100:return False
        return any(w['minutes']==WEEK and w['used']>=100 for w in self.windows())

    def quota_hint(self,minutes,clock=None):
        cfg=self.cfg
        clock=clock or cfg.clock
        now=time.time()
        periods={r['minutes']:r for r in self.quota_readings()}
        row=periods.get(minutes)
        if not row:return ''
        parts=[]
        blocked=row['resets']>now and self.week_blocks(row)
        if blocked:parts.append(cfg.raw('weekBlocks'))
        timed=[(cfg.raw('updated'),(self.trial or self.alerts).sample_at,False)]
        if blocked:timed.append((cfg.raw('week')+' · '+cfg.raw('nextReset'),periods[WEEK]['resets'],True))
        title=cfg.raw('nextReset')
        if minutes in (FIVE,WEEK):title=cfg.raw('five' if minutes==FIVE else 'week')+' · '+title
        timed.append((title,row['resets'],True))
        # Only repeat the UTC offset if the period crosses a DST change.
        offsets={stamp_text(stamp,clock).split('  ')[-1] for _,stamp,future in timed
                 if not future or stamp>now}
        for label,stamp,future in timed:
            if future and stamp<=now:
                parts.append(label+'  '+cfg.raw('waiting'))
                continue
            shown=stamp_text(stamp,clock)
            if len(offsets)==1:shown=shown.split('  ')[0]
            relative=''
            if future:
                mins=math.ceil((stamp-now)/60)
                if mins<120 and mins!=60:
                    relative=cfg.raw('inMinutes').format(n=mins)
                elif mins%1440==0:
                    relative=cfg.raw('inDays').format(n=mins//1440)
                elif mins%60==0:
                    relative=cfg.raw('inHours').format(n=mins//60)
            parts.append(label+'  '+shown+('  ·  '+relative if relative else ''))
        if minutes==FIVE and WEEK in periods and periods[WEEK]['resets']<=now:
            parts.append(cfg.raw('week')+' · '+cfg.raw('waiting'))
        if len(offsets)==1:
            title=clocks.name(clock,cfg.lang)+'  ' if clock!='UTC' else ''
            parts.append(title+next(iter(offsets)))
        return '\n'.join(parts)

    def usage(self,window):
        minutes=window['minutes']
        used=window['used']
        mood=monitor.pose(used,self.cfg.rules(minutes))
        color={'grumpy':'#ffb95e','low':'#fc8166','empty':'#fc8166'}.get(mood,'#8de8b7')
        if self.week_blocks(window):
            mood,color='empty',pet.MUTED_BAR
        elif minutes==FIVE and any(w['minutes']==WEEK and w['resets']<=time.time()
                                   for w in (self.trial or self.alerts).windows.values()):
            mood,color='idle',pet.MUTED_BAR
        period=f'{minutes//1440}d' if minutes%1440==0 else f'{minutes//60}h' if minutes%60==0 else f'{minutes}m'
        return mood,f'{period}  {100-used}%',100-used,color

    def visible_rows(self):
        return [w for w in self.windows() if self.cfg.visible(w['minutes'])][:2]

    def badge_rows(self):
        return [self.usage(w)[1:] for w in self.visible_rows()]

    def badge_hint(self,index):
        rows=self.visible_rows()
        return self.quota_hint(rows[index]['minutes']) if index<len(rows) else ''

    def status(self):
        available=self.windows()
        visible=[w for w in available if self.cfg.visible(w['minutes'])]
        value=max(visible or available,key=lambda w:w['used'],default=None)
        mode,label,remaining,color=self.usage(value) if value else ('sleep','Codex  —',None,'#8de8b7')
        if self.celebrate>time.monotonic():
            mode='dance'
        elif self.preview_until>time.monotonic() and self.extras and self.cfg.motion:
            mode=self.extras[self.preview_index]
        elif mode=='excited' and len(available)<len(self.alerts.windows):
            mode='idle'
        return mode,label,remaining,color

    def row(self,parent=None,pad=0):
        row=tk.Frame(parent or self.frame,bg=PAPER)
        row.pack(fill='x',pady=pad)
        return row

    def link(self,parent,title,action,side='left'):
        b=button(parent,action)
        b.config(text=title,bg=PAPER,fg=ORANGE,highlightbackground=PAPER,font=(FONT,-13,'bold'),padx=3,pady=3)
        b.pack(side=side)
        return b

    def separator(self):
        line=tk.Frame(self.frame,bg=LINE,height=1)
        line.pack(fill='x',pady=2 if self.compact else 8)
        return line

    def clear_tip(self,event=None):
        if getattr(self,'tip_timer',None):
            self.root.after_cancel(self.tip_timer)
            self.tip_timer=None
        if getattr(self,'tip',None) is not None:
            self.tip.destroy()
            self.tip=None

    def hint(self,widget,value,*,badge=None):
        def show():
            self.tip_timer=None
            if not widget.winfo_exists() or not widget.winfo_viewable():return
            self.clear_tip()
            value_text=value() if callable(value) else value
            if not value_text:return
            popup=self.tip=tk.Toplevel(self.root,bg=INK)
            popup.withdraw()
            popup.overrideredirect(True)
            popup.attributes('-topmost',True)
            lines=[]
            measure=font.Font(root=self.root,family=FONT,size=-13)
            for raw in value_text.splitlines():
                line=''
                for unit in raw.split(' ') if ' ' in raw and self.cfg.lang not in ('zh','ja') else raw:
                    gap=' ' if line and ' ' in raw and self.cfg.lang not in ('zh','ja') else ''
                    if line and measure.measure(line+gap+unit)>308:
                        lines.append(line)
                        line=''
                        gap=''
                    line+=gap+unit
                lines.append(line)
            tk.Label(popup,text=strings.display('\n'.join(lines)),bg=INK,fg=PAPER,wraplength=328,
                     font=(FONT,-13),padx=12,pady=9,justify='right' if self.rtl else 'left').pack()
            popup.update_idletasks()
            x=widget.winfo_rootx()
            y=widget.winfo_rooty()+widget.winfo_height()+4
            if y+popup.winfo_reqheight()>self.root.winfo_screenheight()-42:
                y=widget.winfo_rooty()-popup.winfo_reqheight()-5
            x=max(0,min(x,self.root.winfo_screenwidth()-popup.winfo_reqwidth()-4))
            popup.geometry(f'+{x}+{max(0,y)}')
            popup.deiconify()
        def schedule(event=None):
            self.clear_tip()
            self.tip_timer=self.root.after(360,show)
        if badge is not None:
            widget.tag_bind(badge,'<Enter>',schedule,add='+')
            widget.tag_bind(badge,'<Leave>',self.clear_tip,add='+')
            return widget
        for key in ('<Enter>','<FocusIn>'):widget.bind(key,schedule,add='+')
        for key in ('<Leave>','<FocusOut>','<ButtonPress>','<Destroy>'):
            widget.bind(key,self.clear_tip,add='+')
        return widget

    def play(self,event=None):
        if not self.extras:return
        self.preview_index=(self.preview_index+1)%len(self.extras)
        self.preview_until=time.monotonic()+4
        if self.cfg.motion:
            self.draw_header()
            def restore():
                if self.root.state()=='normal':self.draw_header()
            self.root.after(4060,restore)

    def draw_header(self):
        if not self.header.winfo_exists():return
        if self.preview_until>time.monotonic() and self.extras and self.cfg.motion:
            key=self.extras[self.preview_index]
        else:
            key=self.status()[0]
        current=self.companion.src[key][0]
        if current!=getattr(self,'portrait_key',None):
            self.portrait_key=current
            self.portrait=tk.PhotoImage(master=self.root,data=current,format='png').subsample(2,2)
        self.header.config(image=self.portrait)

    def draft(self):
        return ({k:v.get() for k,v in self.vars.items()},
                {n:[e.get() for e in group] for n,group in self.alert_inputs.items()})

    def language_change(self,lang=None):
        if lang is None:lang='en' if self.cfg.zh else 'zh'
        if lang!='auto' and lang not in strings.LANGS:return
        draft=self.draft() if self.page=='settings' else None
        self.cfg.lang=strings.system_language() if lang=='auto' else lang
        self.cfg.follow_language=lang=='auto'
        if self.cfg.welcome:self.save()
        self.open_panel(self.page,draft)

    def hide(self):
        self.clear_tip()
        if self.page in ('history','zones'):
            self.open_panel('settings',self.settings_draft)
        elif not self.cfg.welcome:
            self.quit()
        else:
            self.trial=None
            self.page=None
            self.items.clear()
            self.clock_labels.clear()
            self.root.withdraw()

    def open_panel(self,page='settings',draft=None):
        if page=='home':page='settings'
        # Keep the user's chosen location while applying, translating or returning
        # from history. Only a fresh open belongs beside the cat.
        reuse=self.root.winfo_viewable()
        scroll=self.viewport.yview()[0] if reuse and self.compact and self.page==page else 0
        if page in ('history','zones') and self.page=='settings':
            self.settings_draft=self.draft()
        elif page not in ('history','zones'):
            self.settings_draft=None
            if not draft:
                self.trial=None
        self.page=page
        self.clock_labels.clear()
        self.clear_tip()
        self.items.clear()
        self.eyes.clear()
        for w in self.frame.winfo_children():w.destroy()
        if self.compact:
            for w in self.footer.winfo_children():w.destroy()
            self.viewport.yview_moveto(0)
        self.rtl=self.cfg.lang=='ar'
        self.start_side,self.end_side=('right','left') if self.rtl else ('left','right')
        self.extras=[m for m in ('wave','love','fish','yarn','stretch') if m in self.companion.src]
        t=self.cfg.t
        top=self.row(pad=(0,4))
        tk.Frame(top,bg=PAPER,width=408,height=1).pack(side='top')
        self.header=text(top,20,bold=True,text=' ResetKitty',compound='left',cursor='hand2')
        self.header.pack(side=self.start_side)
        self.draw_header()
        self.header.bind('<Button-1>',self.play)
        self.hint(self.header,self.cfg.raw('hintMotion'))
        self.language=tk.Menubutton(top,text=strings.display(strings.LANGS[self.cfg.lang])+'  ▾',
            bg=PAPER,fg=MUTED,activebackground=LINE,activeforeground=INK,bd=0,padx=6,pady=4,
            font=(FONT,-13),takefocus=True,cursor='hand2')
        self.language.pack(side=self.end_side)
        menu=tk.Menu(self.language,tearoff=False,font=(FONT,-14))
        self.language['menu']=menu
        self.languages=menu
        for code,title in strings.LANGS.items():
            menu.add_command(label=strings.display(title),command=lambda c=code:self.language_change(c))
        menu.add_separator()
        menu.add_command(label=t('systemLanguage'),command=lambda:self.language_change('auto'))
        if page=='history':self.render_history()
        elif page=='zones':self.render_zones()
        else:self.settings(draft)
        if reuse:
            self.root.update_idletasks()
            if self.compact:
                self.fit_content()
                self.viewport.yview_moveto(scroll)
            self.correct_overflow()
        else:self.place()

    def reveal_focus(self,event):
        view=self.viewport
        if not str(event.widget).startswith(str(self.frame)+'.'):return
        top=event.widget.winfo_rooty()-view.winfo_rooty()
        bottom=top+event.widget.winfo_height()
        offset=min(0,top) or max(0,bottom-view.winfo_height())
        if offset:view.yview_moveto((view.canvasy(0)+offset)/max(1,self.frame.winfo_reqheight()))

    def fit_content(self,event=None):
        width,height=self.frame.winfo_reqwidth(),self.frame.winfo_reqheight()
        room=max(80,self.root.winfo_screenheight()-88-self.footer.winfo_reqheight())
        self.viewport.configure(width=width,height=min(height,room),scrollregion=(0,0,width,height))
        if height>room:
            self.scrollbar.pack(side='right',fill='y')
        else:
            self.scrollbar.pack_forget()
            self.viewport.yview_moveto(0)

    def keep_visible(self,event):
        # Do not move a panel just because the user dragged it. Only correct
        # overflow when the natural size changes after an async refresh.
        root=self.root
        if event.widget is not root or self.last_size==(event.width,event.height):return
        self.last_size=event.width,event.height
        root.after_idle(self.correct_overflow)

    def correct_overflow(self):
        root=self.root
        if not root.winfo_viewable():return
        x,y=root.winfo_x(),root.winfo_y()
        dx=max(0,root.winfo_rootx()+root.winfo_width()+10-root.winfo_screenwidth())
        dy=max(0,root.winfo_rooty()+root.winfo_height()+40-root.winfo_screenheight())
        if dx or dy:root.geometry(f'+{max(0,x-dx)}+{max(0,y-dy)}')

    def place(self):
        self.root.update_idletasks()
        if self.compact:
            self.fit_content()
            self.root.update_idletasks()
        dx,dy=self.root.winfo_reqwidth(),self.root.winfo_reqheight()
        sw,sh=self.root.winfo_screenwidth(),self.root.winfo_screenheight()
        # Leave the slider stationary while the cat grows. Keep the panel
        # beside the full cloud when space permits, even at a screen edge.
        center=self.companion.x+self.companion.width//2
        for width in (pet.cloud_width(sw,dx),240,self.companion.width):
            left=max(0,min(center-width//2,sw-width))
            if left>=dx+20:
                x=left-dx-10
                break
            if sw-left-width>=dx+25:
                x=left+width+10
                break
        else:
            x=0 if center>sw//2 else sw-dx-15
        y=self.companion.y+self.companion.height-dy
        if not self.cfg.welcome:x,y=(sw-dx)//2,(sh-dy)//2
        x,y=max(0,min(x,sw-dx-15)),max(30,min(y,sh-dy-58))
        self.root.geometry(f'+{x}+{y}')
        self.root.deiconify()
        self.root.lift()

    def pill(self,checked):
        img=tk.PhotoImage(master=self.root,width=32,height=18)
        color='#21835e' if checked else '#d1c8bb' if checked is not None else '#e7e3da'
        for y in range(18):
            inset=(6,4,3,2,1,1,0,0,0)[min(y,17-y)]
            img.put(color,to=(inset,y,32-inset,y+1))
        for y in range(14):
            inset=(5,3,2,1,1,0,0)[min(y,13-y)]
            x=16 if checked else 2
            img.put('#ffffff',to=(x+inset,y+2,x+14-inset,y+3))
        return img

    def switch_row(self,line,title,var,hint=None,*,inline=False):
        # Period controls are inline. General settings align their switches at the end.
        if not inline:
            label=text(line,14,text=title,cursor='hand2')
            label.pack(side=self.start_side)
        check=tk.Checkbutton(line,text='' if not inline else (title+'  ' if self.rtl else '  '+title),
                variable=var,indicatoron=False,image=self.controls[0],selectimage=self.controls[1],
                compound='right' if self.rtl else 'left',relief='flat',offrelief='flat',
                overrelief='flat',bg=PAPER,fg=INK,activebackground=PAPER,activeforeground=INK,
                selectcolor=PAPER,cursor='hand2',bd=0,padx=1,pady=3,highlightthickness=1,highlightbackground=PAPER,
                highlightcolor=ORANGE,font=(FONT,-13,'bold'))
        check.pack(side=self.start_side if inline else self.end_side)
        if not inline:
            if hint:
                for target in (label,check):self.hint(target,self.cfg.raw(hint))
            label.bind('<Button-1>',lambda e:check.invoke())
        return check

    def eye(self,parent,minutes):
        # One visibility control per real period. This never changes alert settings.
        icon=tk.Canvas(parent,width=28,height=24,highlightthickness=1,highlightbackground=PAPER,
                       highlightcolor=ORANGE,bg=PAPER,cursor='hand2',takefocus=True)
        icon.pack(side=self.end_side,padx=(3,0))
        def draw():
            visible=self.cfg.visible(minutes)
            color=GREEN if visible else '#9b8f80'
            icon.delete('all')
            icon.create_line(4,12,8,7,14,5,20,7,24,12,20,17,14,19,8,17,4,12,
                             smooth=True,width=1.7,fill=color)
            if visible:
                icon.create_oval(11,9,17,15,fill=color,outline='')
            else:
                icon.create_line(5,3,23,21,width=4,fill=PAPER)
                icon.create_line(5,3,23,21,width=2,fill=color)
        def click(event=None):
            key='show5' if minutes==FIVE else 'show7'
            setattr(self.cfg,key,not self.cfg.visible(minutes))
            self.save()
            self.companion.refresh_badges()
            self.draw_header()
            draw()
            return 'break'
        for event in ('<Button-1>','<space>','<Return>'):icon.bind(event,click)
        self.hint(icon,lambda:self.cfg.raw('hideRow' if self.cfg.visible(minutes) else 'showRow'))
        draw()
        self.eyes[minutes]=icon

    def availability(self):
        if self.page!='settings':return
        enabled=self.vars['personal'].get()
        # The CLI is the only source of periods. Keep hidden rule values intact.
        active=enabled and (self.trial is not None or self.same_source())
        self.visible_periods={w['minutes'] for w in self.quota_readings()
                              if active and w['minutes'] in (FIVE,WEEK)}
        for area,visible in ((self.rules_area,self.visible_periods),(self.ticket_row,enabled)):
            if visible and not area.winfo_manager():
                before=self.ticket_row if area is self.rules_area and self.ticket_row.winfo_manager() else self.general_separator
                area.pack(before=before,fill='x')
            elif not visible:area.pack_forget()
        if FIVE in self.visible_periods:
            self.resume5_row.grid()
        else:
            self.resume5_row.grid_remove()
        for minutes,check in self.window_checks.items():
            if minutes not in self.visible_periods:
                check.master.grid_remove()
                continue
            if not check.master.winfo_manager():check.master.grid()
            selection=self.vars['five' if minutes==FIVE else 'week'].get()
            state='normal' if selection else 'disabled'
            for chip in self.chips[minutes].winfo_children():
                for widget in chip.winfo_children():widget.config(state=state)
            self.add_buttons[minutes].config(state='disabled' if not selection or
                    len(self.alert_inputs[minutes])>=100 else 'normal')

    def tick_labels(self):
        if self.root.state()=='normal':
            for label,make in self.clock_labels:
                if label.winfo_exists():label.config(text=make())
        self.root.after(15000,self.tick_labels)

    def timed_text(self,label,make):
        self.clock_labels.append((label,make))
        label.config(text=make())

    def notice_text(self,body):
        return body.current(self.cfg) if isinstance(body,TicketNotice) else body

    def open_history(self,index=0):
        self.history_index=index
        self.open_panel('history')

    def clear_history(self):
        self.history.clear()
        if self.page=='history':
            self.open_history()

    def render_history(self):
        t=self.cfg.t
        line=self.row(pad=(6,1))
        title=text(line,16,bold=True,text=t('history'))
        title.pack(side=self.start_side)
        if self.history:
            self.link(line,t('clear'),self.clear_history,self.end_side)
        self.separator()
        if not self.history:
            text(self.frame,14,MUTED,text=t('emptyLog'),anchor='center').pack(fill='x',pady=30)
        block=3 if self.root.winfo_screenheight()<690 else 5
        last=max(0,(len(self.history)-1)//block)
        index=self.history_index=min(last,self.history_index)
        for stamp,title,body in list(self.history)[index*block:(index+1)*block]:
            line=self.row(pad=(5,2))
            age=text(line,12,MUTED)
            age.pack(side=self.end_side)
            self.timed_text(age,lambda when=stamp:relative_time(self.cfg,time.time()-when))
            text(line,14,bold=True,text=title,wraplength=285).pack(side=self.start_side)
            content=text(self.frame,13,MUTED,wraplength=403,anchor='e' if self.rtl else 'w')
            content.pack(fill='x',pady=(0,7))
            self.timed_text(content,lambda value=body:self.notice_text(value))
        self.separator()
        line=self.row(parent=self.footer)
        self.link(line,t('back'),self.hide,self.start_side)
        if last:
            for label,delta in [('›',1),(f'{index+1} / {last+1}',0),('‹',-1)]:
                if not delta:
                    text(line,13,MUTED,text=label).pack(side='right',padx=8)
                else:
                    b=self.link(line,label,lambda i=index+delta:self.open_history(i),'right')
                    b.configure(font=(FONT,-18,'bold'),padx=8,state='normal' if 0<=index+delta<=last else 'disabled')

    def finish_rule_click(self,event):
        # Labels and empty Tk frames normally leave keyboard focus in the entry.
        # Wait until release so moving a row cannot disrupt a button's own click.
        if self.page!='settings' or event.widget in self.add_buttons.values():return
        focused=str(self.root.tk.call('focus'))
        if not focused or focused==str(event.widget):return
        if any(str(e)==focused for group in self.alert_inputs.values() for e in group):
            self.root.focus_set()

    def build_rules(self,minutes,values,focus=None):
        cfg=self.cfg
        frame=self.chips[minutes]
        for w in frame.winfo_children():w.destroy()
        self.alert_inputs[minutes]=entries=[]
        def remove(entry):
            values=[e.get() for e in entries if e is not entry]
            self.build_rules(minutes,values)
            self.availability()
        def add():
            sort_entries()
            values=[e.get() for e in entries]
            if '' in values:
                entries[values.index('')].focus_set()
                return
            if len(values)>=100:return
            self.build_rules(minutes,values+[''],len(values))
            self.availability()
        for i,value in enumerate(values):
            chip=tk.Frame(frame,bg='#fff0de',padx=2,pady=2)
            chip.pack(side='left',padx=3)
            entry=tk.Entry(chip,width=3,justify='center',font=(FONT,-14,'bold'),bg='#fff0de',fg=INK,
                disabledbackground='#f1eee7',relief='flat',bd=1,highlightthickness=1,
                highlightcolor=ORANGE,highlightbackground='#fff0de')
            entry.insert(0,str(value))
            entry.pack(side='left')
            entries.append(entry)
            tk.Label(chip,text='%',bg='#fff0de',fg='#86532f',font=(FONT,-12)).pack(side='left')
            delete=tk.Button(chip,text='×',command=lambda item=entry:remove(item),cursor='hand2',relief='flat',
                   bg='#fff0de',fg='#98501f',highlightthickness=0,bd=0,padx=4,pady=0,
                   activebackground='#ffdcbf',activeforeground=INK,font=(FONT,-16,'bold'))
            delete.pack(side='left')
            self.hint(delete,cfg.raw('remove'))
        if minutes==FIVE:self.inputs=entries
        self.add_buttons[minutes].configure(command=add)
        canvas=self.canvases[minutes]
        def measure():
            canvas.update_idletasks()
            width=frame.winfo_reqwidth()
            canvas.config(scrollregion=(0,0,width,frame.winfo_reqheight()))
            bar=self.scrolls[minutes]
            if width>canvas.winfo_reqwidth():bar.pack(fill='x')
            else:
                bar.pack_forget()
                canvas.xview_moveto(0)
        def reveal(entry):
            if not entry.winfo_exists():return
            pos=entry.master.winfo_x()
            w=canvas.winfo_width()
            if pos<canvas.canvasx(0) or pos+90>canvas.canvasx(w):
                canvas.xview_moveto(max(0,pos+45-w/2)/max(1,frame.winfo_reqwidth()))
        def sort_entries():
            if self.alert_inputs.get(minutes) is not entries or not frame.winfo_exists():return
            # Native Tk dialogs can own focus without a Python widget.
            focused=str(self.root.tk.call('focus'))
            current=next((e for e in entries if str(e)==focused),None)
            numbers={entry:threshold_number(entry.get()) for entry in entries}
            # Preserve the newly focused field even when it is the later copy.
            # Unfinished fields remain editable and never become thresholds.
            keep={}
            for entry,value in numbers.items():
                if value is not None and (value not in keep or entry is current):
                    keep[value]=entry
            ordered=[e for e,v in numbers.items() if v is None or keep[v] is e]
            if None not in numbers.values():ordered.sort(key=numbers.get)
            for value,entry in keep.items():
                if entry.get()!=str(value) and entry.cget('state')=='normal':
                    entry.delete(0,'end')
                    entry.insert(0,str(value))
            if entries==ordered:return
            removed=set(entries)-set(ordered)
            entries[:]=ordered
            for entry in removed:entry.master.destroy()
            for entry in entries:entry.master.pack_forget()
            for entry in entries:entry.master.pack(side='left',padx=3)
            if removed:
                measure()
                if self.vars['five' if minutes==FIVE else 'week'].get():
                    self.add_buttons[minutes].config(state='normal')
            if current in entries:self.root.after_idle(lambda:reveal(current))
        # A pause between digits is not a commit. Move the whole chip only
        # when the user leaves the field or explicitly accepts the value.
        for entry in entries:
            entry.bind('<FocusIn>',lambda event:reveal(event.widget))
            entry.bind('<FocusOut>',lambda event:self.root.after_idle(sort_entries),add='+')
            entry.bind('<Return>',lambda event:sort_entries())
            entry.bind('<KP_Enter>',lambda event:sort_entries())
        if focus is None:sort_entries()
        measure()
        if focus is not None:
            canvas.xview_moveto(1)
            entries[focus].focus_set()

    def set_scale(self,percent):
        if percent not in SIZES or self.companion.scale==percent:return
        self.companion.set_scale(percent)
        self.cfg.scale=percent
        self.cfg.position=[self.companion.x,self.companion.y]
        if self.cfg.welcome:self.save()

    def confirm_source(self,path):
        t=self.cfg.t
        return messagebox.askokcancel(t('source'),t('useClient')+'\n\n'+path,parent=self.root,default='cancel')

    def same_source(self):
        return (self.vars['client'].get()==self.cfg.client and
                self.vars['custom'].get()==self.cfg.custom)

    def source_picker(self):
        cfg,t=self.cfg,self.cfg.t
        selected,custom=self.vars['client'],self.vars['custom']
        self.detected_path=None
        self.detected={}
        self.discovering=True
        anchor=self.personal_anchor
        holder=tk.Frame(self.frame,bg=PAPER)
        options=tk.Frame(holder,bg=PAPER)
        label=text(options,14,text=t('source'))
        label.pack(side=self.start_side)
        self.hint(label,cfg.raw('hintSource'))
        self.source_button=tk.Menubutton(options,bg='#f4efe6',fg=INK,activebackground=LINE,
                    relief='flat',bd=0,pady=4,padx=10,font=(FONT,-13),cursor='hand2',takefocus=True)
        self.source_button.pack(side=self.end_side)
        menu=self.source_menu=tk.Menu(self.source_button,tearoff=False,font=(FONT,-13))
        self.source_button['menu']=menu
        choices={}
        def choose(path):
            custom.set(path is None)
            selected.set((cfg.client if cfg.custom else '') if path is None else path)
            self.source_refresh()
            if path is None:self.path_entry.focus_set()
        self.hint(self.source_button,lambda:selected.get() or self.detected_path or cfg.raw('hintSource'))
        manual=tk.Frame(holder,bg=PAPER)
        caption=text(manual,13,text=t('cliPath'))
        caption.pack(side=self.start_side)
        self.hint(caption,cfg.raw('manualHint'))
        self.skip_cli=self.link(manual,'×',self.personal_switch.invoke,self.end_side)
        self.skip_cli.config(font=(FONT,-19))
        self.hint(self.skip_cli,cfg.raw('skipPersonal'))
        self.browse_button=self.link(manual,t('fileBrowse'),self.browse_cli,self.end_side)
        self.path_entry=tk.Entry(manual,textvariable=selected,font=(FONT,-13),width=16,
            relief='flat',bd=4,highlightthickness=1,highlightbackground=LINE,highlightcolor=GREEN,
            bg='#fbf8f3',fg=INK,insertbackground=INK)
        self.path_entry.pack(side=self.start_side,fill='x',expand=True,padx=5)
        self.hint(self.path_entry,lambda:selected.get() or cfg.raw('manualHint'))
        def layout(read_error):
            enabled=self.vars['personal'].get() and not self.discovering
            # Hide alternatives while the default CLI is loading or working.
            # Always leave an explicit choice editable, including a manual draft.
            automatic=self.detected_path and not (selected.get() or custom.get())
            show=enabled and (self.detected_path or self.detected) and (not automatic or read_error)
            if show or (enabled and custom.get()):
                if not holder.winfo_manager():holder.pack(after=anchor,fill='x')
            elif holder.winfo_manager():holder.pack_forget()
            if show:
                title=t('manualSource') if custom.get() else choices.get(selected.get(),t('choose'))
                self.source_button.config(text=title+'  ▾')
                if not options.winfo_manager():
                    if manual.winfo_manager():manual.pack_forget()
                    options.pack(fill='x',pady=(2,4))
            elif options.winfo_manager():options.pack_forget()
            if enabled and custom.get():
                if not manual.winfo_manager():
                    manual.pack(fill='x',pady=(2,4))
                    self.path_entry.xview_moveto(1)
            elif manual.winfo_manager():manual.pack_forget()
        self.source_layout=layout
        # Keep scanning the filesystem off Tk's event loop. A previous panel's
        # result must never overwrite a new draft after cancel or translation.
        discovery=queue.SimpleQueue()
        def detect():
            try:discovery.put(limits.detect())
            except (RuntimeError,ValueError,OSError):discovery.put((None,[]))
        def finish():
            if self.page!='settings' or self.vars.get('client') is not selected:return
            try:cli,candidates=discovery.get_nowait()
            except queue.Empty:
                self.root.after(30,finish)
                return
            self.discovering=False
            self.detected_path=cli
            self.detected={p:name for name,p in candidates}
            if not custom.get() and not selected.get() and not cli:
                if len(candidates)==1:selected.set(candidates[0][1])
                elif not candidates:custom.set(True)
            # Never silently switch an explicitly selected account.
            if selected.get() and selected.get() not in self.detected:custom.set(True)
            choices['']=t('auto')+' · Codex CLI' if cli else t('choose')
            choices.update(self.detected)
            for path,title in choices.items():
                menu.add_command(label=title+('    '+path if path else ''),command=lambda p=path:choose(p))
            menu.add_command(label=t('manualSource'),command=lambda:choose(None))
            self.source_refresh()
        threading.Thread(target=detect,daemon=True).start()
        self.root.after(10,finish)
        # Editing a path does not authorize a client or start a read.
        def edited(*_):
            if custom.get() and self.page=='settings' and self.vars.get('client') is selected:
                self.warn.config(text='')
        selected.trace_add('write',edited)

    def source_refresh(self):
        active=self.vars['personal'].get()
        auto=not self.vars['custom'].get() and not self.vars['client'].get()
        if not active or not auto:
            self.trial=None
        elif (not self.discovering and self.detected_path and not self.trial
              and not (self.cfg.welcome and self.cfg.personal and self.same_source())):
            self.trial=QuotaTrial()
            threading.Thread(target=self.work,args=('trial',self.trial),daemon=True).start()
        self.warn.config(text='')
        self.paint()
        self.companion.refresh_badges()

    def refresh_usage(self):
        if self.trial:
            self.trial=None
            self.source_refresh()
        else:self.check()

    def browse_cli(self):
        self.clear_tip()
        path=self.path_entry
        try:
            selected=filedialog.askopenfilename(parent=self.root,title=self.cfg.t('cliPath'),
                filetypes=[('Codex CLI','*codex.exe' if os.name=='nt' else '*codex'),('*','*')])
        except tk.TclError:
            if self.page=='settings' and self.path_entry is path:self.path_entry.focus_set()
            return
        if selected and self.page=='settings' and self.path_entry is path:
            self.vars['client'].set(selected)
            path.xview_moveto(1)
            path.focus_set()

    def select_clock(self,key):
        self.clear_tip()
        self.cfg.clock=key
        self.save()
        if self.page=='zones':
            self.hide()
        else:
            self.clock_button.configure(text=self.clock_caption())

    def clock_caption(self):
        return strings.display(clocks.name(self.cfg.clock,self.cfg.lang))+'  ▾'

    def clock_picker(self,header):
        self.clock_button=tk.Menubutton(header,text=self.clock_caption(),bg=PAPER,fg=MUTED,
              activebackground='#f5ede0',activeforeground=INK,bd=0,relief='flat',padx=2,pady=1,
              font=(FONT,-12),cursor='hand2',takefocus=True)
        menu=tk.Menu(self.clock_button,tearoff=False,bg=PAPER,fg=INK,activebackground=GREEN,
                     activeforeground='white',font=(FONT,-13))
        def fill():
            # Re-evaluate offsets when opened, even if the panel stayed open overnight.
            self.clear_tip()
            menu.delete(0,'end')
            now=time.time()
            keys=list(clocks.QUICK)
            if self.cfg.clock not in keys:keys.insert(2,self.cfg.clock)
            for key in keys:
                name=strings.display(clocks.name(key,self.cfg.lang))
                mark='✓  ' if key==self.cfg.clock else '     '
                menu.add_command(label=mark+name,accelerator=clocks.offset(clocks.instant(now,key)),
                                 command=lambda k=key:self.select_clock(k))
            menu.add_separator()
            menu.add_command(label=self.cfg.t('moreZones'),command=lambda:self.open_panel('zones'))
        fill()
        menu.config(postcommand=fill)
        self.clock_menu=menu
        self.clock_button.config(menu=menu)
        self.hint(self.clock_button,self.cfg.raw('clockTip'))

    def render_zones(self):
        from tkinter import ttk
        cfg=self.cfg
        rows=clocks.catalogue(cfg.lang,time.time())
        title=self.row(pad=(5,4))
        caption=text(title,16,bold=True,text=cfg.t('zones'))
        caption.pack(side=self.start_side)
        self.hint(caption,cfg.raw('clockTip'))
        count=text(title,12,MUTED)
        count.pack(side=self.end_side)
        text(self.frame,13,MUTED,text=cfg.t('zoneQuery'),anchor='e' if self.rtl else 'w').pack(fill='x')
        field=self.row(pad=(4,10))
        query=tk.StringVar(master=self.root)
        entry=self.zone_entry=tk.Entry(field,textvariable=query,bd=4,relief='flat',
                    font=(FONT,-14),highlightcolor=GREEN,highlightbackground=LINE,
                    highlightthickness=1,justify='right' if self.rtl else 'left')
        def clear():
            query.set('')
            entry.focus_set()
        self.link(field,'×',clear,self.end_side)
        entry.pack(side=self.start_side,expand=True,fill='x')
        # Keep the list at a fixed height while typing. Long IDs can also be
        # read in full below the list, without making the panel wider.
        area=self.row()
        style=ttk.Style(self.root)
        style.configure('Zones.Treeview',font=(FONT,-13),rowheight=30,background=PAPER,
                        fieldbackground=PAPER,foreground=INK,borderwidth=0)
        style.map('Zones.Treeview',background=[('selected',GREEN)],foreground=[('selected','white')])
        height=max(4,min(12,(self.root.winfo_screenheight()-340)//30))
        view=self.zone_view=ttk.Treeview(area,columns=('name','key','utc'),show='',
                   selectmode='browse',height=height,style='Zones.Treeview',cursor='hand2')
        for col,width,anchor in (('name',113,'e' if self.rtl else 'w'),('key',178,'w'),('utc',86,'e')):
            view.column(col,minwidth=45,width=width,anchor=anchor)
        if self.rtl:view.configure(displaycolumns=('utc','key','name'))
        bar=ttk.Scrollbar(area,command=view.yview)
        bar.pack(side=self.end_side,fill='y')
        view.config(yscrollcommand=bar.set)
        view.pack(side=self.start_side,expand=True,fill='both')
        for row in rows:
            label=strings.display(row.label)
            ident='' if row.key in ('local','UTC') else row.key
            view.insert('', 'end', iid=row.key,values=(label,ident,row.offset))
        detail=text(self.frame,12,MUTED,anchor='e' if self.rtl else 'w')
        detail.pack(fill='x',pady=4)
        self.separator()
        self.link(self.row(parent=self.footer),cfg.t('back'),self.hide,self.start_side)
        def describe(event=None):
            selected=view.selection()
            if selected:
                key=selected[0]
                value=clocks.name(key,cfg.lang)
                if key not in ('local','UTC'):value+='  ·  '+key
                detail.config(text=strings.display(value))
            else:
                detail.config(text=cfg.t('zoneEmpty'))
        def highlight(key):
            view.focus(key)
            view.selection_set(key)
            view.see(key)
        def refresh(*_):
            hits=clocks.match(rows,query.get())
            view.set_children('',*(r.key for r in hits))
            count.config(text=f'{len(hits)} / {len(rows)}')
            view.yview_moveto(0)
            if hits:
                highlight(cfg.clock if hits is rows else hits[0].key)
            else:
                view.selection_remove(*view.selection())
                view.focus('')
            describe()
        def choose(event):
            key=view.identify_row(event.y) if event.type==tk.EventType.ButtonRelease else view.focus()
            if key and view.selection()==(key,):
                # Let Tk finish its mouse release before destroying the list.
                self.root.after_idle(lambda:self.select_clock(key) if view.winfo_exists() else None)
            return 'break'
        def move(delta):
            key=view.focus()
            if key:
                target=view.next(key) if delta>0 else view.prev(key)
                if target:highlight(target)
            return 'break'
        view.bind('<<TreeviewSelect>>',describe)
        view.bind('<ButtonRelease-1>',choose)
        for target in (entry,view):
            target.bind('<Return>',choose)
            target.bind('<KP_Enter>',choose)
        entry.bind('<Down>',lambda _:move(1))
        entry.bind('<Up>',lambda _:move(-1))
        handler=query.trace_add('write',refresh)
        entry.bind('<Destroy>',lambda _:query.trace_remove('write',handler))
        refresh()
        entry.focus_set()

    def settings(self,draft):
        cfg,t=self.cfg,self.cfg.t
        values,levels=draft if draft else ({},{FIVE:cfg.levels,WEEK:cfg.weekly})
        self.vars={k:tk.BooleanVar(value=values.get(k,getattr(cfg,k))) for k in ('personal','public','updates','motion','five','week','tickets','resume5')}
        if not cfg.warnings and not draft:
            self.vars['five'].set(False)
            self.vars['week'].set(False)
        if not draft:self.login_at_open=startup.enabled()
        self.vars['login']=tk.BooleanVar(value=values.get('login',self.login_at_open))
        self.vars['client']=tk.StringVar(value=values.get('client',cfg.client))
        self.vars['custom']=tk.BooleanVar(value=values.get('custom',cfg.custom))
        self.alert_inputs,self.chips,self.add_buttons,self.canvases,self.window_checks,self.scrolls={},{},{},{},{},{}
        self.recent=self.link(self.header.master,t('history'),self.open_history,self.end_side)
        self.recent.pack_configure(padx=6)
        self.separator()
        personal=self.row(pad=1)
        track=self.switch_row(personal,t('personal'),self.vars['personal'],'hintQuota')
        self.personal_switch=track
        track.config(command=self.source_refresh)
        self.refresh=self.link(personal,t('check'),self.refresh_usage,self.end_side)
        self.refresh.pack_configure(padx=8)
        self.personal_anchor=personal
        self.personal_info=tk.Frame(self.frame,bg=PAPER)
        heading=self.row(parent=self.personal_info)
        self.clock_picker(heading)
        self.personal_hint=text(heading,12,MUTED,wraplength=300,anchor='e' if self.rtl else 'w')
        self.personal_hint.pack(side=self.start_side,fill='x',expand=True)
        self.readings=self.row(self.personal_info)
        self.items['personal']=(None,self.personal_hint,self.readings)
        self.source_picker()
        self.rules_area=tk.Frame(self.frame,bg=PAPER)
        self.rules_area.columnconfigure(0,weight=1)
        tk.Frame(self.rules_area,height=1,bg=LINE).grid(row=0,column=0,sticky='ew',pady=4)
        line=tk.Frame(self.rules_area,bg=PAPER)
        line.grid(row=1,column=0,sticky='ew',pady=(0,4))
        caption=text(line,14,bold=True,text=t('used'))
        caption.pack(side=self.start_side)
        for i,(minutes,key) in enumerate(((FIVE,'five'),(WEEK,'week')),start=2):
            line=tk.Frame(self.rules_area,bg=PAPER)
            line.grid(row=i,column=0,sticky='ew',pady=3)
            check=self.switch_row(line,t(key),self.vars[key],inline=True)
            self.window_checks[minutes]=check
            check.config(command=self.availability)
            add=tk.Button(line,text='+',relief='flat',bg='#e0f1e7',fg=GREEN,font=(FONT,-17,'bold'),
                cursor='hand2',activebackground='#c4e8d5',activeforeground=GREEN,highlightthickness=0,padx=8,pady=1,bd=0)
            add.pack(side=self.end_side,padx=(4,4))
            self.add_buttons[minutes]=self.hint(add,cfg.raw('add'))
            scroll=tk.Frame(line,bg=PAPER)
            scroll.pack(side=self.end_side)
            canvas=self.canvases[minutes]=tk.Canvas(scroll,width=255,height=32,bg=PAPER,highlightthickness=0)
            canvas.pack()
            self.scrolls[minutes]=tk.Scrollbar(scroll,orient='horizontal',width=8,command=canvas.xview)
            canvas.config(xscrollcommand=self.scrolls[minutes].set)
            self.chips[minutes]=tk.Frame(canvas,bg=PAPER)
            canvas.create_window(0,16,anchor='w',window=self.chips[minutes])
            self.build_rules(minutes,levels[minutes])
        self.resume5_row=tk.Frame(self.rules_area,bg=PAPER)
        self.resume5_row.grid(row=4,column=0,sticky='ew',pady=(0,1))
        self.resume5_switch=self.switch_row(self.resume5_row,t('resume5'),self.vars['resume5'],'hintResume5')
        self.ticket_row=tk.Frame(self.frame,bg=PAPER)
        self.switch_row(self.ticket_row,t('tickets'),self.vars['tickets'],'hintTickets')
        self.general_separator=self.separator()
        self.availability()
        for key,hint in [('public','hintPublic'),('updates',None),('motion','hintMotion'),('login','hintLogin')]:
            line=self.row(pad=1)
            switch=self.switch_row(line,t(key),self.vars[key],hint)
            if key=='public':
                switch.config(command=self.paint)
                label=text(line,11,MUTED)
                label.pack(side=self.end_side,padx=5)
                self.hint(label,lambda:cfg.raw('unavailable' if 'public' in self.errors else 'last'))
                self.items[key]=(None,label,None)
        tools=self.row(pad=(5,0))
        self.test=self.link(tools,t('test'),self.demo,self.start_side)
        self.link(tools,t('site'),self.open_site,self.end_side)
        self.update_link=self.link(self.row(),'',self.open_site,self.start_side)
        self.update_link.pack_forget()
        self.warn=text(self.footer or self.frame,12,RED,wraplength=404)
        self.warn.pack(anchor='w')
        line=self.row(parent=self.footer)
        self.apply=button(line,self.apply_settings,True)
        self.apply.config(text=t('save' if cfg.welcome else 'start'))
        self.apply.pack(side=self.end_side)
        if cfg.welcome:
            leave=self.link(line,t('clean'),self.cleanup,self.start_side)
            leave.configure(fg=MUTED)
            self.hint(leave,cfg.raw('hintClean'))
        self.paint()

    def apply_settings(self):
        cfg,t=self.cfg,self.cfg.t
        rules={}
        for period,entries in self.alert_inputs.items():
            if period not in self.visible_periods:
                rules[period]=cfg.levels if period==FIVE else cfg.weekly
                continue
            values={threshold_number(e.get()) for e in entries}
            rules[period]=None if None in values else tuple(sorted(values))
            if not monitor.valid_levels(rules[period]):
                key='five' if period==FIVE else 'week'
                if not self.vars[key].get():
                    rules[period]=cfg.levels if period==FIVE else cfg.weekly
                    continue
                self.warn.config(text=t('invalid'))
                return
        choice=self.vars['client'].get()
        custom=self.vars['custom'].get()
        approval=self.approved_file
        if self.vars['personal'].get():
            if self.discovering and not (cfg.welcome and cfg.personal and self.same_source()):
                self.warn.config(text=t('checking'))
                return
            if custom:
                identity=limits.manual_file(choice)
                if not identity:
                    self.path_entry.focus_set()
                    self.warn.config(text=t('badCli' if choice.strip() else 'noCli'))
                    return
                if identity!=approval and not self.confirm_source(identity[0]):return
                if limits.manual_file(identity[0])!=identity:
                    self.warn.config(text=t('badCli'))
                    return
                approval=identity
                self.vars['client'].set(identity[0])
            elif not choice and not self.detected_path and not self.discovering:
                self.warn.config(text=t('choose' if self.detected else 'noCli'))
                return
            elif choice and not self.same_source():
                if choice not in self.detected:
                    self.warn.config(text=t('notFound'))
                    return
                if not self.confirm_source(choice):return
            if not custom:approval=None
        else:
            # Disabled personal checks never authorize or save a draft path.
            self.vars['client'].set(cfg.client)
            self.vars['custom'].set(cfg.custom)
            approval=None
        first=not cfg.welcome
        draft=copy(cfg)
        draft.levels,draft.weekly=rules[FIVE],rules[WEEK]
        draft.warnings=draft.welcome=True
        draft.position=[self.companion.x,self.companion.y]
        changes=set()
        if self.approved_file!=approval:
            changes.add('personal')
        changed_resume=cfg.resume5!=self.vars['resume5'].get()
        for name,v in self.vars.items():
            if name=='login' or getattr(cfg,name)==v.get():continue
            setattr(draft,name,v.get())
            if name in ('client','custom'):name='personal'
            if name in self.epoch:changes.add(name)
        login=self.vars['login'].get()
        try:
            if not draft.commit(login if login!=self.login_at_open else None):
                self.warn.config(text=t('loginError'))
                return
        except OSError:
            self.warn.config(text=t('saveError'))
            return
        # Existing UI and alert objects share this Options instance.
        vars(cfg).update(vars(draft))
        self.approved_file=approval
        for name in changes:
            self.epoch[name]+=1
            self.errors.pop(name,None)
            if name=='personal':self.reset_personal_ui()
            if name!='updates':self.alerts.reset(name)
            else:self.new_version=None
        if changed_resume:
            self.alerts.resume5_changed()
            self.companion.stop_charge()
        # Reuse the one opted-in read. Starting while it is still in flight
        # hands that read to the monitor without querying a second time.
        trial,self.trial=self.trial,None
        if (trial and cfg.personal and not cfg.client and not cfg.custom
                and 'personal' not in self.pending and not trial.error
                and (not trial.sample_at or time.time()-trial.sample_at<300)):
            self.pending.add('personal')
            trial.promoted=self.epoch['personal']
            if trial.raw is not None:
                self.results.put(('trial',trial,trial.raw,None))
        if first:
            self.hide()
            self.start()
        else:
            self.open_panel()
            for name in changes:self.check(name)

    def paint(self):
        if not self.items:return
        cfg,t=self.cfg,self.cfg.t
        self.clock_labels.clear()
        sample=self.trial or self.alerts
        personal_error=self.trial.error if self.trial else self.errors.get('personal')
        self.source_layout(personal_error)
        active_source=(self.trial is not None or (cfg.personal and self.same_source() and cfg.welcome))
        active_source=active_source and self.vars['personal'].get()
        if active_source:
            if not self.refresh.winfo_manager():self.refresh.pack(side=self.end_side,padx=8)
            if not self.personal_info.winfo_manager():
                self.personal_info.pack(after=self.personal_anchor,fill='x')
        else:
            self.refresh.pack_forget()
            self.personal_info.pack_forget()
        if self.quota_readings() and active_source:
            if not self.clock_button.winfo_manager():self.clock_button.pack(side=self.end_side,before=self.personal_hint)
        else:self.clock_button.pack_forget()
        waiting=(not sample.sample_at and not sample.error) if self.trial else 'personal' in self.pending
        self.refresh.config(state='disabled' if waiting else 'normal')
        if self.cfg.updates and self.new_version:
            self.update_link.config(text=t('get')+' ResetKitty '+self.new_version+' ↗')
            self.update_link.pack(side=self.start_side,pady=(0,7))
        else:self.update_link.pack_forget()
        for name,(_,detail,bars) in self.items.items():
            enabled=self.vars[name].get()
            active=active_source if name=='personal' else (enabled and getattr(cfg,name) and cfg.welcome)
            error=personal_error if name=='personal' else self.errors.get(name)
            color=MUTED
            if not active:label=''
            elif error:
                color=RED
                label='!' if name=='public' else t('missing' if error=='missing' else 'network')
            elif name=='personal' and sample.sample_at and not sample.windows and not waiting:
                label='—'
            elif name=='public' and self.alerts.feed.checked:
                label=''
            elif name=='personal' and sample.windows:
                label=t('remaining')+('  ·  '+t('checking') if waiting else '')
            else:label=t('checking')
            detail.config(text=label,fg=color)
            if name=='personal' and active and not waiting and not error and sample.windows:
                self.timed_text(detail,lambda:t('remaining')+'   ·   '+t('updated')+' '+relative_time(cfg,time.time()-sample.sample_at))
            if name=='public' and active and name not in self.errors and self.alerts.feed.checked:
                self.timed_text(detail,lambda:relative_time(cfg,time.time()-self.alerts.feed.checked))
            if bars:
                self.eyes.clear()
                for child in bars.winfo_children():child.destroy()
                if active and not error:
                    for window in self.quota_readings():
                        used,minutes=window['used'],window['minutes']
                        remaining=100-used
                        stale=window['resets']<=time.time()
                        muted=stale or self.usage(window)[3]==pet.MUTED_BAR
                        ink='#77797d' if muted else INK
                        line=self.row(parent=bars,pad=(0,2))
                        name_label=text(line,14,ink,bold=True,text=cfg.interval(minutes),width=10,anchor='e' if self.rtl else 'w')
                        name_label.pack(side=self.start_side)
                        if minutes in (FIVE,WEEK):self.eye(line,minutes)
                        amount=text(line,15,ink,bold=True,text='—' if stale else f'{remaining}%',anchor='e',width=6)
                        amount.pack(side=self.end_side)
                        hint=lambda n=minutes:self.quota_hint(n)
                        if stale:
                            bar=text(line,12,MUTED,text=t('waiting'))
                        else:
                            bar=tk.Canvas(line,bg='#e4e4e5' if muted else LINE,width=203,height=9,highlightthickness=0)
                            mood=monitor.pose(used,cfg.rules(minutes))
                            color=pet.MUTED_BAR if muted else RED if mood in ('empty','low') else '#de882e' if mood=='grumpy' else GREEN
                            x=round(203*remaining/100)
                            bar.create_rectangle(203-x if self.rtl else 0,0,203 if self.rtl else x,9,fill=color,outline='')
                        bar.pack(side=self.start_side,padx=5)
                        for widget in (line,name_label,bar,amount):
                            self.hint(widget,hint)
                    estimate=None if self.trial else self.pace_text()
                    if estimate:
                        line=self.row(parent=bars,pad=(0,4))
                        summary=text(line,13,ORANGE,text='  ·  '.join(estimate),wraplength=394,cursor='hand2')
                        summary.pack(side=self.start_side)
                        self.hint(summary,cfg.raw('hintEstimate'))
                        summary.bind('<Button-1>',self.speak_pace)
                    count=getattr(sample.windows,'credit_count',None)
                    if count:
                        expiries=getattr(sample.windows,'expiries',())
                        line=text(bars,13,MUTED,wraplength=396)
                        line.pack(anchor='e' if self.rtl else 'w',pady=(0,4))
                        def ticket_info():
                            label=t('ticket')+f' × {count}'
                            if expiries and min(expiries)-time.time()<366*86400:
                                label+='  ·  '+relative_time(cfg,min(expiries)-time.time(),future=True)
                            return label
                        self.timed_text(line,ticket_info)
        self.availability()
        self.draw_header()

    def pace_text(self):
        points=self.alerts.estimate
        if (not self.cfg.personal or not points or 'personal' in self.errors
                or not 0<=time.time()-self.alerts.sample_at<=600
                or any(w['used']>=100 for w in self.alerts.windows.values())):
            return None
        n=min(points,key=points.get)
        w=next((w for w in self.alerts.windows.values() if w['minutes']==n),None)
        if w is None or w['resets']<=time.time():return None
        h,m=divmod(points[n],60)
        hour,minute=(' 小时',' 分钟') if self.cfg.zh else ('h','m')
        duration=' '.join(f'{value}{unit}' for value,unit in ((h,hour),(m,minute)) if value)
        return (self.cfg.interval(n)+' · '+self.cfg.t('remaining'), self.cfg.t('estimate')+' '+duration)

    def speak_pace(self,event=None):
        self.clear_tip()
        estimate=self.pace_text()
        if estimate and self.popup is None:self.display_notice(*estimate)

    def start(self):
        if self.started:return
        self.started=True
        def cycle(key,ms):
            if key=='personal':self.next_personal_poll=time.time()+ms/1000
            self.check(key)
            self.root.after(ms,cycle,key,ms)
        for key,ms in [('personal',300000),('public',60000),('updates',86400000)]:
            cycle(key,ms)

    def check(self,only=None):
        if not self.cfg.welcome:return
        for name in self.epoch:
            if (only and only!=name) or not getattr(self.cfg,name) or name in self.pending:continue
            if name=='personal' and self.cfg.custom and not self.approved_file:continue
            self.pending.add(name)
            threading.Thread(target=self.work,args=(name,self.epoch[name]),daemon=True).start()
        self.paint()

    def work(self,key,version):
        try:
            if key=='public':data=monitor.read_feed(self.site)
            elif key=='updates':data=monitor.read_version(self.site)
            elif key=='trial':data=limits.read_limits()
            elif self.cfg.custom:
                if not self.approved_file:raise RuntimeError('missing')
                data=limits.read_limits(self.cfg.client,approval=self.approved_file)
            elif self.cfg.client:data=limits.read_limits(self.cfg.client)
            else:data=limits.read_limits()
            self.results.put((key,version,data,None))
        except Exception as exc:
            self.results.put((key,version,None,'missing' if exc.args==('missing',) else 'unavailable'))

    def drain(self):
        while True:
            try:key,version,data,err=self.results.get_nowait()
            except queue.Empty:break
            stamp=int(time.time())
            if key=='trial':
                trial=version
                if trial.promoted is None:
                    if trial is self.trial:
                        trial.error=err
                        if not err:
                            trial.sample_at=stamp
                            trial.raw=data
                            trial.windows=Alerts(self.cfg,self.site).current_windows(data,trial.sample_at)
                        self.paint()
                        self.companion.refresh_badges()
                    continue
                stamp=trial.sample_at or stamp
                key,version='personal',trial.promoted
            self.pending.discard(key)
            probe=key=='personal' and self._probing5
            if probe:self._probing5=False
            if version!=self.epoch[key]:
                self.check(key)
                continue
            if key=='personal':
                self.companion.stop_charge()
            if err:
                # One early retry after a transient network failure.
                if err!='missing' and key=='personal' and not probe and key not in self.errors:
                    self.root.after(45000,lambda:self.check('personal') if 'personal' in self.errors else None)
                if key=='personal':self.clear_tip()
                self.errors[key]=err
            elif key=='updates':
                self.errors.pop(key,None)
                if monitor.newer(data,VERSION):
                    self.new_version=data
                    if data!=self.cfg.notified:
                        self.cfg.notified=data
                        self.save()
                        self.show(self.cfg.t('new')+'  '+data,
                                  self.cfg.t('manual'))
            else:
                try:
                    if key=='personal' and self.alerts.sample_at and getattr(data,'account_id',None)!=self.alerts.account_id:
                        self.reset_personal_ui()
                    messages=self.alerts.accept(key,data,stamp)
                    if key=='personal':
                        self.clear_tip()
                        self.next_expiry=min((w['resets'] for w in self.alerts.windows.values()),default=None)
                    self.errors.pop(key,None)
                    if key=='personal':
                        if self.alerts.refilled==FIVE:
                            self.celebrate=0
                            self.companion.charge()
                        elif self.alerts.refilled==WEEK:
                            self.celebrate=time.monotonic()+14
                    for msg in messages:self.show(*msg)
                except (ValueError,TypeError,OverflowError):
                    self.errors[key]='unavailable'
            self.paint()
        # Reuse the UI timer and ordinary worker; no extra scheduling loop.
        if (self.started and self.cfg.welcome and 'personal' not in self.pending
                and 'personal' not in self.errors and (not self.cfg.custom or self.approved_file)
                and self.alerts.claim_short_check(time.time(),self.next_personal_poll)):
            self._probing5=True
            self.check('personal')
        # Expiry itself only invalidates a row, never infers recovery.
        if getattr(self,'next_expiry',None) is not None and time.time()>=self.next_expiry:
            self.clear_tip()
            self.next_expiry=min((w['resets'] for w in self.windows()),default=None)
            self.paint()
        flag=self.cfg.home/'raise'
        if flag.exists():
            flag.unlink(missing_ok=True)
            if self.tray is not None:self.restore_tray()
            if self.root.state()=='withdrawn':
                self.open_panel()
            else:
                self.root.deiconify()
                self.root.lift()
        self.root.after(350,self.drain)

    def demo(self):
        self.celebrate=time.monotonic()+6
        if self.popup is None:
            self.display_notice('ResetKitty · '+self.cfg.t('test'),self.cfg.t('demo'))

    def reset_personal_ui(self):
        self.next_expiry=None
        self.clear_tip()
        self.celebrate=0
        self.companion.stop_charge()
        self.clear_history()
        self.notices.clear()
        if self.popup is not None:
            self.popup.destroy()
            self.popup=None

    def show(self,title,body):
        self.history.appendleft((time.time(),title,body))
        if self.page=='history' and self.root.state()=='normal':
            self.open_history()
        if self.popup is not None:
            self.notices.append((title,body))
            return
        self.display_notice(title,body)

    def display_notice(self,title,body):
        def dismiss():
            if self.popup is not pop:return
            self.popup=None
            pop.destroy()
            if self.notices:self.display_notice(*self.notices.pop(0))
        pop=pet.cloud(self,title,self.notice_text(body),dismiss)
        self.popup=pop

    def open_site(self):
        # Do not let an update response supply a URL, executable or command.
        threading.Thread(target=webbrowser.open,args=(self.site+'/',),daemon=True).start()

    def tray_key(self):
        return 'macTray' if sys.platform=='darwin' else 'tray'

    def make_tray(self):
        if sys.platform.startswith('linux'):
            if __package__:from . import tray_x11 as backend
            else:import tray_x11 as backend
        else:
            if __package__:from . import tray_native as backend
            else:import tray_native as backend
        return backend.create(self.root,self.restore_tray)

    def to_tray(self):
        if not self.cfg.welcome or self.tray is not None or self.tray_busy:return
        self.tray_busy=True
        self.clear_tip()
        try:
            try:icon=self.make_tray()
            except Exception:icon=None
            if icon is None:
                self.show('ResetKitty',self.cfg.t('trayFail'))
                return
            # The desktop stays reachable until the shell acknowledges the icon.
            self.tray=icon
            self.root.withdraw()
            self.companion.win.withdraw()
        finally:
            self.tray_busy=False

    def restore_tray(self):
        if self.tray is None:return
        icon,self.tray=self.tray,None
        try:icon.close()
        finally:
            self.companion.paint()
            self.companion.win.deiconify()
            self.companion.win.lift()
            if self.page in ('settings','history','zones'):
                self.root.deiconify()
                self.root.lift()

    def wheel_size(self,direction):
        if not self.cfg.welcome or self.tray is not None:return
        size=self.companion.scale+direction*25
        if size in SIZES:self.set_scale(size)
        return 'break'

    def bring_settings(self):
        if self.page in ('history','zones'):self.hide()
        elif self.page=='settings':self.root.deiconify();self.root.lift()
        else:self.open_panel()

    def menu(self,event):
        if __package__:from . import popup
        else:import popup
        self.clear_tip()
        return popup.show(self,event)

    def cleanup(self):
        t=self.cfg.t
        root=recycle.portable(self.cfg.home)
        prompt=t('trashConfirm')+'\n\n'+str(root) if root else t('confirm')
        if not messagebox.askokcancel(t('clean'),prompt,parent=self.root,default='cancel'):return
        # Recheck before removing any state in case the app changed during confirmation.
        if root and recycle.portable(self.cfg.home)!=root:
            messagebox.showwarning('ResetKitty',t('folderChanged'),parent=self.root)
            return
        try:
            startup.change(False)
            for name in ('options.json','options.tmp','raise'):
                (self.cfg.home/name).unlink(missing_ok=True)
        except (ValueError,OSError):
            messagebox.showerror('ResetKitty',t('cleanError'),parent=self.root)
            return
        self.removal=root
        self.cleaned=True
        # Let the button release finish before tearing down its bound widgets.
        self.root.after_idle(self.quit)

    def quit(self):
        self.clear_tip()
        if self.tray is not None:
            icon,self.tray=self.tray,None
            icon.close()
        self.companion.close()
        # A system Trash dialog may pump events after the main window closes.
        for timer in self.root.tk.call('after','info'):
            self.root.tk.call('after','cancel',timer)
        self.root.destroy()


def launch(home,site,session=False):
    global FONT
    root=tk.Tk()
    root.withdraw()
    FONT={'aqua':'Helvetica Neue','win32':'Segoe UI'}.get(root.tk.call('tk','windowingsystem'),'Noto Sans CJK SC')
    if FONT not in font.families():FONT=font.nametofont('TkDefaultFont').actual()['family']
    cfg=Options(home)
    if session:
        cfg.zh=True
        cfg.personal=True
    window=Window(root,cfg,site)
    root.mainloop()
    return getattr(window,'cleaned',False),window.removal,cfg.lang


def main(session=False):
    os.umask(0o077)
    home=state_folder()
    source=HERE/'origin.txt'
    try:
        if '/AppTranslocation/' in str(HERE):
            raise PermissionError('Move to a writable folder')
        home.mkdir(mode=0o700,parents=True,exist_ok=True)
        site=monitor.origin(source.read_text('ascii').strip()) if source.exists() else monitor.DEFAULT
        cleaned=False
        with instance(home) as first:
            if first:cleaned,approved,lang=launch(home,site,session)
        if cleaned:
            try:
                (home/'instance.lock').unlink(missing_ok=True)
                home.rmdir()
            except OSError:
                # Keep unknown files, including anything created by another process.
                messagebox.showwarning('ResetKitty',strings.display(strings.STRINGS['cleanError'][lang])+'\n\n'+str(home))
                return
            if approved and not recycle.finish(home,approved):
                messagebox.showwarning('ResetKitty',strings.display(strings.STRINGS['trashFailed'][lang])+'\n\n'+str(approved))
    except (OSError,ValueError):
        if '--startup' not in sys.argv:
            messagebox.showerror('ResetKitty',strings.display(strings.STRINGS['saveError'][strings.system_language()]))


if __name__=='__main__':
    main()
