"""Exercise the bundled regions without a real clock, network, or user profile."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import unittest
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from resetkitty import zonepack


SYSTEM = Path('/usr/share/zoneinfo')


class ZonePackTests(unittest.TestCase):
    def test_index_and_every_bundled_zone(self):
        self.assertRegex(zonepack.VERSION, r'^\d{4}[a-z]+$')
        self.assertEqual(zonepack.ZONES, tuple(sorted(set(zonepack.ZONES))))
        self.assertGreater(len(zonepack.ZONES), 400)
        for key in ('UTC', 'local', 'No/Such_Zone', '../../etc/passwd'):
            self.assertNotIn(key, zonepack.ZONES)
            with self.assertRaises(ZoneInfoNotFoundError):
                zonepack.zone(key)
        at = datetime(2026, 12, 31, 12, tzinfo=timezone.utc)
        for key in zonepack.ZONES:
            with self.subTest(key=key):
                tz = zonepack.zone(key)
                self.assertEqual(tz.key, key)
                self.assertIsNotNone(at.astimezone(tz).utcoffset())
                self.assertIs(tz, zonepack.zone(key))

    def test_dst_gap_and_fold(self):
        la = zonepack.zone('America/Los_Angeles')
        spring = datetime(2026, 3, 8, 10, tzinfo=timezone.utc)
        fall = datetime(2026, 11, 1, 9, tzinfo=timezone.utc)
        self.assertEqual((spring-timedelta(minutes=1)).astimezone(la).strftime('%H:%M'), '01:59')
        self.assertEqual(spring.astimezone(la).strftime('%H:%M'), '03:00')
        self.assertEqual((fall-timedelta(minutes=1)).astimezone(la).fold, 0)
        self.assertEqual(fall.astimezone(la).fold, 1)
        self.assertEqual(fall.astimezone(la).utcoffset(), timedelta(hours=-8))

    def test_fractional_offsets(self):
        at = datetime(2026, 1, 2, 12, tzinfo=timezone.utc)
        for key, minutes in [('Asia/Kolkata', 330), ('Asia/Kathmandu', 345),
                             ('Australia/Eucla', 525), ('America/St_Johns', -210),
                             ('Pacific/Chatham', 825)]:
            with self.subTest(key=key):
                offset = at.astimezone(zonepack.zone(key)).utcoffset()
                self.assertEqual(offset, timedelta(minutes=minutes))

    def test_against_installed_tzif_when_same_version(self):
        version = SYSTEM/'tzdata.zi'
        table = SYSTEM/'zone.tab'
        if not version.exists() or not table.exists():
            self.skipTest('No system TZif reference on this machine')
        if version.read_text().splitlines()[0] != '# version '+zonepack.VERSION:
            self.skipTest('Installed tzdb version differs from the bundled snapshot')
        expected = sorted(line.split()[2] for line in table.read_text().splitlines()
                          if line and not line.startswith('#'))
        self.assertEqual(list(zonepack.ZONES), expected)
        for key in expected:
            with self.subTest(key=key):
                with (SYSTEM/key).open('rb') as stream:
                    reference = ZoneInfo.from_file(stream, key=key)
                packed = zonepack.zone(key)
                for year in (1990, 2026, 2040):
                    for month in (1, 4, 7, 10):
                        at = datetime(year, month, 15, 12, tzinfo=timezone.utc)
                        a, b = at.astimezone(reference), at.astimezone(packed)
                        self.assertEqual((a.utcoffset(), a.dst(), a.tzname()),
                                         (b.utcoffset(), b.dst(), b.tzname()))


if __name__ == '__main__':
    unittest.main()
