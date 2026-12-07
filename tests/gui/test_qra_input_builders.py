#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

"""In-process unit tests for the QRA input builders and result-prep helpers.

These run without a QApplication or the analysis subprocess, so they cover code that the
end-to-end suite exercises only inside the spawned analysis process (and thus never records).
"""
import json
import logging
import math
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from hyram.phys._therm import FluidSpecParser
from hyram.qra.uq.distributions import ConstantInput, UQMultiInput, UncertainInput

from hyramgui import app_settings
from hyramgui.models import models, utils, qra_analyses
from hyramgui.models.enums import PhaseType

DELTA = 1e-9


def _failure(distr, pa, pb=0.0):
    return {'distr': distr, 'pa': pa, 'pb': pb}


class GetPhaseTestCase(unittest.TestCase):
    """Both get_phase variants map only 'gas'/'liquid' through, everything else to None."""

    def test_gas_and_liquid_pass_through(self):
        for fn in (utils.get_phase, qra_analyses._get_phase):
            self.assertEqual(fn('gas'), 'gas')
            self.assertEqual(fn('liquid'), 'liquid')

    def test_other_values_become_none(self):
        for fn in (utils.get_phase, qra_analyses._get_phase):
            self.assertIsNone(fn('none'))
            self.assertIsNone(fn(None))
            self.assertIsNone(fn('fluid'))


class FailureProbabilityTestCase(unittest.TestCase):
    """failure_probability collapses a distribution to the one number it stands for.

    The deterministic form asks for that number outright, so this serves the save
    files that carry a distribution instead: a migrated file has to reach the same
    probability the distribution describes."""

    def test_beta_returns_distribution_mean(self):
        # beta mean = a / (a + b)
        val = utils.failure_probability('x', _failure('beta', 2.0, 3.0))
        self.assertAlmostEqual(val, 0.4, delta=1e-6)

    def test_lognormal_returns_median(self):
        # lognormal median = exp(mu)
        val = utils.failure_probability('x', _failure('ln', 0.0, 1.0))
        self.assertAlmostEqual(val, 1.0, delta=1e-6)

    def test_expected_value_returns_pa(self):
        val = utils.failure_probability('x', _failure('ev', 0.5))
        self.assertAlmostEqual(val, 0.5, delta=DELTA)

    def test_defaults_match_the_shipped_probabilities(self):
        """The nine probability fields ship with exactly the numbers their
        distributions amount to, so both QRA forms describe the same dispenser."""
        # Read off the fields rather than through get_prepped_param_dict, which needs a
        # session directory this test has no reason to set up.
        state = models.State()
        for probability, source in state.failure_probability_sources:
            with self.subTest(probability.slug):
                self.assertEqual(probability.value_raw,
                                 utils.failure_probability(source.slug, source.to_dict()))


class DispenserMultiInputTestCase(unittest.TestCase):
    """create_dispenser_multi_input builds the single 'failure_set' UQMultiInput."""

    def setUp(self):
        self.params = {
            'nozzle_po': _failure('beta', 2.0, 3.0),
            'nozzle_ftc': _failure('ln', 0.0, 1.0),
            'mvalve_ftc': _failure('ev', 0.001),
            'svalve_ftc': _failure('ev', 0.002),
            'svalve_ccf': _failure('ev', 0.003),
            'pvalve_fto': _failure('ev', 0.004),
            'coupling_ftc': _failure('ev', 0.005),
            'acc_fuel_overp': _failure('ev', 0.006),
            'acc_driveoff': _failure('ev', 0.007),
            'n_vehicles': 20,
            'n_fuelings': 10,
            'n_vehicle_days': 250,
        }

    def test_name_must_be_failure_set(self):
        out = utils.create_dispenser_multi_input(self.params)
        self.assertIsInstance(out, UQMultiInput)
        self.assertEqual(out.name, 'failure_set')  # backend requires this exact name

    def test_contains_nine_failures_plus_three_counts(self):
        out = utils.create_dispenser_multi_input(self.params)
        self.assertEqual(len(out.inputs), 12)
        names = [inp.name for inp in out.inputs]
        self.assertIn('Nozzle, pop-off', names)  # lowercase names must match backend
        self.assertIn('num_vehicles', names)
        self.assertIn('daily_fuelings', names)
        self.assertIn('vehicle_days', names)

    def test_distribution_types_map_correctly(self):
        out = utils.create_dispenser_multi_input(self.params)
        by_name = {inp.name: inp for inp in out.inputs}
        self.assertIsInstance(by_name['Nozzle, pop-off'], UncertainInput)
        self.assertEqual(by_name['Nozzle, pop-off'].distribution_type, 'beta')
        self.assertEqual(by_name['Nozzle, failure to close'].distribution_type, 'lognormal')
        self.assertIsInstance(by_name['Manual valve, failure to close'], ConstantInput)

    def test_vehicle_counts_are_constants(self):
        out = utils.create_dispenser_multi_input(self.params)
        by_name = {inp.name: inp for inp in out.inputs}
        self.assertEqual(by_name['num_vehicles'].value, 20)
        self.assertEqual(by_name['daily_fuelings'].value, 10)
        self.assertEqual(by_name['vehicle_days'].value, 250)


