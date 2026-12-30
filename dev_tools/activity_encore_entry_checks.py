"""Offline replay of the Encore AP entry (no game or emulator required)."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from tasks.ActivityShikigami.activities import normal


class EntryChecks(unittest.TestCase):
    def replay(self, frames, expected_clicks, succeeds):
        task = Mock()
        clock = 0.0
        frame = None
        stream = iter(frames)
        clicks = []

        def screenshot():
            nonlocal frame
            frame = next(stream, frame)

        def advance(seconds):
            nonlocal clock
            clock += seconds

        def page_matches(page):
            return page is {
                'ap': normal.pages.page_climb_ap,
                'prep': normal.pages.page_battle_prepare,
                'battle': normal.pages.page_battle,
            }.get(frame)

        def appear(rule):
            if rule is normal.GameUiAssets.I_ACTIVITY_GENERAL_CLOSE_RED:
                return frame == 'overlay'
            return frame == 'ap' and rule is task.I_ACT_FIRE_AP

        def click(rule, interval):
            self.assertIs(rule, task.I_ACT_FIRE_AP)
            self.assertEqual(frame, 'ap')
            clicks.append(clock)
            return True

        task.screenshot.side_effect = screenshot
        task.is_in_battle.side_effect = lambda _: frame == 'fast'
        task.match_page_once.side_effect = page_matches
        task.appear.side_effect = appear
        task.appear_then_click.side_effect = click
        with patch.object(normal, 'time', SimpleNamespace(monotonic=lambda: clock, sleep=advance)):
            if succeeds:
                self.assertTrue(normal.NormalClimbAct._enter_ap_battle(task))
            else:
                with self.assertRaises(normal.GameStuckError):
                    normal.NormalClimbAct._enter_ap_battle(task)
        self.assertEqual(len(clicks), expected_clicks)
        self.assertTrue(all(b - a >= 6 for a, b in zip(clicks, clicks[1:])))

    def test_entry_sequences(self):
        for frames, clicks, succeeds in [
            (['ap', 'ap', 'overlay', 'overlay', 'prep'], 1, True),
            (['ap', 'ap', 'loading', 'battle'], 1, True),
            (['ap', 'ap', 'overlay'], 1, False),
            (['unknown'], 0, False),
            (['ap'], 3, False),
            (['fast'], 0, True),
        ]:
            with self.subTest(frames=frames):
                self.replay(frames, clicks, succeeds)


if __name__ == '__main__':
    unittest.main()
