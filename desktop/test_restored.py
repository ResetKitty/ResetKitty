"""Offline event sequences. The input values here are used percentages."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from resetkitty import app, limits

NOW = 1_900_000_000


class RestoreAlerts(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.cfg = app.Options(Path(folder.name))
        self.cfg.personal = True
        self.cfg.resume5 = True
        self.cfg.lang = 'en'
        self.cfg.warnings = False
        self.alerts = app.Alerts(self.cfg, 'https://example.invalid')
        self.now = NOW
        self.f_end = NOW + 12000
        self.w_end = NOW + 90000

    def read(self, five, week=30, *, allowed=True, account='A', swap=False):
        data = limits.Windows()
        data.account_id, data.allowed = account, allowed
        if five is not None:
            data['secondary' if swap else 'primary'] = dict(minutes=300, resets=self.f_end, used=five)
        if week is not None:
            data['primary' if swap else 'secondary'] = dict(minutes=10080, resets=self.w_end, used=week)
        self.now += 300
        return self.alerts.accept('personal', data, self.now)

    def resumed(self, notices):
        self.assertEqual(notices, [(self.cfg.t('resume5Title'), self.cfg.t('resume5Body'))])
        self.assertEqual(self.alerts.refilled, app.FIVE)

    def test_default_silent_and_no_state_in_preferences(self):
        self.cfg = app.Options(self.cfg.home)
        self.cfg.personal = True
        self.cfg.five = False
        self.alerts = app.Alerts(self.cfg, 'https://example.invalid')
        self.assertFalse(self.cfg.resume5)
        self.read(100, allowed=False)
        self.assertFalse(self.read(0))
        self.cfg.resume5 = True
        self.read(100, allowed=False)
        self.cfg.save()
        self.assertNotIn(str(self.f_end), self.cfg.path.read_text())
        self.cfg = app.Options(self.cfg.home)
        self.assertTrue(self.cfg.resume5)
        self.alerts = app.Alerts(self.cfg, 'https://example.invalid')
        self.assertFalse(self.read(0))

    def test_only_after_exhaustion_and_not_bound_to_usage_warnings(self):
        self.cfg.five = False
        self.cfg.show5 = False
        self.assertFalse(self.read(0))
        self.assertFalse(self.read(99))
        self.f_end += 18000
        self.assertFalse(self.read(0))
        self.read(100, allowed=False)
        self.assertFalse(self.read(100, allowed=False))
        self.f_end += 18000
        self.resumed(self.read(8, swap=True))
        self.assertFalse(self.read(8))
        self.assertFalse(self.alerts.refilled)
        self.read(100, allowed=False)
        self.f_end += 18000
        self.resumed(self.read(0))

    def test_wait_for_explicit_permission_and_live_five_hour_row(self):
        self.read(100, allowed=False)
        self.assertFalse(self.read(None))
        self.assertFalse(self.read(0, allowed=None))
        self.assertFalse(self.read(0, allowed=False))
        self.assertFalse(self.read(None, allowed=True))
        self.resumed(self.read(3))
        self.assertFalse(self.read(3))

    def test_weekly_still_empty_then_both_usable_only_one_notice(self):
        self.read(100, 100, allowed=False)
        self.f_end += 18000
        self.assertFalse(self.read(0, 100, allowed=True))
        self.assertFalse(self.alerts.refilled)
        self.assertFalse(self.read(0, None))
        self.w_end += 604800
        self.resumed(self.read(0, 0))
        self.assertFalse(self.read(0, 1))

    def test_simultaneous_refill_is_one_event_even_if_deadlines_unchanged(self):
        self.read(100, 100, allowed=False)
        self.resumed(self.read(0, 0))
        self.assertFalse(self.read(1, 1))

    def test_short_only_account_and_expired_or_replayed_samples(self):
        self.f_end = NOW + 350
        self.read(100, None, allowed=False)
        self.assertFalse(self.read(0, None))
        self.f_end += 18000
        self.resumed(self.read(0, None))
        self.f_end -= 200
        self.assertFalse(self.read(100, None, allowed=False))
        self.f_end += 200
        self.assertFalse(self.read(0, None))

    def test_account_and_client_changes_disarm(self):
        self.read(100, allowed=False)
        self.assertFalse(self.read(2, account='B'))
        self.read(100, account=None, allowed=False)
        self.assertFalse(self.read(0, account=None))
        self.read(100, allowed=False)
        self.assertFalse(self.read(0, account=None))
        self.assertFalse(self.read(0))
        self.read(100, allowed=False)
        self.alerts.reset('personal')
        self.assertFalse(self.read(0))
        self.read(100, allowed=False)
        self.cfg.personal = False
        self.assertFalse(self.read(0))
        self.cfg.personal = True
        self.assertFalse(self.read(0))

    def test_replayed_empty_reading_does_not_rearm_same_period(self):
        self.read(100, allowed=False)
        self.resumed(self.read(0))
        self.read(100, allowed=False)
        self.assertFalse(self.read(0))
        self.assertFalse(self.alerts.refilled)

    def test_toggle_clears_prior_recovery_and_rearms_live_outage(self):
        self.read(100, allowed=False)
        self.resumed(self.read(5))
        self.cfg.resume5 = False
        self.alerts.resume5_changed()
        self.read(100, allowed=False)
        self.cfg.resume5 = True
        with patch.object(app.time, 'time', return_value=self.now):
            self.alerts.resume5_changed()
        self.resumed(self.read(5))

    def test_independent_weekly_warning_not_consumed_by_recovery(self):
        self.cfg.warnings = True
        self.read(100, 79, allowed=False)
        messages = self.read(0, 81)
        self.resumed(messages[:1])
        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[1][0], self.cfg.t('usageAlert'))
        self.assertIn('81%', messages[1][1])

    def test_ambiguous_and_expired_sibling_cannot_prove_recovery(self):
        self.read(100, 100, allowed=False)
        self.w_end = self.now
        self.assertFalse(self.read(5, 0))
        self.assertFalse(self.alerts.refilled)
        self.w_end = NOW + 604800
        self.resumed(self.read(5, 2))

    def test_toggle_while_exhausted_and_cancel_while_waiting(self):
        self.cfg.resume5 = False
        self.read(100, allowed=False)
        with patch.object(app.time, 'time', return_value=self.now):
            self.cfg.resume5 = True
            self.alerts.resume5_changed()
        self.resumed(self.read(0))
        self.f_end += 18000
        self.read(100, allowed=False)
        self.cfg.resume5 = False
        self.alerts.resume5_changed()
        self.assertFalse(self.read(1))
        self.cfg.resume5 = True
        self.alerts.resume5_changed()
        self.assertFalse(self.read(1))

    def test_expired_exhaustion_not_armed_when_enabling(self):
        self.cfg.resume5 = False
        self.read(100, allowed=False)
        self.cfg.resume5 = True
        with patch.object(app.time, 'time', return_value=self.f_end):
            self.alerts.resume5_changed()
        self.f_end += 18000
        self.assertFalse(self.read(1))

    def test_slot_swap_and_one_point_correction_no_repeat_or_dance(self):
        self.cfg.warnings = True
        self.read(79, 79)
        self.assertEqual(len(self.read(80, 80)), 1)
        self.assertFalse(self.read(79, 79, swap=True))
        self.assertFalse(self.alerts.refilled)
        self.assertFalse(self.read(80, 80, swap=True))
        self.assertEqual(len(self.read(95, 95)), 1)
        self.assertFalse(self.read(94, 94))
        self.assertFalse(self.read(95, 95))

    def test_reset_title_after_verified_full_recovery(self):
        self.cfg.lang='zh'
        self.read(24,88)
        self.assertFalse(self.read(24,0))
        self.assertEqual(self.read(24,0),[('周额度已重置','12% → 100%')])
        self.assertFalse(self.read(24,0))
        self.cfg.lang='en'
        self.read(24,88)
        self.w_end+=604800
        self.assertEqual(self.read(24,0),[('Weekly quota reset','12% → 100%')])

    def test_weekly_small_gain_only_after_the_previous_window_expires(self):
        self.w_end = NOW + 600
        self.read(25, 2)
        self.w_end += 604800
        self.assertEqual(self.read(25, 0), [(self.cfg.t('refill'), '98% → 100%')])
        self.assertFalse(self.read(25, 0))
        self.assertFalse(self.read(25, 2))
        self.assertFalse(self.read(25, 0))  # same-week wobble
        self.assertFalse(self.read(25, 0))
        self.assertFalse(self.read(25, 42))
        self.w_end += 604800  # a future deadline moving is not an expiry
        self.assertFalse(self.read(25, 41))
        self.now = self.w_end
        self.w_end += 604800
        self.assertEqual(self.read(25, 40), [(self.cfg.t('refill'), '59% → 60%')])
        self.now = self.w_end
        self.w_end += 604800
        self.assertFalse(self.read(25, 40))  # no increase

    def test_one_extra_check_and_only_an_observed_zero_can_arm_recovery(self):
        self.f_end = NOW + 410
        self.read(98)
        claim = self.alerts.claim_short_check
        self.assertFalse(claim(self.f_end-31))
        self.assertTrue(claim(self.f_end-30))
        self.assertFalse(claim(self.f_end-25))
        self.assertIsNone(self.alerts.waiting5)
        self.now = self.f_end
        self.f_end += 18000
        self.assertFalse(self.read(0))
        self.now = self.f_end - 400
        self.read(99, swap=True)
        self.assertTrue(claim(self.f_end-29))
        self.now = self.f_end - 325
        self.assertFalse(self.read(100, allowed=False))
        self.assertFalse(claim(self.f_end-10))
        self.f_end += 18000
        self.resumed(self.read(0))
        self.assertFalse(self.read(2))

    def test_preexpiry_guard_rejects_stale_missing_or_unneeded_checks(self):
        claim = self.alerts.claim_short_check
        for used, account in [(97, 'A'), (99, None), (100, 'A'), (None, 'A')]:
            self.f_end = self.now + 420
            self.read(used, account=account)
            self.assertFalse(claim(self.f_end-20))
        self.f_end = self.now + 620
        self.read(99, account='B')
        self.assertFalse(claim(self.f_end-15))  # old sample
        self.assertFalse(claim(self.f_end))
        self.f_end = self.now + 625
        self.now += 300
        self.read(99, account='B')
        self.assertFalse(claim(self.now+5))  # just checked
        self.cfg.resume5 = False
        self.assertFalse(claim(self.now+10))
        self.cfg.resume5 = True
        self.cfg.personal = False
        self.assertFalse(claim(self.now+10))
        self.cfg.personal = True
        self.assertFalse(claim(self.now+10, self.now+12))  # regular read due
        self.assertTrue(claim(self.now+10))
        self.assertFalse(claim(self.now+11))

    def test_preexpiry_reservation_survives_reenable_without_carrying_over_quota(self):
        self.f_end = NOW + 340
        self.read(99)
        self.assertTrue(self.alerts.claim_short_check(self.f_end-30))
        self.alerts.reset('personal')
        self.assertFalse(self.alerts.claim_short_check(self.f_end-29))
        self.now = self.f_end-328
        self.read(99)
        self.assertFalse(self.alerts.claim_short_check(self.f_end-17))
        self.now = self.f_end-316
        self.read(99, account='B')
        self.assertTrue(self.alerts.claim_short_check(self.f_end-5))
        self.assertIsNone(self.alerts.waiting5)

    def test_poll_loop_uses_one_existing_worker_and_no_retry_after_failure(self):
        w = app.Window.__new__(app.Window)
        w.alerts, w.cfg = self.alerts, self.cfg
        self.cfg.welcome = True
        self.cfg.public = self.cfg.updates = False
        w.started = False
        w.root, w.paint, w.clear_tip, w.companion = Mock(), Mock(), Mock(), Mock()
        w.pending, w.errors, w.results = set(), {}, app.queue.Queue()
        w.epoch = {'personal':0}
        self.f_end = NOW + 380
        self.read(99)
        with patch.object(app.time, 'time', return_value=self.f_end-25), \
                patch.object(app.threading, 'Thread') as worker:
            w.pending.add('personal')
            w.start()
            w.start()
            self.assertEqual([call.args[0] for call in w.root.after.call_args_list],
                             [300000,60000,86400000])
            w.drain()
            worker.assert_not_called()
            w.pending.clear()
            w.errors['personal'] = 'missing'
            w.drain()
            worker.assert_not_called()
            w.errors.clear()
            self.cfg.custom = True
            w.approved_file = None
            w.drain()
            worker.assert_not_called()
            self.cfg.custom = False
            w.drain()
            w.drain()
            worker.assert_called_once_with(target=w.work,args=('personal',0),daemon=True)
            worker.return_value.start.assert_called_once()
            w.results.put(('personal',0,None,'unavailable'))
            w.drain()
            w.errors.clear()
            w.drain()
            self.assertEqual(worker.call_count,1)
            self.assertNotIn(45000,[call.args[0] for call in w.root.after.call_args_list])
            w.check('personal')  # normal polls and their error handling still work
            self.assertEqual(worker.call_count,2)
            w.results.put(('personal',0,None,'unavailable'))
            w.drain()
            self.assertIn(45000,[call.args[0] for call in w.root.after.call_args_list])

    def test_slot_swap_and_partial_snapshots_keep_weekly_baseline(self):
        self.cfg.warnings = True
        self.assertEqual(len(self.read(50, 90)), 1)
        self.assertFalse(self.read(51, 90, swap=True))
        self.assertFalse(self.read(52, None, swap=True))
        self.assertFalse(self.read(53, 90))
        gains = self.read(54, 8, swap=True)
        self.assertEqual(gains, [(self.cfg.t('weeklyBalance'), '10% → 92%')])
        self.assertEqual(self.alerts.refilled, app.WEEK)

    def test_jitter_across_a_threshold_with_and_without_identity(self):
        self.cfg.warnings = True
        for account in ('A', None):
            with self.subTest(account=account):
                self.assertEqual(len(self.read(81, 81, account=account)), 1)
                self.assertFalse(self.read(79, 79, account=account))
                self.assertFalse(self.alerts.refilled)
                self.assertFalse(self.read(81, 81, account=account))

    def test_false_zero_rebounds_without_celebration_or_repeat_warning(self):
        self.cfg.warnings = True
        self.assertEqual(len(self.read(50, 84)), 1)
        self.assertFalse(self.read(50, 0))
        self.assertFalse(self.alerts.refilled)
        self.assertFalse(self.read(50, 84))
        self.assertFalse(self.read(50, 0))
        gains = self.read(50, 1)
        self.assertEqual(len(gains), 1)
        self.assertIn('16% → 99%', gains[0][1])
        self.assertTrue(self.alerts.refilled)

    def test_new_period_rearms_warnings(self):
        self.cfg.warnings = True
        self.f_end = NOW + 500
        self.assertEqual(len(self.read(80)), 1)
        self.f_end += 18000
        self.assertEqual(len(self.read(83)), 1)
        self.assertFalse(self.read(84))

    def test_sustained_restoration_rearms_even_with_same_deadline(self):
        self.cfg.warnings = True
        self.assertEqual(len(self.read(100, 100, allowed=False)), 1)
        self.resumed(self.read(0, 0))
        self.assertFalse(self.read(4, 1))
        warnings = self.read(83, 85)
        self.assertEqual(len(warnings), 1)
        self.assertIn('83%', warnings[0][1])
        self.assertIn('85%', warnings[0][1])
        self.read(100, 85, allowed=False)
        self.resumed(self.read(5, 85))

    def test_unconfirmed_or_brief_large_drop_does_not_rearm(self):
        self.cfg.warnings = True
        self.assertEqual(len(self.read(90, 89)), 1)
        self.assertFalse(self.read(0, 0))
        self.assertFalse(self.read(90, 89))
        self.read(0, 0, allowed=None)
        self.read(2, 2, allowed=False)
        self.assertFalse(self.read(90, 89))


if __name__ == '__main__':
    unittest.main()