class IgnitionInputsTestCase(unittest.TestCase):
    """create_ignition_inputs splits ignition data into the three named UQMultiInputs."""

    def setUp(self):
        # Last row has no upper flow threshold (max is None).
        self.ign_data = [
            {'min': 0.0, 'max': 0.125, 'immed': 0.008, 'delay': 0.004, 'pooling': 0.01},
            {'min': 0.125, 'max': 6.25, 'immed': 0.053, 'delay': 0.027, 'pooling': 0.02},
            {'min': 6.25, 'max': None, 'immed': 0.23, 'delay': 0.12, 'pooling': 0.03},
        ]

    def test_returns_four_named_multi_inputs(self):
        flow, immed, delay, pooling = utils.create_ignition_inputs(self.ign_data)
        self.assertEqual(flow.name, 'flow_thresholds')
        self.assertEqual(immed.name, 'immed_ign_probs')
        self.assertEqual(delay.name, 'delayed_ign_probs')
        self.assertEqual(pooling.name, 'pooling_ign_probs')

    def test_flow_thresholds_skip_none_max(self):
        flow, *_ = utils.create_ignition_inputs(self.ign_data)
        # Only the two rows with a numeric max produce a threshold.
        self.assertEqual(len(flow.inputs), 2)

    def test_prob_lists_span_every_row(self):
        _, immed, delay, pooling = utils.create_ignition_inputs(self.ign_data)
        self.assertEqual(len(immed.inputs), 3)
        self.assertEqual(len(delay.inputs), 3)
        self.assertEqual(len(pooling.inputs), 3)
        self.assertAlmostEqual(immed.inputs[0].value, 0.008, delta=DELTA)
        self.assertAlmostEqual(delay.inputs[2].value, 0.12, delta=DELTA)
        self.assertAlmostEqual(pooling.inputs[2].value, 0.03, delta=DELTA)


class OccupantMultiInputsTestCase(unittest.TestCase):
    """create_occupant_multi_inputs builds one 'locations' group per occupant set."""

    @staticmethod
    def _group(descrip='Group', units=0, xd=2, xa=1.0, occupants=4):
        return {'occupants': occupants, 'descrip': descrip, 'units': units,
                'xd': xd, 'xa': xa, 'xb': 0.0,
                'yd': 2, 'ya': 0.0, 'yb': 0.0,
                'zd': 2, 'za': 1.0, 'zb': 0.0}

    def test_one_locations_group_per_set(self):
        out = utils.create_occupant_multi_inputs([self._group(), self._group(descrip='B')])
        self.assertEqual(len(out), 2)
        for grp in out:
            self.assertEqual(grp.name, 'locations')  # backend requires this exact name
            self.assertEqual(len(grp.inputs), 3)     # x, y, z

    def test_quantity_matches_occupant_count(self):
        out = utils.create_occupant_multi_inputs([self._group(occupants=7)])
        self.assertEqual(out[0].quantity, 7)

    def test_distribution_index_maps_to_type(self):
        # xd index: 0 normal, 1 uniform, 2 constant
        normal = utils.create_occupant_multi_inputs([self._group(xd=0, xa=1.0)])[0]
        x_in = next(i for i in normal.inputs if i.name == 'x')
        self.assertIsInstance(x_in, UncertainInput)
        self.assertEqual(x_in.distribution_type, 'normal')

        constant = utils.create_occupant_multi_inputs([self._group(xd=2, xa=3.0)])[0]
        x_in = next(i for i in constant.inputs if i.name == 'x')
        self.assertIsInstance(x_in, ConstantInput)
        self.assertAlmostEqual(x_in.value, 3.0, delta=DELTA)

    def test_units_convert_to_meters(self):
        # units index 1 == inches; a constant x of 1.0 in becomes 0.0254 m
        grp = utils.create_occupant_multi_inputs([self._group(units=1, xd=2, xa=1.0)])[0]
        x_in = next(i for i in grp.inputs if i.name == 'x')
        self.assertAlmostEqual(x_in.value, 0.0254, delta=1e-6)


