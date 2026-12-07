"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

Queue progress-label and fill-fraction tests.
"""
import unittest

from ..forms.forms import AppForm


class _Thread:
    """Return a fixed worker progress report."""

    def __init__(self, progress):
        self._progress = progress

    def get_progress(self, a_id):
        return self._progress


class _Queue:
    """Minimal queue used by ``AppForm`` progress helpers."""

    def __init__(self, progress):
        self.thread = _Thread(progress)


def label(progress) -> str:
    return AppForm.analysis_progress(_Queue(progress), 1)


def fraction(progress) -> float:
    return AppForm.analysis_progress_fraction(_Queue(progress), 1)


class ReportsNothingTestCase(unittest.TestCase):
    """An absent report has neither a label nor a bar."""

    def test_it_shows_no_count(self):
        self.assertEqual(label((0, 0)), '')

    def test_it_draws_no_bar(self):
        self.assertEqual(fraction((0, 0)), -1.0)


class ReportsProgressTestCase(unittest.TestCase):

    def test_none_finished_yet_is_a_bar_at_the_start(self):
        self.assertEqual(fraction((0, 13)), 0.0)

    def test_the_bar_is_the_share_of_steps_finished(self):
        self.assertAlmostEqual(fraction((4, 13)), 4 / 13)

    def test_the_last_step_fills_the_bar(self):
        self.assertEqual(fraction((13, 13)), 1.0)

    def test_a_miscounted_step_cannot_fill_past_the_end(self):
        self.assertEqual(fraction((14, 13)), 1.0)

    def test_a_negative_completed_count_cannot_fill_leftward(self):
        self.assertEqual(fraction((-1, 13)), 0.0)

    def test_a_nonpositive_total_is_not_reported(self):
        self.assertEqual(label((4, -13)), '')
        self.assertEqual(fraction((4, -13)), -1.0)

    def test_the_label_counts_steps_rather_than_percent(self):
        self.assertEqual(label((4, 13)), '4 / 13')


if __name__ == '__main__':
    unittest.main()
