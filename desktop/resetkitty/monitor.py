"""Local comparisons. No personal counters are persisted or sent to the tracker."""
from datetime import date
import json
from pathlib import Path
import re
import urllib.request

DEFAULT = 'http://127.0.0.1:18764'
HOST_STATE = Path.home() / '.local' / 'share' / 'tibo-watch'


def origin(value):
    """Accept only a bare public HTTPS origin or a local tracker."""
    if not re.fullmatch(r'(?:https://(?:[A-Za-z0-9-]+\.)+[A-Za-z0-9-]+(?::\d{1,5})?|http://127\.0\.0\.1:\d{1,5})', value):
        raise ValueError('Invalid tracker URL')
    return value


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(site, path):
    handlers = [NoRedirect()]
    url = origin(site) + path
    if url.startswith('http://127.0.0.1:'):
        handlers.append(urllib.request.ProxyHandler({}))
    with urllib.request.build_opener(*handlers).open(url, timeout=8) as response:
        if response.status != 200 or response.headers.get_content_type() != 'application/json':
            raise ValueError('Invalid tracker reply')
        payload = response.read(32769)
    if len(payload) > 32768:
        raise ValueError('Tracker reply too large')
    return json.loads(payload)


def delivered(item, base=HOST_STATE):
    """Avoid repeating a local operator alert already sent by the Kasm monitor."""
    try:
        ids = json.loads((base / 'desktop-delivered.json').read_text('utf8'))
        return isinstance(ids, list) and item['id'] in ids
    except (OSError, ValueError):
        return False


class Confirmed:
    """Establish a quiet baseline. An old post can be newly confirmed later."""
    def __init__(self):
        self.checked = None
        self.seen = {}

    def compare(self, data, now):
        if not isinstance(data, dict) or type(data.get('checked')) is not int:
            raise ValueError('Invalid check')
        checked, events = data['checked'], data.get('events')
        if (not now - 900 <= checked <= now + 30 or
                (self.checked is not None and checked < self.checked) or
                not isinstance(events, list) or len(events) > 100):
            raise ValueError('Stale or invalid feed')
        updates = []
        fresh = {key: ts for key, ts in self.seen.items() if now - ts < 2 * 86400}
        for item in events:
            if (not isinstance(item, dict) or set(item) != {'id', 'ts', 'day'} or
                    not isinstance(item.get('id'), str) or not re.fullmatch('[0-9]{18,20}', item['id']) or
                    type(item.get('ts')) is not int or not now - 86500 < item['ts'] <= now + 30 or
                    not isinstance(item.get('day'), str) or
                    date.fromisoformat(item['day']).isoformat() != item['day']):
                raise ValueError('Invalid confirmed event')
            if self.checked is not None and item['id'] not in fresh:
                updates.append(item)
            fresh[item['id']] = now
        self.seen = fresh
        self.checked = checked
        return updates


def gains(before, after):
    """Notify only about observed availability changes within comparable buckets."""
    result = []
    for key in ('primary', 'secondary'):
        previous, current = before.get(key), after.get(key)
        if not previous or not current or previous['minutes'] != current['minutes']:
            continue
        if previous['used'] > current['used']:
            result.append((current['minutes'], 100-previous['used'], 100-current['used']))
    return result


def read_feed(site):
    return fetch(site, '/api/resets')


def read_version(site):
    data=fetch(site,'/api/version')
    if not isinstance(data, dict) or not isinstance(data.get('version'),str):
        raise ValueError('Invalid version')
    return data['version']


def newer(value, current):
    return (isinstance(value,str) and re.fullmatch(r'[0-9]{1,4}(\.[0-9]{1,4}){2}', value) is not None
            and tuple(map(int,value.split('.'))) > tuple(map(int,current.split('.'))))


def valid_levels(levels):
    return (isinstance(levels,(tuple,list)) and len(levels)<=100 and
            all(type(v) is int and 1<=v<=100 for v in levels)
            and all(a<b for a,b in zip(levels,levels[1:])))


def pose(used,levels):
    if used is None:return 'sleep'
    if used>=100:return 'empty'
    if len(levels)>1 and used>=levels[-1]:return 'low'
    if len(levels)==1 and used>=max(95,levels[0]):return 'low'
    if not levels and used>=95:return 'low'
    if used>=(levels[0] if levels else 80):return 'grumpy'
    if used>=50:return 'idle'
    return 'excited'


class Pace:
    """Short, in-memory linear estimates for steady consumption only."""

    def __init__(self):
        self._history = {}

    def update(self, windows, now):
        estimates = {}
        previous, self._history = self._history, {}
        if getattr(windows, 'allowed', None) is False:
            return estimates

        durations = [row['minutes'] for row in windows.values()]
        for name, row in windows.items():
            minutes, reset, used = row['minutes'], row['resets'], row['used']
            if reset <= now or used >= 100 or durations.count(minutes) != 1:
                continue
            key = (name, minutes, reset)
            points = previous.get(key, [])
            # Discard discontinuities, including a laptop sleeping through two polls.
            if points and (not 0 < now - points[-1][0] <= 12 * 60 or used < points[-1][1]):
                points = []
            if points and now - points[-1][0] < 60:
                # A manual refresh cannot add evidence of a trend. Keep the last
                # estimate only if the counter is unchanged.
                self._history[key] = points
                if points[-1][1] != used:
                    continue
            else:
                points = points[-5:] + [(now, used)]
                self._history[key] = points
            elapsed = points[-1][0] - points[0][0]
            spent = used - points[0][1]
            if len(points) < 4 or elapsed < 600 or spent < 4:
                continue
            rates = [(b - a) / (end - start)
                     for (start, a), (end, b) in zip(points, points[1:])]
            if min(rates) <= 0 or max(rates) > 3 * min(rates):
                continue
            seconds = (100 - used) * elapsed / spent
            # Never extrapolate past the scheduled refresh or many hours ahead.
            if seconds < reset - now and seconds <= 6 * 3600:
                estimates[minutes] = max(1, round(seconds / 60))
        return estimates
