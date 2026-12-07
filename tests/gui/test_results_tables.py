#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

"""In-process tests for the QRA result-page table builders (forms/results.py).

Regression-guards the leak-outcome table, which crashed (KeyError) when the backend renamed
the 'Explosion' event-tree end state to 'Jet Explosion' and added 'Pool Explosion'. Builds an
AnalysisResultsForm with a stub result dict and reads the @Property table strings directly.
"""
import json
import unittest

from PySide6.QtCore import QCoreApplication, QLocale
from PySide6.QtWidgets import QApplication

from hyramgui import app_settings
from hyramgui.models import models
from hyramgui.forms.results import AnalysisResultsForm


_app = None

OUTCOME_KEYS = ['Shutdown', 'No Ignition', 'Jet Fire', 'Jet Explosion', 'Pool Explosion']
LEAK_SIZES = ['0.01%', '0.1%', '1%', '10%', '100%']


def setUpModule():
    global _app
    app_settings.init()
    if QCoreApplication.instance() is None:
        _app = QApplication([])


def tearDownModule():
    global _app
    _app = None


def _leak_results():
    """Minimal leak_results dict in the current backend schema (all five outcome keys)."""
    leak_results = {}
    for i, size in enumerate(LEAK_SIZES):
        leak_results[size] = {
            'discharge_rate': float(i + 1),
            'leak_diam': 0.001 * (i + 1),
            'frequency': 1e-5 * (i + 1),
            'outcomes': {k: {'prob': 0.1 * (i + 1)} for k in OUTCOME_KEYS},
        }
    return {'leak_results': leak_results}


class QraOutcomeTableTestCase(unittest.TestCase):
    """qra_scenario_outcome_data: the table that crashed on the outcome rename."""

    def setUp(self):
        self.form = AnalysisResultsForm(analysis_id=0, analysis_type='qra', prelim_state=models.State())
        state = models.State()
        state.qra_results = _leak_results()
        self.form.update_from_state_object(state)

    def test_one_row_per_current_outcome(self):
        rows = json.loads(self.form.qra_scenario_outcome_data)
        self.assertEqual([r['outcome'] for r in rows], OUTCOME_KEYS)

    def test_pool_explosion_row_present(self):
        rows = json.loads(self.form.qra_scenario_outcome_data)
        outcomes = {r['outcome'] for r in rows}
        self.assertIn('Pool Explosion', outcomes)
        self.assertIn('Jet Explosion', outcomes)

    def test_probabilities_formatted_per_leak_size(self):
        rows = json.loads(self.form.qra_scenario_outcome_data)
        jet_fire = next(r for r in rows if r['outcome'] == 'Jet Fire')
        # 100% column carries the 5th leak size's prob (0.1 * 5 = 0.5).
        self.assertEqual(jet_fire['r100'], '50.000%')

    def test_probabilities_use_the_locale_decimal_mark(self):
        saved = QLocale()
        try:
            QLocale.setDefault(QLocale(QLocale.German, QLocale.Germany))
            rows = json.loads(self.form.qra_scenario_outcome_data)
            self.assertEqual(rows[0]['r0d01'], '10,000%')
        finally:
            QLocale.setDefault(saved)

    def test_empty_when_no_leak_results(self):
        self.form.update_from_state_object(models.State())  # default qra_results == {}
        self.assertEqual(self.form.qra_scenario_outcome_data, '')


class QraScenarioDetailsTableTestCase(unittest.TestCase):
    """qra_scenario_details_data: per-leak-size discharge/diameter/frequency row."""

    def setUp(self):
        self.form = AnalysisResultsForm(analysis_id=0, analysis_type='qra', prelim_state=models.State())
        state = models.State()
        state.qra_results = _leak_results()
        self.form.update_from_state_object(state)

    def test_one_row_per_leak_size(self):
        rows = json.loads(self.form.qra_scenario_details_data)
        self.assertEqual(len(rows), len(LEAK_SIZES))
        self.assertTrue(rows[0]['leak'].endswith('release'))

    def test_numeric_columns_use_the_locale_decimal_mark(self):
        saved = QLocale()
        try:
            QLocale.setDefault(QLocale(QLocale.German, QLocale.Germany))
            row = json.loads(self.form.qra_scenario_details_data)[0]
            self.assertTrue(all(',' in row[key] for key in ('flow', 'leak_d', 'f_release')))
        finally:
            QLocale.setDefault(saved)

    def test_empty_when_no_leak_results(self):
        self.form.update_from_state_object(models.State())
        self.assertEqual(self.form.qra_scenario_details_data, '')


class QraComponentQuantityTestCase(unittest.TestCase):
    """qra_component_leak_data: one Quantity column holding thirteen counts and a length.

    The pipe row is the only dimensional one. Shown bare, it read as a count -- '98.4'
    beside 'Valve 7' -- and said nothing about the feet the user had selected.
    """

    def setUp(self):
        self.form = AnalysisResultsForm(analysis_id=0, analysis_type='qra',
                                        prelim_state=models.State())

    def _quantities(self, unit=None):
        state = models.State()
        if unit is not None:
            state.pipe_l.set_unit_from_display(unit)
        self.form.update_from_state_object(state)
        rows = json.loads(self.form.qra_component_leak_data)
        return {row['name']: row['quantity'] for row in rows}, state

    def test_the_pipe_row_names_its_unit(self):
        for unit in ('m', 'ft'):
            with self.subTest(unit=unit):
                quantities, _ = self._quantities(unit)
                self.assertTrue(quantities['Pipe'].endswith(f' {unit}'), quantities['Pipe'])

    def test_a_count_carries_no_unit(self):
        quantities, _ = self._quantities()
        self.assertEqual(quantities['Valve'], '7')
        self.assertEqual(quantities['Vessel'], '2')

    def test_the_length_shown_is_the_selected_unit_and_the_analysis_gets_meters(self):
        """Display the selected unit and pass meters to the analysis."""
        quantities, state = self._quantities('ft')
        self.assertEqual(quantities['Pipe'], f"{state.pipe_l.value:g} ft")
        self.assertEqual(state.get_prepped_param_dict()['n_pipe'], state.pipe_l.value_raw)
        self.assertNotEqual(state.pipe_l.value, state.pipe_l.value_raw)


class QraComponentLeakChartTestCase(unittest.TestCase):
    """Only components with a positive plotted input belong in the chart."""

    def setUp(self):
        self.form = AnalysisResultsForm(analysis_id=0, analysis_type='uq_qra',
                                        prelim_state=models.State())

    def test_missing_and_zero_frequency_components_are_omitted(self):
        result = _leak_results()
        for index, leak in enumerate(result['leak_results'].values(), start=1):
            leak['component_leaks'] = {
                'compressor': index * 1e-5,
                'valve': 0.0,
                # Vessel is absent, as it is when UQ did not receive that component.
            }
        state = models.State()
        state.qra_results = result
        self.form.update_from_state_object(state)

        chart = json.loads(self.form.qra_component_leak_chart_data)

        self.assertEqual(chart['components'], ['Compressor'])
        self.assertEqual(len(chart['values'][0]), 5)
        for actual, expected in zip(chart['values'][0], [1e-5, 2e-5, 3e-5, 4e-5, 5e-5]):
            self.assertAlmostEqual(actual, expected)


if __name__ == '__main__':
    unittest.main()