class ParseQraResultsTestCase(unittest.TestCase):
    """The result parser extracts effects for both explosion outcome keys."""

    def _results(self, pool_effects=None):
        # pool_effects None means no pooling (backend returns None per location).
        if pool_effects is None:
            pool_effects = [None, None]
        return {'leak_results': {'100%': {
            'leak_diam': 5.0,
            'outcomes': {
                'Jet Fire': {'effects': [10.0, 20.0]},
                'Jet Explosion': {'effects': [(1.0, 0.1), (2.0, 0.2)]},  # (overp, impulse) per location
                'Pool Explosion': {'effects': pool_effects},
            },
        }}}

    @mock.patch('hyramgui.models.qra_analyses.plot_effect_positions')
    def test_position_arrays_extracted(self, _plot):
        locations = [(1.0, 0.0, 1.0), (2.0, 0.0, 2.0)]
        with tempfile.TemporaryDirectory() as d:
            out = qra_analyses._parse_qra_results(self._results(), locations, Path(d), 'now')

        self.assertEqual(out['position_qrads'].shape, (1, 2))
        self.assertEqual(list(out['position_qrads'][0]), [10.0, 20.0])
        self.assertEqual(list(out['position_overps'][0]), [1.0, 2.0])
        self.assertAlmostEqual(out['position_impulses'][0][1], 0.2, delta=DELTA)
        # No pooling: pool effects stay zero and the section flag is off.
        self.assertFalse(out['has_pool_effects'])
        self.assertEqual(list(out['position_pool_overps'][0]), [0.0, 0.0])

    @mock.patch('hyramgui.models.qra_analyses.plot_effect_positions')
    def test_pool_explosion_effects_extracted(self, _plot):
        locations = [(1.0, 0.0, 1.0), (2.0, 0.0, 2.0)]
        results = self._results(pool_effects=[(3.0, 0.3), (4.0, 0.4)])
        with tempfile.TemporaryDirectory() as d:
            out = qra_analyses._parse_qra_results(results, locations, Path(d), 'now')

        self.assertTrue(out['has_pool_effects'])
        self.assertEqual(list(out['position_pool_overps'][0]), [3.0, 4.0])
        self.assertAlmostEqual(out['position_pool_impulses'][0][1], 0.4, delta=DELTA)

    @mock.patch('hyramgui.models.qra_analyses.plot_effect_positions')
    def test_renamed_explosion_key_does_not_raise(self, _plot):
        # Old code keyed on 'Explosion' and would KeyError on this current-schema dict.
        locations = [(1.0, 0.0, 1.0), (2.0, 0.0, 2.0)]
        with tempfile.TemporaryDirectory() as d:
            qra_analyses._parse_qra_results(self._results(), locations, Path(d), 'now')  # no raise


