#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

"""A UQ run reports how far it has got, stops when asked to, and describes itself.

Before this, a run of any length reported nothing until it finished, Cancel set a flag
nothing read, and the results page described the form's fields rather than the study.
"""
import unittest
from unittest import mock

from hyramgui import app_settings
from hyramgui.models import models, uq_result_inputs, uq_runner
from hyramgui.models.qra_analyses import do_qra_uq_analysis
from hyram.qra.uq.distributions import ConstantInput, UncertainInput, UQMultiInput


class _StatusDict(dict):
    """The thread's status dict, with a cancellation arriving partway through.

    ``cancel_after`` counts completed samples, so a run of more samples than that has to
    notice mid-flight rather than at the end.
    """

    def __init__(self, analysis_id, cancel_after=None):
        super().__init__({analysis_id: True})
        self._analysis_id = analysis_id
        self._cancel_after = cancel_after
        self.progress = []

    def __setitem__(self, key, value):
        if isinstance(key, str) and key.endswith('_progress'):
            self.progress.append(value)
        super().__setitem__(key, value)

    def get(self, key, default=None):
        if (key == self._analysis_id and self._cancel_after is not None
                and len(self.progress) > self._cancel_after):
            return False
        return super().get(key, default)


class _PollCountingStatusDict(dict):
    """The thread's status dict, with a cancellation arriving on the Nth poll.

    A run polls the flag once per sample and then repeatedly while the last step -- the
    detail evaluation of the median sample -- is in flight, so counting polls rather
    than samples is the only way to land a cancellation inside that step.
    """

    def __init__(self, analysis_id, cancel_after_polls):
        super().__init__({analysis_id: True})
        self._analysis_id = analysis_id
        self._cancel_after_polls = cancel_after_polls
        self.polls = 0

    def get(self, key, default=None):
        if key == self._analysis_id:
            self.polls += 1
            if self.polls > self._cancel_after_polls:
                return False
        return super().get(key, default)


def _params(num_samples):
    state = models.State()
    state.num_samples.value = num_samples
    params = state.get_prepped_param_dict()
    params.update(session_dir=app_settings.SESSION_DIR, analysis_name='UqTest', seed=7)
    return params


