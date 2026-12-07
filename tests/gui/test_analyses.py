#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import json
import os
import unittest
from pathlib import Path
from unittest import mock
import time

from hyramgui.models import models, qra_analyses, uq_statistics, utils
from hyramgui import app_settings
from hyramgui.forms import app
from hyramgui.hygu.displays import QueueDisplay


def _occupant_group(occupants, hours, descrip='Group', xa=1.0, za=1.0):
    """Minimal occupant-group dict matching the keys produced by OccupantRow.qml,
    the UQ form's occupant table. Uses constant (index 2) location distributions for
    deterministic, fast sampling."""
    return {
        'occupants': occupants, 'descrip': descrip, 'hours': hours,
        'units': 0,  # meters
        'xd': 2, 'xa': xa, 'xb': 0.0,
        'yd': 2, 'ya': 0.0, 'yb': 0.0,
        'zd': 2, 'za': za, 'zb': 0.0,
    }


def _occupant_position(x, hours, descrip='Group', y=0.0, z=1.0, units=0):
    """One occupant position row, matching the keys produced by OccupantPositionRow.qml."""
    return {'descrip': descrip, 'hours': hours, 'units': units, 'x': x, 'y': y, 'z': z}


VERBOSE = False


def wait_for_analysis(testobj, n_complete=1, t_max=120):
    """Wait for pooled analyses under a wall-clock hang deadline."""
    deadline = time.monotonic() + t_max
    while testobj.appform.thread._num_complete < n_complete:
        if time.monotonic() >= deadline:
            testobj.fail(f'analysis did not complete within {t_max}s '
                         f'({testobj.appform.thread._num_complete} of {n_complete} finished)')
        time.sleep(testobj.sleep_t)

    time.sleep(testobj.delay_t)