class PoolingQraEndToEndTestCase(unittest.TestCase):
    """A real liquid-release QRA driven through the GUI entry point, do_qra_analysis.

    The ParseQraResultsTestCase cases above feed _parse_qra_results a mocked 'Pool
    Explosion' effects list. This closes the loop from the other side: it runs an actual
    cryogenic-liquid QRA from a GUI State and asserts the backend produces the pool-
    explosion effects the results page binds to -- has_pool_effects and the per-position
    pool overpressure/impulse arrays. The default gas release is the negative control.

    do_qra_analysis runs inside the spawned analysis process in the app, so the normal
    end-to-end suite never records this path; calling it in-process here does.
    """

    def setUp(self):
        import hyramgui
        app_settings.BASE_DIR = Path(hyramgui.__file__).resolve().parent
        self._tmp = tempfile.TemporaryDirectory()
        app_settings.SESSION_DIR = Path(self._tmp.name)
        self._handlers_before = list(app_settings.root.handlers)
        app_settings.init()

    def tearDown(self):
        # Windows requires the session log to close before its temporary directory.
        for handler in list(app_settings.root.handlers):
            if handler not in self._handlers_before:
                app_settings.root.removeHandler(handler)
                handler.close()  # Handler.close() does not close an inherited stream
        self._tmp.cleanup()

    def _run(self, state):
        params = state.get_prepped_param_dict()
        params.update(session_dir=Path(self._tmp.name), analysis_name='PoolTest', seed=1)
        return qra_analyses.do_qra_analysis(1, params, {})

    def test_liquid_release_with_pooling_produces_pool_explosion_effects(self):
        state = models.State()
        # A cryogenic liquid (saturated) release, at a pressure between ambient and H2's
        # critical (~1.3 MPa) so the saturated state is valid; the default 35 MPa is not.
        state.rel_phase.value = PhaseType.sliq
        state.rel_p.value = 1.0  # MPa
        # Nonzero pooling and delayed ignition at every flow threshold, so a pool
        # explosion can actually occur (pooling requires a delayed ignition over the pool).
        for band in state.ignition_data:
            band['pooling'] = 0.5
            band['delay'] = max(band['delay'] or 0.0, 0.1)

        results = self._run(state)
        self.assertEqual(results['status'], 1, results.get('message'))
        data = results['data']

        self.assertTrue(data['has_pool_effects'])
        pool_overps = np.asarray(data['position_pool_overps'])
        self.assertEqual(pool_overps.shape[0], 5)  # one row per leak size
        self.assertGreater(np.nanmax(pool_overps), 0.0)
        # The pooling outcome carries real probability at the largest (100%) leak.
        pool_outcome = data['leak_results']['100%']['outcomes']['Pool Explosion']
        self.assertGreater(pool_outcome['prob'], 0.0)

    def test_default_gas_release_has_no_pool_effects(self):
        # Negative control: the default fluid/gas release cannot pool, so the section flag
        # stays off and the pool arrays stay zero.
        results = self._run(models.State())
        self.assertEqual(results['status'], 1, results.get('message'))
        data = results['data']

        self.assertFalse(data['has_pool_effects'])
        self.assertEqual(float(np.nanmax(np.asarray(data['position_pool_overps']))), 0.0)


if __name__ == '__main__':
    unittest.main()


class InputsTabDataTestCase(unittest.TestCase):
    """The results page's Inputs tab reports what the analysis was actually given.

    These read the formatted payloads the tables are built from; the page itself is
    covered by the QML-load smoke test."""

    def setUp(self):
        from hyramgui.forms.results import AnalysisResultsForm
        self.state = models.State()
        self.form = AnalysisResultsForm(1, 'qra', self.state)
        self.form.update_from_state_object(self.state)

    def test_occupants_are_reported_in_meters(self):
        """However the table was filled in, the analysis ran on meters and that is
        what the results report."""
        self.state.set_occupant_positions([
            {'descrip': 'Attendant', 'hours': 500, 'units': 2, 'x': 1.0, 'y': 0.0, 'z': 2.0},
        ])
        rows = json.loads(self.form.qra_occupant_data)
        self.assertEqual(self.form.qra_occupant_count, 1)
        self.assertEqual(rows[0]['descrip'], 'Attendant')
        self.assertEqual(rows[0]['hours'], '500')
        self.assertAlmostEqual(float(rows[0]['x']), 0.3048, delta=1e-6)
        self.assertAlmostEqual(float(rows[0]['z']), 0.6096, delta=1e-6)

    def test_an_unnamed_occupant_still_has_a_row(self):
        self.state.set_occupant_positions([
            {'descrip': '  ', 'hours': 100, 'units': 0, 'x': 1.0, 'y': 0.0, 'z': 1.0}])
        self.assertEqual(json.loads(self.form.qra_occupant_data)[0]['descrip'], '(unnamed)')

    def test_every_dispenser_failure_is_reported(self):
        rows = json.loads(self.form.qra_failure_data)
        self.assertEqual(len(rows), 9)
        self.assertEqual(rows[0]['name'], 'Nozzle (pop-off)')
        self.assertAlmostEqual(float(rows[0]['probability']),
                               self.state.p_nozzle_po.value_raw, delta=1e-11)

    def test_a_cleared_failure_probability_reports_blank(self):
        """value_raw is None once the user clears the field; formatting it raw
        would raise inside a Qt-swallowed property read and kill the table."""
        self.state.p_nozzle_po.value = None
        rows = json.loads(self.form.qra_failure_data)
        row = next(r for r in rows if r['name'] == 'Nozzle (pop-off)')
        self.assertEqual(row['probability'], '')

    def test_every_component_is_reported_including_the_absent_ones(self):
        """A reader checking what the analysis was given needs to see a zero
        quantity as much as a nonzero one."""
        rows = json.loads(self.form.qra_component_leak_data)
        self.assertEqual(len(rows), len(self.state.component_leak_freqs))
        by_name = {row['name']: row for row in rows}
        self.assertEqual(by_name['Compressor']['quantity'], '1')
        self.assertNotEqual(by_name['Compressor']['d01'], '')

    def test_overrides_are_reported_only_when_set(self):
        self.assertEqual(json.loads(self.form.qra_leak_override_data), [])
        self.state.override_1.value = 1e-4
        rows = json.loads(self.form.qra_leak_override_data)
        self.assertEqual(len(rows), 5)
        self.assertEqual([row['size'] for row in rows], ['0.01%', '0.1%', '1%', '10%', '100%'])
        self.assertEqual(rows[2]['frequency'], '0.0001')
        self.assertEqual(rows[0]['frequency'], 'from fault tree')

    def test_composition_is_reported_only_for_a_blend(self):
        self.assertEqual(json.loads(self.form.qra_fuel_composition), [])
        self.state.conc_h2.value = 80
        self.state.conc_ch4.value = 20
        rows = json.loads(self.form.qra_fuel_composition)
        self.assertEqual([row['species'] for row in rows], ['Hydrogen', 'Methane'])
        self.assertEqual([row['percent'] for row in rows], ['80', '20'])


