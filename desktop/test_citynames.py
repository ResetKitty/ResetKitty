"""City labels are local strings and never require a running desktop."""
from pathlib import Path
import unittest

from resetkitty import citynames, strings


class CityNamesTest(unittest.TestCase):
    def test_chinese_and_english_for_zone_tab(self):
        # Verify the complete bundled set even on systems without a local tzdb.
        self.assertGreaterEqual(len(citynames._NAMES), 418)
        for key in citynames._NAMES:
            with self.subTest(key=key):
                zh = citynames.name(key, 'zh')
                en = citynames.name(key, 'en')
                self.assertRegex(zh, r'[\u4e00-\u9fff]')
                self.assertRegex(en, r'[A-Za-z]')
                self.assertNotIn('_', en)
                self.assertIn(zh, citynames.aliases(key))
                self.assertIn(en, citynames.aliases(key))
        path = Path('/usr/share/zoneinfo/zone.tab')
        if path.is_file():
            listed = {line.split()[2] for line in path.read_text(encoding='utf-8').splitlines()
                      if line.strip() and not line.startswith('#')}
            self.assertFalse(listed.difference(citynames._NAMES))

    def test_primary_labels_and_search(self):
        for key, en, zh, synonyms in [
            ('Asia/Shanghai', 'Beijing', '北京', ['Shanghai', '上海', '深圳', 'Guangzhou']),
            ('Asia/Kolkata', 'New Delhi', '新德里', ['Kolkata', 'Mumbai', '加尔各答', '孟买']),
            ('America/Los_Angeles', 'Los Angeles', '洛杉矶', ['San Francisco', '旧金山', 'Seattle']),
            ('America/New_York', 'New York', '纽约', ['Boston', 'Washington']),
            ('America/Sao_Paulo', 'São Paulo', '圣保罗', ['Sao Paulo']),
            ('Europe/Kyiv', 'Kyiv', '基辅', ['Kiev']),
            ('Asia/Taipei', 'Taipei', '台北', ['臺北']),
        ]:
            with self.subTest(key=key):
                self.assertEqual(citynames.name(key, 'en'), en)
                self.assertEqual(citynames.name(key, 'zh'), zh)
                for word in synonyms:
                    self.assertIn(word, citynames.aliases(key))

    def test_no_utc_offset_aliasing(self):
        # Matching offsets today do not imply the same regional time rules.
        self.assertNotIn('Hong Kong', citynames.aliases('Asia/Shanghai'))
        self.assertNotIn('Phoenix', citynames.aliases('America/Denver'))
        self.assertNotIn('Vancouver', citynames.aliases('America/Los_Angeles'))

    def test_major_cities_and_raw_localised_labels(self):
        for key in ('Asia/Shanghai', 'Asia/Tokyo', 'America/Los_Angeles',
                    'Europe/London', 'Asia/Kolkata', 'Australia/Sydney'):
            for lang in strings.LANGS:
                label = citynames.name(key, lang)
                self.assertTrue(label.strip())
                self.assertIn(label, citynames.aliases(key))
        self.assertEqual(citynames.name('Europe/London', 'ar'), 'لندن')
        self.assertEqual(citynames.name('Asia/Tokyo', 'ja'), '東京')
        self.assertEqual(citynames.name('America/New_York', 'ko'), '뉴욕')
        self.assertEqual(citynames.name('Europe/London', 'pt'), 'Londres')
        self.assertEqual(citynames.name('Europe/Berlin', 'es'), 'Berlín')
        self.assertEqual(citynames.name('Europe/Vienna', 'de'), 'Wien')
        self.assertEqual(citynames.name('Europe/Rome', 'fr'), 'Rome')

    def test_fallback(self):
        self.assertEqual(citynames.name('Region/North/Future_City', 'zh'), 'Future City')
        self.assertEqual(citynames.name('Asia/Shanghai', 'other'), 'Beijing')
        self.assertIn('Future City', citynames.aliases('Region/North/Future_City'))


if __name__ == '__main__':
    unittest.main()