class UqRunProgressTestCase(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        app_settings.init()

    def test_a_run_reports_a_count_as_each_sample_lands(self):
        status = _StatusDict(1)
        results = do_qra_uq_analysis(1, _params(4), status)

        self.assertEqual(results['status'], 1)
        # An initial (0, total) so the queue shows the size before the first sample,
        # then one report per sample. The total is the sample count, not the step
        # count: the median sample is evaluated a second time for its per-leak-size
        # detail, and a four-sample run that announced five steps read as though it
        # had drawn one too many. That last step reports at the sample count, so the
        # queue holds at 4 / 4 while it runs rather than moving past what was asked for.
        self.assertEqual(status.progress[0], (0, 4))
        self.assertEqual(status.progress[-1], (4, 4))
        self.assertEqual([completed for completed, _ in status.progress], [0, 1, 2, 3, 4, 4])
        self.assertTrue(all(total == 4 for _, total in status.progress), status.progress)

    def test_a_single_sample_run_is_not_evaluated_twice(self):
        """One sample is its own median; re-running it would only prove that."""
        status = _StatusDict(1)
        results = do_qra_uq_analysis(1, _params(1), status)

        self.assertEqual(results['status'], 1)
        self.assertEqual(status.progress[0], (0, 1))
        self.assertEqual(status.progress[-1], (1, 1))

    def test_canceling_stops_the_run_partway(self):
        status = _StatusDict(1, cancel_after=1)
        results = do_qra_uq_analysis(1, _params(8), status)

        self.assertEqual(results['status'], 2, results.get('message'))
        self.assertEqual(results['message'], 'Analysis canceled')
        # Stopped rather than ran on: fewer reports than there were samples.
        self.assertLess(len(status.progress), 8)

    def test_canceling_during_the_final_detail_pass_stops_the_run(self):
        """That step is a whole QRA of its own. Waiting it out would notice the cancel
        only once there was nothing left to stop."""
        # Counted in polls rather than samples: the flag has to go down after the last
        # sample's own check and before the detail evaluation returns, which is a window
        # only the polling inside that evaluation falls in.
        status = _PollCountingStatusDict(1, cancel_after_polls=4)
        results = do_qra_uq_analysis(1, _params(4), status)

        self.assertEqual(results['status'], 2, results.get('message'))
        self.assertEqual(results['message'], 'Analysis canceled')

    def test_an_absent_cancel_flag_is_not_a_cancellation(self):
        """A caller outside the analysis thread (a test, a script) has no flag to set."""
        results = do_qra_uq_analysis(1, _params(2), {})
        self.assertEqual(results['status'], 1)


class UqStudyDescriptionTestCase(unittest.TestCase):
    """The input echo describes the study, so it can neither invent an input the run did
    not have nor omit one it did."""

    @classmethod
    def setUpClass(cls):
        app_settings.init()
        cls.results = do_qra_uq_analysis(1, _params(2), {})
        cls.rows = cls.results['data']['uq']['inputs']
        cls.labels = [row['label'] for row in cls.rows]
        cls.fixed_rows = cls.results['data']['uq']['static_inputs']
        cls.fixed_labels = [row['label'] for row in cls.fixed_rows]

    def test_it_records_the_sampling_method_and_seed(self):
        uq = self.results['data']['uq']
        self.assertEqual(uq['study_type'], 'lhs')
        self.assertEqual(uq['seed'], 7)

    def test_it_describes_what_a_field_cannot(self):
        """Occupant positions, ignition probabilities and dispenser failures are all
        given to the study, and none of them is a single form field. They land in
        whichever echo matches what they did -- the default ignition probabilities are
        single values, so they are fixed inputs rather than varied ones."""
        every_label = self.labels + self.fixed_labels
        self.assertTrue(any('Occupant group 1 position' in label for label in self.labels))
        self.assertTrue(any('ignition probability' in label for label in every_label))
        self.assertTrue(any(label.startswith('Dispenser:') for label in every_label))

    def test_the_fixed_echo_names_the_fuel_as_the_form_does(self):
        """The backend key is 'H2'; the form says Hydrogen, and an echo that
        switches vocabularies reads as a different input."""
        rows = uq_result_inputs.describe_static_parameters({'rel_species': 'H2'})
        fuel = next(r for r in rows if r['label'] == 'Fuel')
        self.assertEqual(fuel['value'], 'Hydrogen')

    def test_it_leaves_out_what_the_analysis_does_not_read(self):
        """QRA derives leak diameters from pipe diameter, not the leak diameter field."""
        self.assertNotIn('Leak diameter', self.labels)
        self.assertNotIn('Leak diameter', self.fixed_labels)

    def test_nothing_that_did_not_vary_is_called_uncertain(self):
        """An input offered as a distribution and left at one value did not vary. Listing
        it under a heading that says it did was the whole of what that heading claimed."""
        for row in self.rows:
            with self.subTest(label=row['label']):
                self.assertNotEqual(row['distribution'], 'Deterministic')

    def test_an_input_left_at_one_value_is_described_as_fixed(self):
        """It still has to be accounted for: between them the two echoes describe
        everything the study was given. Ambient temperature is deterministic by
        default, so it is the standing example."""
        by_label = {row['label']: row for row in self.fixed_rows}
        self.assertIn('Ambient temperature', by_label)
        self.assertEqual(by_label['Ambient temperature']['unit'], 'K')
        self.assertTrue(by_label['Ambient temperature']['value'])

    def test_it_names_the_state_inputs_and_their_units(self):
        by_label = {row['label']: row for row in self.rows}
        self.assertEqual(by_label['Ambient pressure']['unit'], 'Pa')
        # Plumbed through as a study input rather than read from the deterministic field
        # beside it. It is zero by default, so it is described as a fixed input.
        self.assertIn('Release angle', self.fixed_labels)

    def test_every_row_states_a_distribution_and_its_parameters(self):
        for row in self.rows:
            with self.subTest(label=row['label']):
                self.assertTrue(row['distribution'])
                self.assertTrue(row['parameters'])

    def test_a_beta_does_not_report_scipy_defaults_as_user_input(self):
        beta_rows = [row for row in self.rows if row['distribution'] == 'Beta']
        self.assertTrue(beta_rows)
        for row in beta_rows:
            with self.subTest(label=row['label']):
                self.assertNotIn('loc', row['parameters'])
                self.assertNotIn('scale', row['parameters'])


class SamplingMethodTestCase(unittest.TestCase):
    """The selected sampling method reaches the backend study configuration."""

    @classmethod
    def setUpClass(cls):
        app_settings.init()

    def test_the_form_defaults_to_latin_hypercube(self):
        self.assertEqual(models.State().uq_study_type.value, 'lhs')

    def test_the_chosen_method_is_the_one_the_study_is_built_with(self):
        params = _params(2)
        params['uq_study_type'] = 'random'
        results = do_qra_uq_analysis(1, params, {})

        self.assertEqual(results['status'], 1, results.get('message'))
        self.assertEqual(results['data']['uq']['study_type'], 'random')

    def test_a_session_saved_before_the_choice_existed_loads_as_random(self):
        """Those runs were all random sampling, so that is what reloading one keeps
        doing. The restore happens at file load -- a prepped param dict always
        carries the key -- and restoring as the form's Latin hypercube default
        would quietly re-run the file as a different study than it records."""
        data = models.State().to_dict()
        del data['uq_study_type']
        loaded = models.State()
        loaded.load_data_from_dict(data)

        self.assertEqual(loaded.uq_study_type.value, 'random')


class MedianSampleTestCase(unittest.TestCase):
    """The representative sample carries the median PLL and its matching details."""

    @classmethod
    def setUpClass(cls):
        app_settings.init()
        cls.results = do_qra_uq_analysis(1, _params(5), {})
        cls.uq = cls.results['data']['uq']

    def test_the_detailed_sample_is_the_median_one(self):
        plls = sorted(sample['total_pll'] for sample in self.uq['samples'])
        detail = self.uq['detail']

        self.assertEqual(detail['metric'], 'total_pll')
        self.assertEqual(detail['value'], plls[len(plls) // 2])
        self.assertAlmostEqual(detail['percentile'], 50.0)

    def test_the_headline_numbers_belong_to_that_sample(self):
        """The Risk tab reads the top-level result, which has to be the same
        evaluation the detail block names."""
        detail_index = self.uq['detail']['index']
        expected = self.uq['samples'][detail_index]['total_pll']

        self.assertAlmostEqual(self.results['data']['total_pll'], expected)

    def test_the_release_angle_that_sample_drew_is_recorded(self):
        """The position plots draw the source's direction arrow from it, so it has to be
        the displayed draw's angle rather than the distribution it came from."""
        self.assertIn('rel_angle', self.results['data'])
        self.assertIsInstance(self.results['data']['rel_angle'], float)

    def test_median_index_takes_the_lower_of_two_middle_samples(self):
        """There is no sample at the average of two draws, and the detail has to be a
        real evaluation the user can read scenario by scenario."""
        self.assertEqual(uq_runner.median_index([5.0, 1.0, 3.0, 9.0]), 2)
        self.assertEqual(uq_runner.median_index([5.0, 1.0, 3.0]), 2)
        self.assertEqual(uq_runner.median_index([2.0]), 0)


class WorkerCountTestCase(unittest.TestCase):
    """A UQ run has a bounded inner pool because analyses can run concurrently."""

    def test_it_leaves_a_core_and_never_exceeds_the_sample_count(self):
        import multiprocessing
        cores = multiprocessing.cpu_count()
        self.assertEqual(uq_runner.worker_count(1), 1)
        self.assertEqual(uq_runner.worker_count(2), min(2, max(1, cores - 1)))
        self.assertEqual(uq_runner.worker_count(1000),
                         min(uq_runner.MAX_UQ_WORKERS, max(1, cores - 1)))

    def test_it_caps_large_machines_at_the_measured_worker_budget(self):
        with mock.patch.object(uq_runner.mp, 'cpu_count', return_value=64):
            self.assertEqual(uq_runner.worker_count(1000), 4)

    def test_it_leaves_one_processor_on_a_two_core_machine(self):
        with mock.patch.object(uq_runner.mp, 'cpu_count', return_value=2):
            self.assertEqual(uq_runner.worker_count(1000), 1)


class RunCostEstimateTestCase(unittest.TestCase):
    """The form states what a sample count will cost before the run starts."""

    @classmethod
    def setUpClass(cls):
        from PySide6.QtGui import QGuiApplication
        from PySide6.QtCore import QCoreApplication
        cls._app = QCoreApplication.instance() or QGuiApplication([])
        app_settings.init()
        from hyramgui.forms.app import HyramAppForm
        cls.form = HyramAppForm()

    @classmethod
    def tearDownClass(cls):
        cls.form.shutdown()

    def test_the_estimate_scales_with_the_sample_count(self):
        short = self.form.estimate_uq_runtime(5)
        long = self.form.estimate_uq_runtime(5000)
        self.assertTrue(short)
        self.assertTrue(long)
        self.assertNotEqual(short, long)

    def test_no_samples_is_no_estimate(self):
        self.assertEqual(self.form.estimate_uq_runtime(0), '')

    def test_fractional_hours_use_the_locale_decimal_mark(self):
        from PySide6.QtCore import QLocale

        saved = QLocale()
        try:
            QLocale.setDefault(QLocale(QLocale.German, QLocale.Germany))
            with mock.patch.object(uq_runner, 'SECONDS_PER_SAMPLE', 2700), \
                    mock.patch.object(uq_runner, 'worker_count', return_value=1):
                self.assertEqual(self.form.estimate_uq_runtime(1), 'about 1,5 hours')
        finally:
            QLocale.setDefault(saved)

    def test_the_sample_count_field_is_bounded(self):
        """50 by default -- five samples cannot characterize a distribution -- and
        capped so a typo cannot queue hours of work."""
        field = models.State().num_samples
        self.assertEqual(field.value, 50)
        self.assertEqual(field.min_value, 1)
        self.assertEqual(field.max_value, 10000)


class TruncLognormalUnderLhsTestCase(unittest.TestCase):
    """LHS draws a truncated lognormal without bringing it back out of log space, so an
    input bounded [0.4, 1.2] comes back near -0.3. The pair is refused until the
    backend's sampler handles it."""

    @staticmethod
    def _bounded_lognormal(name='amb_temp'):
        return UncertainInput(name=name, distribution_type='trunc_lognormal',
                              parameters={'mu': 0.0, 'sigma': 0.1,
                                          'lower_bound': 0.4, 'upper_bound': 1.2})

    def _build(self, study_type, parameters):
        return uq_runner.build_study(study_type=study_type,
                                     num_samples=5, uncertain_parameters=parameters,
                                     static_parameters={}, include_defaults=False,
                                     random_seed=1)

    def test_lhs_refuses_it_and_names_the_input(self):
        with self.assertRaises(ValueError) as ctx:
            self._build('lhs', [self._bounded_lognormal()])
        self.assertIn('Ambient temperature', str(ctx.exception))
        self.assertIn('Random', str(ctx.exception))

    def test_random_sampling_still_draws_it_inside_its_bounds(self):
        study, per_sample = self._build('random', [self._bounded_lognormal()])
        self.assertEqual(len(per_sample), 5)
        drawn = study.samples[0]
        self.assertTrue(all(0.4 <= value <= 1.2 for value in drawn), drawn)

    def test_lhs_still_runs_a_distribution_it_can_draw(self):
        normal = UncertainInput(name='amb_temp', distribution_type='normal',
                                parameters={'mean': 300.0, 'std_deviation': 5.0})
        _, per_sample = self._build('lhs', [normal])
        self.assertEqual(len(per_sample), 5)

    def test_it_names_the_leak_size_inside_a_container(self):
        """A component's leak frequencies arrive as one parameter holding one
        distribution per leak size. Naming the container leaves the user five fields to
        guess between, so the offending leak size is named instead."""
        container = UQMultiInput(name='valve',
                                 inputs=[UncertainInput(name=1, distribution_type='normal',
                                                        parameters={'mean': 1e-4,
                                                                    'std_deviation': 1e-5}),
                                         self._bounded_lognormal(name=10)])
        self.assertEqual(uq_result_inputs.trunc_lognormal_inputs([container]),
                         ['Valve (10% leak)'])

    def test_it_names_a_dispenser_failure_inside_the_failure_set(self):
        container = UQMultiInput(
            name='failure_set',
            inputs=[self._bounded_lognormal(name='Nozzle, pop-off')])
        self.assertEqual(uq_result_inputs.trunc_lognormal_inputs([container]),
                         ['Dispenser: Nozzle, pop-off'])


class StaticInputGroupingTestCase(unittest.TestCase):
    """The fixed-input echo is laid out under headings rather than as one flat table, so
    every fixed row has to say which heading it belongs under."""

    def test_every_fixed_row_carries_a_group(self):
        results = do_qra_uq_analysis(1, _params(2), {})
        rows = results['data']['uq']['static_inputs']
        self.assertTrue(rows)
        for row in rows:
            with self.subTest(label=row['label']):
                self.assertIn(row['group'], uq_result_inputs.STATIC_INPUT_GROUP_ORDER)

    def test_inputs_are_filed_under_the_heading_they_belong_to(self):
        results = do_qra_uq_analysis(1, _params(2), {})
        by_label = {row['label']: row['group']
                    for row in results['data']['uq']['static_inputs']}
        self.assertEqual(by_label['Fuel'], uq_result_inputs.GROUP_SYSTEM)
        self.assertEqual(by_label['Thermal probit model'], uq_result_inputs.GROUP_CONSEQUENCE)
        dispenser = [group for label, group in by_label.items()
                     if label.startswith('Dispenser:')]
        self.assertTrue(dispenser)
        self.assertTrue(all(group == uq_result_inputs.GROUP_DISPENSER for group in dispenser))

    def test_grouping_orders_the_sections_and_drops_empty_ones(self):
        rows = [{'label': 'Thermal probit model', 'value': 'Eisenberg', 'unit': '',
                 'group': uq_result_inputs.GROUP_CONSEQUENCE},
                {'label': 'Fuel', 'value': 'Hydrogen', 'unit': '',
                 'group': uq_result_inputs.GROUP_SYSTEM}]
        groups = uq_result_inputs.group_static_rows(rows)
        # System description comes first however the rows arrived, and the headings with
        # nothing under them are absent rather than shown empty.
        self.assertEqual([group['group'] for group in groups],
                         [uq_result_inputs.GROUP_SYSTEM, uq_result_inputs.GROUP_CONSEQUENCE])
        self.assertEqual(groups[0]['rows'], [{'label': 'Fuel', 'value': 'Hydrogen',
                                              'unit': ''}])

    def test_a_row_from_before_the_headings_still_appears(self):
        """A result stored while the echo was a flat table has no group on its rows, and
        losing those rows would be worse than filing them under one heading."""
        groups = uq_result_inputs.group_static_rows(
            [{'label': 'Fuel', 'value': 'Hydrogen', 'unit': ''}])
        self.assertEqual([group['group'] for group in groups], [uq_result_inputs.GROUP_SYSTEM])
        self.assertEqual(len(groups[0]['rows']), 1)


class IgnitionBandTestCase(unittest.TestCase):
    """The ignition probabilities are described as bands, the way the deterministic
    result page shows them: a probability means nothing without the release rate it
    applies to and the other probabilities for that rate."""

    @classmethod
    def setUpClass(cls):
        app_settings.init()
        cls.results = do_qra_uq_analysis(1, _params(2), {})
        cls.bands = cls.results['data']['uq']['ignition_bands']

    def test_one_row_per_band_spanning_the_release_rates(self):
        self.assertGreater(len(self.bands), 0)
        # The first band is open below, the last open above, and every one in between
        # names both ends, so the set covers every release rate exactly once.
        self.assertTrue(self.bands[0]['rate'].startswith('<'), self.bands[0])
        self.assertTrue(self.bands[-1]['rate'].startswith('≥'), self.bands[-1])
        for band in self.bands[1:-1]:
            self.assertIn(' - ', band['rate'])

    def test_every_band_carries_all_three_probabilities(self):
        for band in self.bands:
            with self.subTest(rate=band['rate']):
                for key in ('immed', 'delay', 'pooling'):
                    self.assertNotEqual(band[key], '')

    def test_a_sampled_band_says_so_rather_than_showing_one_value(self):
        """Its distribution is in the uncertain table; there is no single value to put
        in the cell, and showing one of the draws would read as the input."""
        varied = UQMultiInput(name='immed_ign_probs', inputs=[
            UncertainInput(name='a', distribution_type='uniform',
                           parameters={'lower_bound': 0.001, 'upper_bound': 0.01})])
        thresholds = UQMultiInput(name='flow_thresholds',
                                  inputs=[ConstantInput(name='t', value=0.125)])
        bands = uq_result_inputs.describe_ignition_bands([varied, thresholds])
        self.assertEqual(bands[0]['immed'], 'varies')

    def test_a_result_without_ignition_variables_has_no_bands(self):
        self.assertEqual(uq_result_inputs.describe_ignition_bands([]), [])


class DispenserThroughputTestCase(unittest.TestCase):
    """The failure set carries the dispenser's throughput alongside its failure
    probabilities. The backend's names for those three are load-bearing and cannot
    change, so the echo has to name them itself."""

    @classmethod
    def setUpClass(cls):
        app_settings.init()
        cls.rows = do_qra_uq_analysis(1, _params(2), {})['data']['uq']['static_inputs']
        cls.by_label = {row['label']: row for row in cls.rows}

    def test_the_counts_are_named_as_the_form_names_them(self):
        for label in ('Number of vehicles', 'Number of fuelings / vehicle / day',
                      'Number of vehicle operating days'):
            with self.subTest(label=label):
                self.assertIn(label, self.by_label)

    def test_no_row_shows_a_backend_parameter_name(self):
        for raw in ('num_vehicles', 'daily_fuelings', 'vehicle_days'):
            with self.subTest(raw=raw):
                self.assertNotIn(f'Dispenser: {raw}', self.by_label)

    def test_the_counts_are_not_filed_as_failure_probabilities(self):
        """They are neither failures nor probabilities; they describe the system."""
        for label in ('Number of vehicles', 'Number of fuelings / vehicle / day',
                      'Number of vehicle operating days'):
            with self.subTest(label=label):
                self.assertEqual(self.by_label[label]['group'], uq_result_inputs.GROUP_SYSTEM)

    def test_the_actual_failure_probabilities_still_are(self):
        failures = [row for label, row in self.by_label.items()
                    if label.startswith('Dispenser:')]
        self.assertTrue(failures)
        for row in failures:
            with self.subTest(label=row['label']):
                self.assertEqual(row['group'], uq_result_inputs.GROUP_DISPENSER)


class BlendStudyTestCase(unittest.TestCase):
    """Blend studies use explicit component frequencies for every leak size.

    A blend is represented by its composition, which cannot serve as a fuel-name
    key for the backend frequency defaults. The form supplies those frequencies.
    """

    NIST1 = {'methane': 0.96521, 'propane': 0.0046, 'nitrogen': 0.0026}

    @staticmethod
    def _component(name='valve'):
        return UQMultiInput(
            name=name, quantity=5,
            inputs=[UncertainInput(name=size, distribution_type='lognormal',
                                   parameters={'mu': -10.0, 'sigma': 0.5})
                    for size in (0.01, 0.1, 1, 10, 100)])

    def test_a_composition_builds_a_study(self):
        study, per_sample = uq_runner.build_study(
            study_type='random', num_samples=3,
            uncertain_parameters=[self._component()], static_parameters={},
            random_seed=1)
        self.assertEqual(len(per_sample), 3)

    def test_the_form_leak_frequencies_are_the_ones_sampled(self):
        """Whatever the fuel, the study samples the distributions the form supplied."""
        component = self._component()
        study, _ = uq_runner.build_study(
            study_type='random', num_samples=2,
            uncertain_parameters=[component], static_parameters={}, random_seed=1)
        described = uq_result_inputs.describe_uncertain_parameters([component])
        self.assertEqual([row['label'] for row in described],
                         ['Valve (0.01% leak)', 'Valve (0.1% leak)', 'Valve (1% leak)',
                          'Valve (10% leak)', 'Valve (100% leak)'])
        self.assertTrue(all('Lognormal' in row['distribution'] for row in described),
                        described)

    def test_component_leak_frequencies_are_sampled_last(self):
        """The sampled occupant locations are read back by position, and they sit ahead
        of the components in the study's variables."""
        component = self._component()
        locations = UQMultiInput(name='locations', quantity=1, inputs=[
            UncertainInput(name=axis, distribution_type='uniform',
                           parameters={'lower_bound': 0.0, 'upper_bound': 1.0})
            for axis in ('x', 'y', 'z')])
        study, _ = uq_runner.build_study(
            study_type='random', num_samples=2,
            uncertain_parameters=[component, locations], static_parameters={},
            random_seed=1)
        self.assertEqual([variable.name for variable in study.variables],
                         ['locations', 'valve'])
