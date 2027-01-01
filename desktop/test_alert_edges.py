"""Offline quota regressions. No Tk root, home directory, CLI or network required."""
import unittest

from resetkitty import app, limits


NOW = 1_900_000_000
FIVE = 300
WEEK = 10_080


def row(minutes, used, deadline):
    return {"windowDurationMins": minutes, "usedPercent": used, "resetsAt": deadline}


class AlertEdges(unittest.TestCase):
    def setUp(self):
        # Use the real period and label logic without loading a preferences file.
        self.cfg = app.Options.__new__(app.Options)
        self.cfg.lang = "en"
        self.cfg.personal = self.cfg.warnings = True
        self.cfg.five = self.cfg.week = self.cfg.show5 = self.cfg.show7 = True
        self.cfg.levels = self.cfg.weekly = (80, 95)
        self.cfg.tickets = False
        self.alerts = app.Alerts(self.cfg, "https://tracker.invalid")
        self.view = app.Window.__new__(app.Window)
        self.view.cfg, self.view.alerts, self.view.errors = self.cfg, self.alerts, {}

    def accept(self, offset, account="synthetic", **periods):
        now = NOW + offset
        payload = {"accountId": account, "ordinaryUsageAllowed": True,
                   "rateLimitsByLimitId": {"codex": {"limitId": "codex", **periods}}}
        snapshot = limits._windows(payload, now=now)
        # read_limits does not send an empty parse to the alert engine.
        return self.alerts.accept("personal", snapshot, now) if snapshot else []

    def test_expired_first_sample_is_not_current_usage(self):
        notices = self.accept(0, primary=row(FIVE, 98, NOW - 1), secondary=row(WEEK, 99, NOW))
        self.assertEqual(notices, [])
        self.assertEqual(self.view.badge_rows(), [])

    def test_expired_period_does_not_hide_a_fresh_period(self):
        notices = self.accept(0, primary=row(FIVE, 99, NOW - 1), secondary=row(WEEK, 45, NOW + 3600))
        self.assertEqual(notices, [])
        self.assertEqual([badge[1] for badge in self.view.badge_rows()], [55])

    def check_replay(self, previous_deadline):
        next_deadline = NOW + 604800
        old = row(WEEK, 98, previous_deadline)
        first = self.accept(0, secondary=old)
        self.assertEqual([title for title, _ in first], [self.cfg.t("usageAlert")])
        refill = self.accept(300, secondary=row(WEEK, 1, next_deadline))
        self.assertEqual([title for title, _ in refill], [self.cfg.t("refill" if previous_deadline<=NOW+300 else "weeklyBalance")])
        self.assertTrue(self.alerts.refilled)
        replay = self.accept(600, secondary=old)
        # The next valid reading has moved by one point. Deduplicating only
        # exact (deadline, before, after) tuples cannot catch a false refill.
        current = self.accept(900, secondary=row(WEEK, 2, next_deadline))
        self.assertEqual((replay, current), ([], []))
        self.assertFalse(self.alerts.refilled)
        self.assertEqual([badge[1] for badge in self.view.badge_rows()], [98])

    def test_expired_weekly_snapshot_cannot_repeat_alert_or_celebration(self):
        self.check_replay(NOW + 120)

    def test_earlier_still_future_weekly_deadline_cannot_roll_back_baseline(self):
        self.check_replay(NOW + 3600)

    def test_earlier_deadline_is_valid_after_account_change(self):
        self.accept(0, secondary=row(WEEK, 55, NOW + 604800))
        second = self.accept(300, account="other", secondary=row(WEEK, 21, NOW + 3600))
        self.assertEqual(second, [])
        self.assertEqual([badge[1] for badge in self.view.badge_rows()], [79])

    def test_unknown_periods_do_not_bypass_both_disabled_switches(self):
        self.cfg.five = self.cfg.week = False
        notices = self.accept(0, primary=row(15, 96, NOW + 800), secondary=row(1440, 96, NOW + 7200))
        self.assertEqual(notices, [])

    def test_duplicate_periods_cannot_produce_conflicting_badges(self):
        self.accept(0, primary=row(WEEK, 98, NOW + 3600), secondary=row(WEEK, 1, NOW + 7200))
        self.assertLessEqual(len(self.view.badge_rows()), 1)

    def test_ambiguous_weekly_pair_cannot_trigger_refill(self):
        self.accept(0, primary=row(WEEK, 76, NOW + 3600))
        notices = self.accept(300, primary=row(WEEK, 2, NOW + 3600), secondary=row(WEEK, 76, NOW + 7200))
        self.assertEqual(notices, [])
        self.assertFalse(self.alerts.refilled)

    def test_missing_account_never_confirms_a_personal_refill(self):
        self.accept(0, account=None, secondary=row(WEEK, 76, NOW + 3600))
        notices = self.accept(300, account=None, secondary=row(WEEK, 2, NOW + 3600))
        self.assertEqual(notices, [])
        self.assertFalse(self.alerts.refilled)
        self.assertEqual([badge[1] for badge in self.view.badge_rows()], [98])

    def test_replayed_weekly_sample_does_not_affect_current_five_hour_alert(self):
        self.accept(0, primary=row(FIVE, 75, NOW + 5100), secondary=row(WEEK, 45, NOW + 7200))
        messages = self.accept(300, primary=row(FIVE, 89, NOW + 5100), secondary=row(WEEK, 98, NOW + 3600))
        self.assertEqual(len(messages), 1)
        self.assertIn('89%', messages[0][1])
        self.assertNotIn('98%', messages[0][1])
        self.assertEqual([b[1] for b in self.view.badge_rows()], [11])
        current = self.accept(600, secondary=row(WEEK, 1, NOW + 7200))
        self.assertEqual([title for title, body in current], [self.cfg.t("weeklyBalance")])
        self.assertIn("55% → 99%", current[0][1])

    def test_normal_five_hour_refill_stays_silent(self):
        self.accept(0, primary=row(FIVE, 98, NOW + 120))
        self.assertEqual(self.accept(300, primary=row(FIVE, 1, NOW + 18000)), [])
        self.assertFalse(self.alerts.refilled)
        self.assertEqual([badge[1] for badge in self.view.badge_rows()], [99])


if __name__ == "__main__":
    unittest.main()