class DefaultAnalysisTestCase(unittest.TestCase):
    """Tests interactions between datastore and backend analysis calls. """

    def setUp(self) -> None:
        # Set directories manually to ensure they reside in test dir, otherwise they'll be created based on user's terminal cwd.
        app_settings.BASE_DIR = Path(os.path.dirname(os.path.abspath(__file__)))
        app_settings.SESSION_DIR = app_settings.BASE_DIR.joinpath('out')
        app_settings.init()

        self.appform = app.HyramAppForm()
        self.queue = QueueDisplay()
        self.appform.set_queue(self.queue)

        self.state = self.appform.db
        self.sleep_t = 1
        self.delay_t = 1

    def tearDown(self) -> None:
        self.appform.shutdown()
        self.appform = None
        self.queue = None
        self.state = None

    def test_default_plume_analysis_request_succeeds(self):
        """Multiprocessed analysis with default inputs completes successfully. """
        real_func = self.appform.analysis_finished_callback
        self.appform.analysis_finished_callback = mock.Mock(name='analysis_finished_callback')
        self.appform.request_analysis(analysis_type='plume')
        wait_for_analysis(self)

        self.appform.analysis_finished_callback.assert_called_once()

        state_obj, result_dict = self.appform.analysis_finished_callback.call_args[0]
        self.assertIsInstance(state_obj, models.State)

        self.assertIsInstance(result_dict, dict)
        self.assertTrue('status' in result_dict)
        self.assertTrue(result_dict['status'] == 1)
        self.appform.analysis_finished_callback = real_func

    # @unittest.skip
    def test_default_accumulation_analysis_request_succeeds(self):
        """Accumulation analysis with default inputs completes successfully. """
        real_func = self.appform.analysis_finished_callback
        self.appform.analysis_finished_callback = mock.Mock(name='analysis_finished_callback')
        self.appform.request_analysis(analysis_type='accum')
        wait_for_analysis(self)

        self.appform.analysis_finished_callback.assert_called_once()

        state_obj, result_dict = self.appform.analysis_finished_callback.call_args[0]
        self.assertIsInstance(state_obj, models.State)

        self.assertIsInstance(result_dict, dict)
        self.assertTrue('status' in result_dict)
        self.assertTrue(result_dict['status'] == 1)
        self.appform.analysis_finished_callback = real_func

    # @unittest.skip
    def test_default_overpressure_analysis_request_succeeds(self):
        """Unconfined overpressure analysis with default inputs completes successfully. """
        real_func = self.appform.analysis_finished_callback
        self.appform.analysis_finished_callback = mock.Mock(name='analysis_finished_callback')
        self.appform.request_analysis(analysis_type='uo')
        wait_for_analysis(self)

        self.appform.analysis_finished_callback.assert_called_once()

        state_obj, result_dict = self.appform.analysis_finished_callback.call_args[0]
        self.assertIsInstance(state_obj, models.State)

        self.assertIsInstance(result_dict, dict)
        self.assertTrue('status' in result_dict)
        self.assertTrue(result_dict['status'] == 1)
        self.appform.analysis_finished_callback = real_func

    def test_flame_position_units_change_flux_in_requested_analysis(self) -> None:
        """Position units affect sampled flux, while the flame source stays the same."""
        with mock.patch.object(self.appform, 'analysis_finished_callback') as finished:
            self.appform.request_analysis(analysis_type='flame')
            wait_for_analysis(self)
            meter_state, meter_result = finished.call_args[0]
            self.assertEqual(meter_result['status'], 1)

            self.appform.flame_positions.set_units(1)
            self.appform.request_analysis(analysis_type='flame')
            wait_for_analysis(self, n_complete=2)
            inch_state, inch_result = finished.call_args[0]
            self.assertEqual(inch_result['status'], 1)
            self.assertEqual(finished.call_count, 2)

        self.assertEqual(meter_state.jet_flame_points_units, 0)
        self.assertEqual(inch_state.jet_flame_points_units, 1)
        for meter, inch in zip(meter_result['flux_data'], inch_result['flux_data']):
            for axis in ('x', 'y', 'z'):
                self.assertAlmostEqual(inch[axis], meter[axis] * 0.0254)
        self.assertTrue(any(abs(meter['flux'] - inch['flux']) > 1.0
                            for meter, inch in zip(meter_result['flux_data'],
                                                   inch_result['flux_data'])))
        for key in ('mass_flow', 'srad', 'visible_len', 'radiant_frac'):
            self.assertAlmostEqual(meter_result[key], inch_result[key])

    # @unittest.skip
    def test_default_qra_analysis_request_succeeds(self):
        """QRA analysis with default inputs completes successfully. """
        real_func = self.appform.analysis_finished_callback
        self.appform.analysis_finished_callback = mock.Mock(name='analysis_finished_callback')
        self.appform.request_analysis(analysis_type='qra')
        wait_for_analysis(self)

        self.appform.analysis_finished_callback.assert_called_once()

        state_obj, result_dict = self.appform.analysis_finished_callback.call_args[0]
        self.assertIsInstance(state_obj, models.State)

        self.assertIsInstance(result_dict, dict)
        self.assertTrue('status' in result_dict)
        self.assertTrue(result_dict['status'] == 1)
        self.appform.analysis_finished_callback = real_func

    def test_qra_uses_every_occupant_position(self):
        """Every occupant feeds the QRA, not just the first.

        Seven occupants must produce seven occupant locations end-to-end, each at the
        position the form gives it and with its own exposure hours."""
        self.state.set_occupant_positions(
            [_occupant_position(1.0 + i, 2000, descrip='Group A') for i in range(4)] +
            [_occupant_position(5.0 + i, 1500, descrip='Group B') for i in range(3)])

        real_func = self.appform.analysis_finished_callback
        self.appform.analysis_finished_callback = mock.Mock(name='analysis_finished_callback')
        self.appform.request_analysis(analysis_type='qra')
        wait_for_analysis(self)

        self.appform.analysis_finished_callback.assert_called_once()
        state_obj, result_dict = self.appform.analysis_finished_callback.call_args[0]
        self.assertEqual(result_dict['status'], 1)

        # position_qrads is (n_leak_sizes, n_occupant_locations); the second axis must
        # equal the total occupants across both groups (4 + 3 = 7).
        self.assertEqual(result_dict['data']['position_qrads'].shape[1], 7)
        # The analysis stands the occupants where the form says they stand -- it no
        # longer draws their positions, which is what made two runs of the same
        # deterministic analysis disagree.
        self.assertEqual([tuple(pos) for pos in result_dict['data']['positions']],
                         [(1.0 + i, 0.0, 1.0) for i in range(4)] +
                         [(5.0 + i, 0.0, 1.0) for i in range(3)])
        self.appform.analysis_finished_callback = real_func

    def test_default_uq_qra_analysis_request_succeeds(self):
        """Probabilistic (UQ) QRA with default inputs completes successfully.

        Guards the UQ entry point end-to-end: species normalization and the occupant
        location reconstruction (which must align with the backend's reordered sample
        order when component leak frequencies are sampled). The default occupant group
        has 9 occupants, so the per-position effect arrays must be 9 wide."""
        real_func = self.appform.analysis_finished_callback
        self.appform.analysis_finished_callback = mock.Mock(name='analysis_finished_callback')
        # Keep this end-to-end entry-point test cheaper than a production study.
        self.appform.db.num_samples.value = 5
        self.appform.request_analysis(analysis_type='uq_qra')
        wait_for_analysis(self)

        self.appform.analysis_finished_callback.assert_called_once()
        state_obj, result_dict = self.appform.analysis_finished_callback.call_args[0]
        self.assertIsInstance(state_obj, models.State)
        self.assertEqual(result_dict['status'], 1)
        self.assertIn('total_pll', result_dict['data'])
        self.assertEqual(result_dict['data']['position_qrads'].shape[1], 9)

        uq = result_dict['data']['uq']
        num_samples = state_obj.num_samples.value
        self.assertEqual(uq['num_samples'], num_samples)
        self.assertEqual(len(uq['samples']), num_samples)
        self.assertEqual([sample['idx'] for sample in uq['samples']], list(range(num_samples)))
        # The median-PLL sample carries the detail sections, so it must be the same run
        # the deterministic part of the page displays.
        detail_index = uq['detail']['index']
        self.assertTrue(uq['sampled_inputs'])
        self.assertTrue(all(len(column['values']) == num_samples for column in uq['sampled_inputs']))
        for position, coordinates in enumerate(result_dict['data']['positions']):
            for axis, coordinate in zip('XYZ', coordinates):
                column = next(item for item in uq['sampled_inputs']
                              if item['label'] == f'Occupant {position + 1} {axis}')
                self.assertEqual(column['values'][detail_index], coordinate)
        plls = sorted(sample['total_pll'] for sample in uq['samples'])
        self.assertEqual(uq['samples'][detail_index]['total_pll'],
                         plls[(num_samples - 1) // 2])
        for metric in uq_statistics.UQ_RISK_METRICS:
            self.assertIn(metric, uq['summary'])
            self.assertEqual(uq['samples'][detail_index][metric], result_dict['data'][metric])
        self.appform.analysis_finished_callback = real_func


class OccupantHoursTestCase(unittest.TestCase):
    """Fast, multiprocessing-free checks of the occupant-hours wiring helper."""

    def test_hours_list_spans_all_groups_in_order(self):
        groups = [_occupant_group(3, 2000), _occupant_group(2, 1500)]
        hours = utils.create_occupant_hours_list(groups)
        self.assertEqual(hours, [2000, 2000, 2000, 1500, 1500])

    def test_hours_list_length_matches_total_occupant_locations(self):
        """The hours list must have exactly one entry per sampled occupant so the
        backend's len(occupant_hours) == len(locations) check passes."""
        groups = [_occupant_group(4, 2000), _occupant_group(3, 1500), _occupant_group(1, 1000)]
        hours = utils.create_occupant_hours_list(groups)
        total_occupants = sum(grp.quantity for grp in utils.create_occupant_multi_inputs(groups))
        self.assertEqual(len(hours), total_occupants)


class OccupantPositionTestCase(unittest.TestCase):
    """Fast, multiprocessing-free checks of the deterministic occupant positions."""

    def test_position_converts_to_meters(self):
        """The table is entered in one unit of the user's choosing; the backend only
        ever sees meters."""
        self.assertEqual(utils.occupant_location(_occupant_position(2.0, 2000, y=3.0, z=4.0)),
                         [2.0, 3.0, 4.0])
        feet = utils.occupant_location(_occupant_position(1.0, 2000, y=0.0, z=2.0, units=2))
        self.assertAlmostEqual(feet[0], 0.3048, delta=1e-9)
        self.assertAlmostEqual(feet[2], 0.6096, delta=1e-9)

    def test_frozen_positions_are_one_row_per_occupant(self):
        groups = [_occupant_group(4, 2000, descrip='A'), _occupant_group(3, 1500, descrip='B')]
        rows = utils.freeze_occupant_positions(groups, seed=1)
        self.assertEqual(len(rows), 7)
        self.assertEqual([row['descrip'] for row in rows], ['A'] * 4 + ['B'] * 3)
        self.assertEqual([row['hours'] for row in rows], [2000] * 4 + [1500] * 3)

    def test_frozen_positions_are_stated_in_meters(self):
        """Migration converts as it freezes, so the whole table reads in one unit
        however many units the groups it came from were entered in."""
        # A group of two constant-distribution occupants standing at x = 1 foot.
        group = _occupant_group(2, 2000, xa=1.0, za=1.0)
        group['units'] = 2  # feet
        rows = utils.freeze_occupant_positions([group], seed=1)
        for row in rows:
            self.assertEqual(row['units'], 0)
            self.assertAlmostEqual(row['x'], 0.3048, delta=1e-9)

    def test_a_group_of_one_occupant_is_frozen_once(self):
        """The sampler is asked for a (1 sample, group size) block, so a group of one
        must not collapse to a bare scalar."""
        rows = utils.freeze_occupant_positions([_occupant_group(1, 2000)], seed=1)
        self.assertEqual(len(rows), 1)
        self.assertIsInstance(rows[0]['x'], float)




class IgnitionBandTestCase(unittest.TestCase):
    """The result page reports the ignition probabilities the analysis ran on, however
    many bands it was given."""

    @classmethod
    def setUpClass(cls):
        app_settings.init()

    @staticmethod
    def _band(lo, hi, immed, delay, pooling=0.0):
        return {'min': lo, 'max': hi, 'immed': immed, 'delay': delay, 'pooling': pooling}

    def _run(self, state, name):
        params = state.get_prepped_param_dict()
        params.update(session_dir=app_settings.SESSION_DIR, analysis_name=name, seed=1)
        result = qra_analyses.do_qra_analysis(1, params, {})
        self.assertEqual(result['status'], 1, result.get('message'))
        return result

    def test_a_run_records_the_bands_it_was_given(self):
        state = models.State()
        result = self._run(state, 'IgnDefault')
        bands = result['data']['ignition_bands']
        self.assertEqual(len(bands), len(state.ignition_data))
        self.assertTrue(bands[0]['rate'].startswith('<'))
        self.assertTrue(bands[-1]['rate'].startswith('≥'))

    def test_more_bands_than_the_form_starts_with_are_all_reported(self):
        """Three is where a new form starts, not a limit; the table has to follow."""
        state = models.State()
        state.ignition_data = [
            self._band(None, 0.1, 0.007, 0.003),
            self._band(0.1, 1.0, 0.02, 0.01),
            self._band(1.0, 10.0, 0.06, 0.03),
            self._band(10.0, 50.0, 0.15, 0.08),
            self._band(50.0, None, 0.3, 0.2),
        ]
        result = self._run(state, 'IgnFive')
        bands = result['data']['ignition_bands']

        self.assertEqual(len(bands), 5)
        self.assertEqual([band['rate'] for band in bands],
                         ['< 0.1', '0.1 - 1', '1 - 10', '10 - 50', '≥ 50'])
        self.assertEqual([band['immed'] for band in bands],
                         ['0.007', '0.02', '0.06', '0.15', '0.3'])

    def test_the_page_reports_the_run_rather_than_the_form(self):
        """A stored result remains a snapshot after the form is edited."""
        from hyramgui.forms.results import AnalysisResultsForm
        state = models.State()
        result = self._run(state, 'IgnStable')

        after = models.State()
        after.qra_results = result['data']
        # The form moves on after the run, as a user editing it would.
        after.ignition_data = [self._band(None, 999.0, 0.5, 0.5)]

        form = AnalysisResultsForm(1, 'qra', models.State())
        form.update_from_state_object(after)
        reported = json.loads(form.qra_ignition_data)

        self.assertEqual(len(reported), len(state.ignition_data))
        self.assertNotEqual(reported[0]['immed'], '0.5')


class IgnitionBandRowTestCase(unittest.TestCase):
    """The probabilities are the bands; the thresholds only name them."""

    def test_the_usual_shape(self):
        rows = utils.ignition_band_rows(['0.125', '6.25'], ['a', 'b', 'c'],
                                        ['d', 'e', 'f'], ['g', 'h', 'i'])
        self.assertEqual([row['rate'] for row in rows],
                         ['< 0.125', '0.125 - 6.25', '≥ 6.25'])

    def test_a_last_band_with_an_upper_bound_adds_no_empty_row(self):
        """The probability count, not the threshold count, determines the rows."""
        rows = utils.ignition_band_rows(['0.125', '6.25', '99'], ['a', 'b', 'c'],
                                        ['d', 'e', 'f'], ['g', 'h', 'i'])
        self.assertEqual(len(rows), 3)
        self.assertTrue(all(row['immed'] for row in rows), rows)

    def test_thresholds_alone_are_not_bands(self):
        self.assertEqual(utils.ignition_band_rows(['0.125', '6.25'], [], [], []), [])

    def test_nothing_at_all(self):
        self.assertEqual(utils.ignition_band_rows([], [], [], []), [])

    def test_probabilities_without_thresholds_still_list_their_bands(self):
        rows = utils.ignition_band_rows([], ['a', 'b'], ['c', 'd'], ['e', 'f'])
        self.assertEqual(len(rows), 2)
        self.assertEqual([row['rate'] for row in rows], ['', ''])


class ZeroResultTestCase(unittest.TestCase):
    """A result of zero is a result.

    Treated as missing, it left the field blank, which reads as an analysis that never
    computed it -- and a peak overpressure that lands on the first output step really
    does occur at zero seconds.
    """

    @classmethod
    def setUpClass(cls):
        app_settings.init()

    @staticmethod
    def _form(**written):
        from hyramgui.forms.results import AnalysisResultsForm
        state = models.State()
        for name, value in written.items():
            setattr(state, name, value)
        form = AnalysisResultsForm(1, 'accum', models.State())
        form.update_from_state_object(state)
        return form

    def test_a_zero_overpressure_and_its_time_are_reported(self):
        form = self._form(acc_max_overp=0.0, acc_overp_t=0.0)
        self.assertEqual(form.acc_max_overp, '0.00 Pa')
        self.assertEqual(form.acc_overp_t, '0.00 s')

    def test_zero_flame_measurements_are_reported(self):
        form = self._form(jet_visible_len=0.0, jet_radiant_frac=0.0, jet_srad=0.0)
        self.assertEqual(form.jet_visible_len, '0.000')
        self.assertEqual(form.jet_radiant_frac, '0.000')
        self.assertEqual(form.jet_srad, '0.000e+00')

    def test_a_result_the_analysis_never_wrote_is_still_blank(self):
        """The distinction the fix rests on: absent is not zero."""
        form = self._form()
        self.assertEqual(form.acc_overp_t, '')
        self.assertEqual(form.acc_max_overp, '')
        self.assertEqual(form.jet_visible_len, '')

    def test_result_scalars_and_tables_localize_decimal_marks(self):
        from PySide6.QtCore import QLocale

        saved = QLocale()
        try:
            QLocale.setDefault(QLocale(QLocale.German, QLocale.Germany))
            row = {'conc': 1.25, 'depth': 2.5, 'pres': 3.75, 'flow': 4.125}
            form = self._form(
                acc_data_dicts=[row], acc_max_overp=1.25, acc_overp_t=2.5,
                jet_mass_flow=1.25, jet_srad=2.5, jet_visible_len=3.75,
                jet_radiant_frac=0.125, jet_flux_data=[{'flux': 1.25}],
                uo_results={'mass_flow_rate': 1.25, 'flam_or_det_mass': 2.5,
                            'tnt_mass': 3.75, 'impulses': [1.25],
                            'overpressures': [2.5]},
                uo_points=[[1.0, 2.0, 3.0]],
                pooling_results={'table_data': [{'time': 1.25, 'radius': 2.5}],
                                 'summary': {'final_radius': 1.25, 'max_radius': 2.5,
                                             'time_at_max_radius': 3.75}},
            )
            rows = json.loads(form.acc_data_dicts)
            self.assertTrue(all(',' in rows[0][key] for key in row))
            for value in (form.acc_max_overp, form.acc_overp_t, form.jet_mass_flow,
                          form.jet_srad, form.jet_visible_len, form.jet_radiant_frac,
                          form.uo_mass_flow, form.uo_flam_mass, form.uo_tnt_mass):
                self.assertIn(',', value)
            self.assertIn(',', json.loads(form.jet_flux_data)[0]['flux'])
            self.assertIn(',', json.loads(form.uo_pos_data)[0]['impulse'])
            self.assertIn(',', json.loads(form.pooling_data)[0]['radius'])
            self.assertIn(',', json.loads(form.pooling_summary_data)[0]['value'])
        finally:
            QLocale.setDefault(saved)


class MalformedPayloadAlertTestCase(unittest.TestCase):
    """A table payload that does not parse must surface as the form alert.

    These slots decode JSON handed over from QML. Swallowing the decode error leaves
    the user's edit silently discarded, with nothing on screen to say so.
    """

    def setUp(self) -> None:
        app_settings.init()
        self.appform = app.HyramAppForm()
        self.alerts = []
        self.appform.alertChanged.connect(
            lambda message, level: self.alerts.append((message, level)))

    def tearDown(self) -> None:
        # The form owns a polling analysis thread; left running it blocks the
        # interpreter's exit and the whole pytest run hangs after the summary.
        self.appform.shutdown()

    def _error_alerts(self):
        # alertChanged also fires to clear the banner after a valid change, so only
        # error-level emissions count as "an alert was shown".
        from hyramgui.hygu.utils.helpers import InputStatus
        return [(message, level) for message, level in self.alerts
                if level == int(InputStatus.ERROR)]

    def test_bad_occupant_group_payload_shows_an_alert(self):
        self.appform.set_occupant_data('{not json')
        self.assertTrue(self._error_alerts())

    def test_bad_occupant_position_payload_shows_an_alert(self):
        self.appform.set_occupant_positions('{not json')
        self.assertTrue(self._error_alerts())

    def test_bad_ignition_payload_shows_an_alert(self):
        self.appform.set_ignition_data(0, '{not json')
        self.assertTrue(self._error_alerts())

    def test_bad_flame_point_payload_shows_an_alert(self):
        self.appform.set_jet_flame_point_data(0, '{not json')
        self.assertTrue(self._error_alerts())

    def test_bad_overpressure_point_payload_shows_an_alert(self):
        self.appform.set_uo_point_data(0, '{not json')
        self.assertTrue(self._error_alerts())

    def test_a_valid_payload_shows_no_alert(self):
        self.appform.set_occupant_positions(json.dumps([_occupant_position(1.0, 100)]))
        self.assertEqual(self._error_alerts(), [])