class ReleaseSpeciesTestCase(unittest.TestCase):
    """How the fuel reaches the backend.

    A mixture has no fluid name, so it travels as its composition; the form's own key
    for it ('man', 'nist1') is not something the fluid library can resolve."""

    def test_a_pure_fuel_goes_by_name(self):
        expected = {'h2': 'Hydrogen', 'ch4': 'Methane', 'c3h8': 'n-Propane'}
        for key, name in expected.items():
            with self.subTest(key):
                self.assertEqual(utils.release_species(key, {'ignored': 1.0}), name)

    def test_a_mixture_goes_as_its_composition(self):
        composition = {'Methane': 0.9, 'Ethane': 0.1}
        for key in ('man', 'nist1', 'nist2', 'rg2', 'gu1', 'gu2'):
            with self.subTest(key):
                self.assertEqual(utils.release_species(key, composition), composition)

    def test_the_qra_and_the_physics_analyses_agree(self):
        """The QRA and the physics analyses must resolve the release fluid
        identically; they share the rule that decides it."""
        state = models.State()
        state.conc_h2.value = 80
        state.conc_ch4.value = 20
        params = state.get_prepped_param_dict()
        self.assertEqual(utils.release_species(params['fuel'], params['species_dict']),
                         state._get_backend_species())


class SpeciesNamesTestCase(unittest.TestCase):
    """Every species must be named the way the backend's fluid library names it.

    The form's keys are chemical formulas; some are CoolProp aliases and some are not,
    and the backend matches them exactly and case-sensitively. Getting this wrong meant
    a mixture was rejected on the first species whose name missed."""

    def test_every_species_name_is_one_the_backend_accepts(self):
        for species in models.species_dict.values():
            if not species.coolprop:  # the 'blend' placeholder is not a species
                continue
            with self.subTest(species.name):
                self.assertEqual(FluidSpecParser.parse_fluid_key(species.coolprop),
                                 species.coolprop,
                                 'should already be the canonical name')

    def test_every_preset_mixture_is_named_acceptably(self):
        state = models.State()
        for mix in ('nist1', 'nist2', 'rg2', 'gu1', 'gu2'):
            with self.subTest(mix):
                state.fuel_mix.value = mix
                state.set_fuel_mix(mix)
                composition = state._get_prepped_conc_dict_for_backend()
                self.assertGreater(len(composition), 1)
                # Raises if any name is not one the backend knows.
                FluidSpecParser.update_keys(composition)
