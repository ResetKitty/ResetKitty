"""Offline quota time display. Stored preferences are IANA IDs, never offsets."""
from datetime import datetime, timezone
from typing import NamedTuple
import re
import unicodedata

if __package__:
    from . import citynames, strings, zonepack
else:
    import citynames, strings, zonepack

QUICK = ('local', 'UTC', 'Asia/Shanghai', 'Asia/Hong_Kong', 'Asia/Taipei',
         'Asia/Singapore', 'Asia/Tokyo', 'America/Los_Angeles', 'America/New_York',
         'Europe/London', 'Europe/Paris', 'Australia/Sydney')
KEYS = frozenset(('local', 'UTC', *zonepack.ZONES))


def name(key, lang):
    if key == 'local':
        return strings.STRINGS['local'][lang]
    if key == 'UTC':
        return 'UTC'
    return citynames.name(key, lang)


def instant(stamp, key):
    # Convert each timestamp independently, including across a DST boundary.
    zone = None
    if key == 'UTC':
        zone = timezone.utc
    elif key != 'local' and key in KEYS:
        zone = zonepack.zone(key)
    return datetime.fromtimestamp(stamp, timezone.utc).astimezone(zone)


def offset(value):
    code = value.strftime('%z')
    return 'UTC' + code[:3] + ':' + code[3:5]


def stamp_text(stamp, clock):
    try:
        value = instant(stamp, clock)
        return value.strftime('%m-%d %H:%M') + '  ' + offset(value)
    except (ValueError, OverflowError, OSError):
        return '—'


def normal(text):
    text = unicodedata.normalize('NFKD', text.casefold()).replace('_', ' ').replace('−', '-')
    return ' '.join(''.join(c for c in text if not unicodedata.combining(c)).split())


class Row(NamedTuple):
    key: str
    label: str
    offset: str
    terms: str


def catalogue(lang, stamp):
    # Build only on the search page. The pet never loops through all the zones.
    rows = {}
    for key in ('local', 'UTC', *zonepack.ZONES):
        label = name(key, lang)
        aliases = citynames.aliases(key) if key not in ('local', 'UTC') else ''
        terms = normal(' '.join((key, label, aliases)))
        rows[key] = Row(key, label, offset(instant(stamp, key)), terms)
    first = [rows.pop(k) for k in QUICK]
    return first + sorted(rows.values(), key=lambda r: r.key)


def match(rows, query):
    q = normal(query)
    if not q:
        return rows
    # Match the whole signed offset, including quarter-hour regions. Offsets
    # are only a search criterion. Selection always keeps the region's rules.
    signed = re.fullmatch(r'(?:(?:utc|gmt)\s*)?([+-])\s*(\d{1,2})(?::?(\d\d))?', q)
    if signed:
        sign, hours, minutes = signed.groups()
        wanted = 'UTC' + sign + hours.zfill(2) + ':' + (minutes or '00')
        return [r for r in rows if r.key != 'local' and r.offset == wanted]
    return [r for r in rows if q in r.terms]
