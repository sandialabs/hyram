#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

"""Shaping of the UQ QRA results payload.

These are the fast, multiprocessing-free checks on the reduction that turns a
full UQ sample set into what the results page displays. The end-to-end run that
proves a real analysis produces this shape lives in
``test_analyses.py::DefaultAnalysisTestCase``.
"""
import csv
import json
import tempfile
import math
import os
import unittest
from pathlib import Path

import numpy as np
from PySide6.QtCore import (QCoreApplication, QMetaObject, QObject, Q_RETURN_ARG, Qt,
                            qInstallMessageHandler)
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlComponent, QQmlContext, QQmlEngine

import hyramgui
from hyramgui import app_settings
from hyramgui.models import models, qra_analyses, uq_result_data, uq_runner, uq_statistics


def _result(total_pll, far, air):
    """One sample's worth of backend output, with the detail the reduction drops."""
    return {'total_pll': total_pll, 'far': far, 'air': air,
            'leak_results': {'0.01': {'outcomes': {}}}}


class SummarizeUqResultsTestCase(unittest.TestCase):

    def test_every_sample_is_kept(self):
        """The reduction must not lose samples; discarding them was the original bug."""
        results = [_result(idx, idx * 2, idx * 3) for idx in range(50)]
        uq = uq_statistics.summarize_uq_results(results)

        self.assertEqual(uq['num_samples'], 50)
        self.assertEqual(len(uq['samples']), 50)
        self.assertEqual([sample['idx'] for sample in uq['samples']], list(range(50)))
        self.assertEqual([sample['total_pll'] for sample in uq['samples']], [float(i) for i in range(50)])

    def test_summary_statistics(self):
        results = [_result(pll, 0.0, 0.0) for pll in (1.0, 2.0, 3.0, 4.0, 5.0)]
        stats = uq_statistics.summarize_uq_results(results)['summary']['total_pll']

        self.assertAlmostEqual(stats['mean'], 3.0)
        self.assertAlmostEqual(stats['median'], 3.0)
        self.assertAlmostEqual(stats['min'], 1.0)
        self.assertAlmostEqual(stats['max'], 5.0)
        # Sample standard deviation (ddof=1), not the population one.
        self.assertAlmostEqual(stats['std'], math.sqrt(2.5))
        self.assertAlmostEqual(stats['p5'], np.percentile([1.0, 2.0, 3.0, 4.0, 5.0], 5))
        self.assertAlmostEqual(stats['p95'], np.percentile([1.0, 2.0, 3.0, 4.0, 5.0], 95))

    def test_single_sample_has_no_spread(self):
        """ddof=1 on one value is a divide-by-zero; the deterministic QRA takes this path."""
        stats = uq_statistics.summarize_uq_results([_result(7.0, 8.0, 9.0)])['summary']['total_pll']

        self.assertEqual(stats['std'], 0.0)
        self.assertAlmostEqual(stats['mean'], 7.0)
        self.assertAlmostEqual(stats['median'], 7.0)

    def test_the_summary_reports_exactly_the_documented_stats(self):
        """The stat keys cross the process pool; UQ_SUMMARY_STATS is the contract
        the page reads them back by."""
        stats = uq_statistics.summarize_uq_results(
            [_result(1.0, 2.0, 3.0), _result(2.0, 3.0, 4.0)])['summary']['total_pll']
        self.assertEqual(set(stats), set(uq_statistics.UQ_SUMMARY_STATS))

    def test_zero_spread_is_reported_for_a_pinned_metric(self):
        pinned = uq_statistics.summarize_uq_results(
            [_result(2.0, 1.0, 1.0) for _ in range(5)])['summary']['total_pll']
        self.assertEqual(pinned['mean'], 2.0)
        self.assertEqual(pinned['std'], 0.0)

        no_fatalities = uq_statistics.summarize_uq_results(
            [_result(0.0, 1.0, 1.0) for _ in range(5)])['summary']['total_pll']
        self.assertEqual(no_fatalities['mean'], 0.0)
        self.assertEqual(no_fatalities['std'], 0.0)

    def test_every_metric_is_summarized(self):
        results = [_result(1.0, 10.0, 100.0), _result(3.0, 30.0, 300.0)]
        uq = uq_statistics.summarize_uq_results(results)

        self.assertEqual(set(uq['summary']), set(uq_statistics.UQ_RISK_METRICS))
        self.assertAlmostEqual(uq['summary']['far']['mean'], 20.0)
        self.assertAlmostEqual(uq['summary']['air']['mean'], 200.0)

    def test_payload_is_json_serializable(self):
        """It crosses a process pool and then json.dumps into QML, so no NumPy scalars."""
        results = [_result(np.float64(1.5), np.float64(2.5), np.float64(3.5)),
                   _result(np.float64(4.5), np.float64(5.5), np.float64(6.5))]
        uq = uq_statistics.summarize_uq_results(results)

        json.dumps(uq)  # raises TypeError on a NumPy scalar
        self.assertIsInstance(uq['samples'][0]['total_pll'], float)
        self.assertIsInstance(uq['summary']['total_pll']['mean'], float)

    def test_leak_detail_is_not_carried_per_sample(self):
        """Per-sample detail would mean writing effect plots for every sample."""
        uq = uq_statistics.summarize_uq_results([_result(1.0, 2.0, 3.0)])

        self.assertNotIn('leak_results', uq['samples'][0])
        self.assertEqual(set(uq['samples'][0]), {'idx', *uq_statistics.UQ_RISK_METRICS})


def _uq_state(num_samples=8, detail_index=None):
    """A State holding the payload a completed UQ analysis stores.

    The top-level metrics belong to the sample kept in full, as they do in a real run:
    that is the median-PLL draw unless the caller asks for another.
    """
    samples = [{'total_pll': 1e-5 * (1 + idx * 0.1),
                'far': 0.4 + idx * 0.01,
                'air': 1e-6 * (1 + idx * 0.05),
                'leak_results': {}} for idx in range(num_samples)]
    if detail_index is None:
        detail_index = uq_runner.median_index([s['total_pll'] for s in samples])
    detailed = samples[detail_index]
    state = models.State()
    state.qra_results = {'total_pll': detailed['total_pll'],
                         'far': detailed['far'],
                         'air': detailed['air'],
                         'leak_results': {},
                         'uq': uq_statistics.summarize_uq_results(
                             samples, detail_index=detail_index)}
    return state


def _result_form(state):
    from hyramgui.forms.results import AnalysisResultsForm
    form = AnalysisResultsForm(1, 'uq_qra', models.State())
    form.update_from_state_object(state)
    return form


class ResultFormPropertiesTestCase(unittest.TestCase):
    """The properties QML reads off a finished UQ analysis."""

    @classmethod
    def setUpClass(cls):
        cls.app = QCoreApplication.instance() or QGuiApplication([])

    def test_labels_cover_every_metric(self):
        """A metric added to UQ_RISK_METRICS must be given a display name."""
        self.assertEqual(set(uq_result_data.METRIC_LABELS), set(uq_statistics.UQ_RISK_METRICS))

    def test_uq_flags_and_counts(self):
        form = _result_form(_uq_state(num_samples=8))

        self.assertTrue(form.qra_is_uq)
        self.assertEqual(form.qra_uq_num_samples, 8)

    def test_deterministic_result_is_not_flagged_as_uq(self):
        """A plain QRA stores the same shape minus the 'uq' block."""
        state = models.State()
        state.qra_results = {'total_pll': 1e-5, 'far': 0.4, 'air': 1e-6, 'leak_results': {}}
        form = _result_form(state)

        self.assertFalse(form.qra_is_uq)
        self.assertEqual(form.qra_uq_num_samples, 0)
        # The tables json-parse this unguarded, so it must never be an empty string.
        self.assertEqual(json.loads(form.qra_uq_summary_data), [])
        self.assertEqual(json.loads(form.qra_uq_samples_data), [])

    def test_summary_rows_carry_labels_and_display_strings(self):
        rows = json.loads(_result_form(_uq_state()).qra_uq_summary_data)

        self.assertEqual(len(rows), len(uq_statistics.UQ_RISK_METRICS))
        for row in rows:
            self.assertEqual(row['label'], uq_result_data.METRIC_LABELS[row['metric']])
            for stat in ('mean', 'median', 'std', 'p5', 'p95', 'min', 'max'):
                self.assertIn(stat, row)
                self.assertIn(f'{stat}_str', row)

    def test_chart_markers_are_documented_stats(self):
        marker_keys = {key for key, _label in uq_result_data.CHART_MARKERS}
        self.assertLessEqual(marker_keys, set(uq_statistics.UQ_SUMMARY_STATS))

    def test_the_detail_summary_names_the_median_sample(self):
        form = _result_form(_uq_state(num_samples=9))
        summary = form.qra_uq_detail_summary

        # Values rise with index, so internal index 4 is displayed as sample 5.
        self.assertIn('Sample 5', summary)
        self.assertIn('median-PLL', summary)
        self.assertIn('50th percentile', summary)

    def test_the_detail_summary_places_a_sample_that_is_not_the_median(self):
        """Describe the stored detail sample by its actual number and percentile."""
        summary = _result_form(_uq_state(num_samples=9, detail_index=8)).qra_uq_detail_summary

        self.assertIn('Sample 9', summary)
        self.assertIn('94th percentile', summary)

    def test_a_result_without_a_detail_block_says_nothing(self):
        """Stored before the median sample was recorded."""
        state = _uq_state(num_samples=4)
        del state.qra_results['uq']['detail']

        self.assertEqual(_result_form(state).qra_uq_detail_summary, '')

    def test_sample_rows_are_one_per_sample(self):
        rows = json.loads(_result_form(_uq_state(num_samples=12)).qra_uq_samples_data)

        self.assertEqual(len(rows), 12)
        self.assertEqual([row['idx'] for row in rows], list(range(1, 13)))
        for metric in uq_statistics.UQ_RISK_METRICS:
            self.assertIn(f'{metric}_str', rows[0])

    def test_distribution_data_is_binned_per_metric(self):
        series = json.loads(_result_form(_uq_state(num_samples=30)).qra_uq_distribution_chart_data)

        self.assertEqual(len(series), len(uq_statistics.UQ_RISK_METRICS))
        for entry in series:
            self.assertEqual(len(entry['counts']), len(entry['bin_centers']))
            self.assertEqual(len(entry['counts']), len(entry['bin_labels']))
            # Every sample must land in exactly one bin.
            self.assertEqual(sum(entry['counts']), 30)

    def test_histogram_never_has_more_bins_than_samples(self):
        """A short run should not render as a comb of mostly empty bars."""
        series = json.loads(_result_form(_uq_state(num_samples=3)).qra_uq_distribution_chart_data)

        for entry in series:
            self.assertLessEqual(len(entry['counts']), 3)
            self.assertEqual(sum(entry['counts']), 3)

    def test_a_short_run_carries_its_individual_draws(self):
        """Binning a dozen samples describes nothing the dozen numbers do not, so the
        page draws them as a strip instead; that needs the values and the markers."""
        series = json.loads(_result_form(_uq_state(num_samples=12)).qra_uq_distribution_chart_data)

        for entry in series:
            with self.subTest(metric=entry['metric']):
                self.assertTrue(entry['sparse'])
                self.assertEqual(len(entry['values']), 12)
                self.assertEqual(entry['values'], sorted(entry['values']))
                self.assertEqual([marker['key'] for marker in entry['markers']],
                                 ['p5', 'median', 'mean', 'p95'])

    def test_a_long_run_is_left_to_the_histogram(self):
        series = json.loads(_result_form(_uq_state(num_samples=40)).qra_uq_distribution_chart_data)

        for entry in series:
            self.assertFalse(entry['sparse'])

    def test_bin_count_does_not_track_the_sample_count(self):
        """Group samples into bins so sampling noise does not hide the distribution."""
        # Lognormal-ish, as a real PLL sample set is.
        values = np.array([1e-6 * math.exp(math.sin(idx) + idx / 40) for idx in range(24)])
        counts, _ = uq_result_data.histogram(values)

        self.assertEqual(sum(counts), 24)
        self.assertLess(len(counts), 12)
        self.assertGreater(max(counts), 1)

    def test_identical_values_collapse_to_one_bin(self):
        """np.histogram on a zero-width range would otherwise be degenerate."""
        counts, centers = uq_result_data.histogram(np.array([2.5, 2.5, 2.5]))

        self.assertEqual(counts, [3])
        self.assertEqual(centers, [2.5])

    def test_wide_ranging_samples_are_binned_in_log_space(self):
        """Risk metrics are strongly right-skewed; linear bins pile them into the first.

        The values here span two orders of magnitude, as a real run's PLL does.
        """
        values = np.array([1e-7 * 10 ** (idx / 10) for idx in range(20)])
        counts, centers = uq_result_data.histogram(values)

        # Log-spaced bins spread a log-uniform sample set evenly; linear bins would
        # put over half of it in bin 0. Even means within one sample of the average
        # bin occupancy, whatever bin count the estimator settled on.
        self.assertEqual(sum(counts), 20)
        self.assertLessEqual(max(counts), math.ceil(20 / len(counts)) + 1)
        # Centers step multiplicatively, not additively.
        ratios = [centers[i + 1] / centers[i] for i in range(len(centers) - 1)]
        for ratio in ratios:
            self.assertAlmostEqual(ratio, ratios[0], places=6)

    def test_narrow_range_stays_linear(self):
        values = np.array([10.0, 10.5, 11.0, 11.5, 12.0])
        counts, centers = uq_result_data.histogram(values)

        self.assertEqual(sum(counts), 5)
        diffs = [centers[i + 1] - centers[i] for i in range(len(centers) - 1)]
        for diff in diffs:
            self.assertAlmostEqual(diff, diffs[0], places=6)


class ResultStorageTestCase(unittest.TestCase):
    """A finished UQ analysis must have its results stored on the state.

    The end-to-end analysis tests mock analysis_finished_callback, so the storage
    branch inside it is only reached here.
    """

    def setUp(self):
        from hyramgui.forms import app
        from hyramgui.hygu.displays import QueueDisplay

        app_settings.BASE_DIR = Path(os.path.dirname(os.path.abspath(__file__)))
        app_settings.SESSION_DIR = app_settings.BASE_DIR.joinpath('out')
        app_settings.init()
        self.appform = app.HyramAppForm()
        self.queue = QueueDisplay()
        self.appform.set_queue(self.queue)

    def tearDown(self):
        self.appform.shutdown()
        self.appform = None
        self.queue = None

    def _finish(self, analysis_type, data):
        state = self.appform.db
        form = _result_form(models.State())
        self.appform.result_forms[state.analysis_id] = form
        self.appform.analysis_finished_callback(
            state, {'status': 1, 'output_dir': app_settings.SESSION_DIR,
                    'analysis_type': analysis_type, 'data': data})
        return state

    def test_uq_qra_results_are_stored(self):
        payload = _uq_state(num_samples=6).qra_results
        state = self._finish('uq_qra', payload)

        self.assertIn('uq', state.qra_results)
        self.assertEqual(state.qra_results['uq']['num_samples'], 6)

    def test_deterministic_qra_results_are_still_stored(self):
        state = self._finish('qra', {'total_pll': 1e-5, 'far': 0.4, 'air': 1e-6, 'leak_results': {}})

        self.assertNotIn('uq', state.qra_results)
        self.assertEqual(state.qra_results['total_pll'], 1e-5)


class SampleExportTestCase(unittest.TestCase):
    """A UQ run exists to be re-analyzed, and the page rounds every sample to four
    figures. Until the export the output directory held position plots and nothing of
    the ensemble the whole page is drawn from."""

    @classmethod
    def setUpClass(cls):
        cls.app = QCoreApplication.instance() or QGuiApplication([])

    def _form(self, tmp, num_samples=6, name='Demo run'):
        state = _uq_state(num_samples=num_samples)
        state.analysis_name.value = name
        state.set_output_dir(Path(tmp))
        form = _result_form(state)
        return form

    def _rows(self, path):
        with open(path, newline='', encoding='utf-8') as handle:
            return list(csv.reader(handle))

    def test_every_sample_is_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            written = self._form(tmp, num_samples=6).export_uq_samples()

            self.assertTrue(written, 'nothing was written')
            rows = self._rows(written)
            self.assertEqual(len(rows), 7, 'expected a header and one row per sample')
            self.assertEqual(rows[0][0], 'sample')
            self.assertEqual([row[0] for row in rows[1:]], [str(i) for i in range(1, 7)])

    def test_a_column_per_metric_named_as_the_page_names_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows = self._rows(self._form(tmp).export_uq_samples())

            self.assertEqual(rows[0][1:], list(uq_result_data.METRIC_LABELS.values()))

    def test_values_keep_their_full_precision(self):
        """The point of the file: the table's four figures cannot be computed with."""
        with tempfile.TemporaryDirectory() as tmp:
            form = self._form(tmp, num_samples=4)
            rows = self._rows(form.export_uq_samples())
            samples = json.loads(form.qra_uq_samples_data)

            written = [float(row[1]) for row in rows[1:]]
            expected = [sample['total_pll']
                        for sample in form._qra_uq_result()['samples']]
            self.assertEqual(written, expected)
            # ... and the table really does round, so the two are not the same numbers.
            self.assertNotEqual([samples[i]['total_pll_str'] for i in range(4)],
                                [repr(value) for value in expected])

    def test_the_file_is_named_after_the_analysis(self):
        with tempfile.TemporaryDirectory() as tmp:
            written = self._form(tmp, name='Fill 3 / bay 2').export_uq_samples()

            # Free text reaches a filename, so anything a platform might refuse is
            # replaced rather than passed through.
            self.assertEqual(Path(written).name, 'Fill_3___bay_2_uq_samples.csv')

    def test_nowhere_to_write_is_reported_rather_than_raised(self):
        """It is a QML slot: an exception here would cross into the engine."""
        state = _uq_state(num_samples=3)
        self.assertEqual(_result_form(state).export_uq_samples(), '')

    def test_an_analysis_with_no_sample_set_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = models.State()
            state.qra_results = {'total_pll': 1e-5, 'far': 0.4, 'air': 1e-6,
                                 'leak_results': {}}
            state.set_output_dir(Path(tmp))

            self.assertEqual(_result_form(state).export_uq_samples(), '')
            self.assertEqual(list(Path(tmp).iterdir()), [])


class UqResultPageQmlTestCase(unittest.TestCase):
    """Loads QraUqResultPage against a real result form, asserting no QML errors.

    Backed by a genuine UQ analysis rather than a synthetic payload: the page's Risk
    and Effects tabs read the same per-leak-size properties the deterministic QRA
    page does, and those raise on a stubbed result. A real run is also the only thing
    that proves the whole report renders against what the analysis actually returns.

    The page normally lives inside main.qml's result container, so the names it reads
    from that scope are supplied here as context properties.
    """

    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        app_settings.BASE_DIR = Path(os.path.dirname(os.path.abspath(__file__)))
        app_settings.SESSION_DIR = app_settings.BASE_DIR.joinpath('out')
        app_settings.init()
        cls.app = QCoreApplication.instance() or QGuiApplication([])

        cls.ui_dir = Path(hyramgui.__file__).parent / 'ui'
        cls.engine = QQmlEngine()
        cls.engine.addImportPath(str(cls.ui_dir.parent))

        # One real analysis, shared by every test here: each is a few seconds.
        state = models.State()
        state.num_samples.value = 3
        params = state.get_prepped_param_dict()
        params.update(session_dir=app_settings.SESSION_DIR, analysis_name='UqPageTest', seed=1)
        result = qra_analyses.do_qra_uq_analysis(1, params, {})
        assert result['status'] == 1, f"fixture analysis failed: {result.get('message')}"
        cls.uq_payload = result['data']

        cls.messages = []
        qInstallMessageHandler(lambda mode, ctx, msg: cls.messages.append(msg))

    def _form_from_payload(self, payload):
        state = models.State()
        state.qra_results = payload
        return _result_form(state)

    def test_seeded_analysis_characterization(self):
        """Pin the risk metrics, not the evolving presentation payload.

        Update these values only for an intentional sampling or QRA model change.
        """
        # The seed fixes the sampled inputs, but the downstream physics solvers use
        # compiled numerical libraries whose final digits vary slightly by platform.
        result_rtol = 2e-5
        samples = self.uq_payload['uq']['samples']
        expected = np.array([
            [1.402569134296417e-05, 1.7790070196555263e-02, 3.5580140393110526e-07],
            [6.604363934753486e-08, 8.3769202622444e-05, 1.67538405244888e-09],
            [1.6508223312195882e-05, 2.0938893090050585e-02, 4.187778618010117e-07],
        ])
        actual = np.array([
            [sample['total_pll'], sample['far'], sample['air']]
            for sample in samples
        ])

        np.testing.assert_allclose(actual, expected, rtol=result_rtol, atol=1e-12)
        self.assertEqual(self.uq_payload['uq']['detail']['index'], 0)
        np.testing.assert_allclose(
            [self.uq_payload[key] for key in ('total_pll', 'far', 'air')],
            expected[0], rtol=result_rtol, atol=1e-12)

    @classmethod
    def tearDownClass(cls):
        qInstallMessageHandler(None)

    def _context(self):
        stub_comp = QQmlComponent(self.engine)
        stub_comp.setData(b'import QtQuick\nItem { width: 1300; height: 800; '
                          b'function close() {} function removeItem(i) {} }', 'stub')
        self.stub = stub_comp.create()  # kept alive on self for the test's duration
        ctx = QQmlContext(self.engine.rootContext())
        ctx.setContextProperty('resultContainer', self.stub)
        ctx.setContextProperty('queueListView', self.stub)
        ctx.setContextProperty('qIndex', 0)
        return ctx

    def _load_page(self, form, filename='QraUqResultPage.qml'):
        # Component, context, form and page are all held on self: the page is owned by
        # the objects that made it, and letting any of them fall out of scope deletes
        # it under the assertions below.
        self.form = form
        self.ctx = self._context()
        self.messages.clear()
        self.comp = QQmlComponent(self.engine, str(self.ui_dir / filename))
        # Matches main.qml, which hands pyform to setSource as an initial property:
        # the tables populate when the component completes, before any later assignment.
        self.page = self.comp.createWithInitialProperties({'pyform': form}, self.ctx)
        self.assertFalse(self.comp.isError(),
                         '\n'.join(err.toString() for err in self.comp.errors()))
        self.assertIsNotNone(self.page)
        self.page.metaObject().invokeMethod(self.page, 'updateContent')
        return self.page

    def test_page_loads_uq_results_without_qml_errors(self):
        page = self._load_page(self._form_from_payload(self.uq_payload))

        self.assertEqual(self.messages, [], f"QML messages: {self.messages}")
        # One histogram per risk metric reached the page.
        distributions = page.property('distributionData').toVariant()
        self.assertEqual(len(distributions), len(uq_statistics.UQ_RISK_METRICS))

    def test_every_tab_is_present(self):
        """The page is meant to stand on its own, not defer to the QRA result page."""
        page = self._load_page(self._form_from_payload(self.uq_payload))
        tabs = page.findChild(QObject, 'uqResultTabs')

        self.assertIsNotNone(tabs)
        self.assertEqual(tabs.property('count'), 4)

    def test_tables_have_height(self):
        """DataTable sizes itself through Layout.preferredHeight.

        Outside a Layout that is ignored, so the table collapses to zero height and
        renders as blank space -- with its data loaded, so nothing else catches it.
        """
        page = self._load_page(self._form_from_payload(self.uq_payload))

        for name in ('uqSummaryTable', 'uqSampleTable', 'uqInputTable', 'uqSampledInputValues', 'riskRankingTable',
                     'riskLeakDetailTable', 'riskOutcomeTable', 'riskCutSetTable'):
            table = page.findChild(QObject, name)
            self.assertIsNotNone(table, f"{name} not found in the loaded page")
            self.assertGreater(table.property('height'), 0, f"{name} collapsed to zero height")
            self.assertGreater(table.property('width'), 0, f"{name} collapsed to zero width")

    def test_tables_are_populated(self):
        page = self._load_page(self._form_from_payload(self.uq_payload))

        sample_table = page.findChild(QObject, 'uqSampleTable')
        self.assertEqual(sample_table.property('nRows'), 3)
        self.assertEqual([row['idx'] for row in sample_table.property('_sourceRows').toVariant()],
                         [1, 2, 3])
        self.assertEqual(page.findChild(QObject, 'uqSummaryTable').property('nRows'),
                         len(uq_statistics.UQ_RISK_METRICS))
        # Every uncertain input the analysis was given, five rows per component.
        self.assertGreater(page.findChild(QObject, 'uqInputTable').property('nRows'), 0)
        self.assertGreater(page.findChild(QObject, 'riskLeakDetailTable').property('nRows'), 0)

    def test_risk_content_uses_plain_ranked_bars_and_clear_cut_set_caption(self):
        page = self._load_page(self._form_from_payload(self.uq_payload))
        chart = page.findChild(QObject, 'scenarioParetoChart')
        caption = page.findChild(QObject, 'riskCutSetCaption')

        rendered = QMetaObject.invokeMethod(
            chart, 'buildChartData', Qt.ConnectionType.DirectConnection,
            Q_RETURN_ARG('QVariant')).toVariant()
        self.assertEqual(rendered['datasets'][0]['backgroundColor'],
                         rendered['datasets'][0]['borderColor'])
        self.assertEqual(caption.property('text'),
                         'Only components with specified input leak frequencies are shown')

    def test_deterministic_results_use_annual_frequency_without_average_labels(self):
        from hyramgui.forms.results import AnalysisResultsForm

        state = models.State()
        state.qra_results = {key: value for key, value in self.uq_payload.items() if key != 'uq'}
        form = AnalysisResultsForm(1, 'qra', models.State())
        form.update_from_state_object(state)
        page = self._load_page(form, 'QraResultPage.qml')

        headers = page.findChild(QObject, 'riskRankingTable').property('headers').toVariant()
        self.assertEqual(headers[2], 'Annual Event Frequency')
        risk_text = page.findChild(QObject, 'qraIndividualRisk').property('text')
        self.assertIn('Individual risk (AIR)', risk_text)
        self.assertIn(form.qra_air, risk_text)
        for item in page.findChildren(QObject):
            text = item.property('text')
            if isinstance(text, str):
                self.assertNotIn('average', text.lower())
        outcomes = json.loads(form.qra_scenario_outcome_data)
        self.assertIn('Jet Explosion', [row['outcome'] for row in outcomes])
        self.assertNotIn('Explosion', [row['outcome'] for row in outcomes])
        self.assertEqual(self.messages, [])

    def test_uq_results_keep_average_frequency_heading(self):
        page = self._load_page(self._form_from_payload(self.uq_payload))
        headers = page.findChild(QObject, 'riskRankingTable').property('headers').toVariant()
        self.assertEqual(headers[2], 'Average Events / Year')
        self.assertEqual(uq_result_data.METRIC_LABELS['air'], 'Average Individual Risk (AIR)')

    def test_sampled_input_selector_displays_actual_draws(self):
        form = self._form_from_payload(self.uq_payload)
        page = self._load_page(form)
        selector = page.findChild(QObject, 'uqSampledInputSelector')
        table = page.findChild(QObject, 'uqSampledInputValues')
        self.assertGreater(selector.property('count'), 0)
        columns = self.uq_payload['uq']['sampled_inputs']
        for index in (0, len(columns) - 1):
            selector.setProperty('currentIndex', index)
            self.app.processEvents()
            self.assertEqual(table.property('nRows'), 3)
            rows = table.property('_sourceRows').toVariant()
            self.assertEqual(rows, json.loads(form.qra_uq_sampled_values(index)))
        self.assertEqual(self.messages, [])

    def test_fixed_inputs_are_grouped_under_headings(self):
        """The section builds its headings from a Repeater, so an empty model renders as
        nothing at all -- no error, no rows, just a heading and blank space. Asserted on
        the Repeater's count rather than the section's height: this harness has no
        window, so nothing runs the polish pass that resolves a layout-derived height.
        """
        form = self._form_from_payload(self.uq_payload)
        page = self._load_page(form)
        section = page.findChild(QObject, 'uqStaticInputGroups')
        self.assertIsNotNone(section)

        repeaters = [child for child in section.children()
                     if child.metaObject().className().startswith('QQuickRepeater')]
        self.assertEqual(len(repeaters), 1)
        expected = len(json.loads(form.qra_uq_static_input_groups))
        self.assertGreater(expected, 0)
        self.assertEqual(repeaters[0].property('count'), expected)

    def test_the_ignition_bands_are_a_table_of_their_own(self):
        """One row per release rate, as on the deterministic page. As label and value
        pairs among the other fixed inputs they read as a dozen unrelated numbers."""
        form = self._form_from_payload(self.uq_payload)
        page = self._load_page(form)
        table = page.findChild(QObject, 'uqIgnitionTable')

        self.assertIsNotNone(table)
        self.assertEqual(table.property('nRows'), len(json.loads(form.qra_uq_ignition_data)))
        self.assertGreater(table.property('nRows'), 0)
        self.assertGreater(table.property('height'), 0)
        self.assertGreater(table.property('width'), 0)
        # and they are not also listed among the grouped rows
        groups = json.loads(form.qra_uq_static_input_groups)
        self.assertNotIn('Ignition Probabilities', [group['group'] for group in groups])

    def test_page_loads_results_with_no_sample_set_without_qml_errors(self):
        """An analysis saved before the sample set was retained must not render empty charts."""
        payload = {key: value for key, value in self.uq_payload.items() if key != 'uq'}
        page = self._load_page(self._form_from_payload(payload))

        self.assertEqual(self.messages, [], f"QML messages: {self.messages}")
        self.assertFalse(page.property('distributionData'))


if __name__ == '__main__':
    unittest.main()


def test_sampled_input_values_are_numeric_snapshots_with_units_and_locale():
    from PySide6.QtCore import QLocale
    from hyramgui.models import uq_result_inputs

    samples = [{'rel_pres': 12.5, 'locations': {'x': np.array([1.25, 2.5]), 'y': [0, 0], 'z': [3, 4]}},
               {'rel_pres': 35.125, 'locations': {'x': [5, 6], 'y': [0, 0], 'z': [7, 8]}}]
    columns = uq_result_inputs.sampled_columns(samples)
    pressure = next(column for column in columns if column['label'] == 'Tank fluid pressure')
    assert pressure == {'label': 'Tank fluid pressure', 'unit': 'Pa', 'values': [12.5, 35.125]}
    assert next(column for column in columns if column['label'] == 'Occupant 2 X')['values'] == [2.5, 6]
    samples[0]['rel_pres'] = 999
    assert pressure['values'] == [12.5, 35.125]
    assert json.loads(json.dumps(columns, allow_nan=False)) == columns
    old = QLocale()
    try:
        QLocale.setDefault(QLocale('de_DE'))
        rows = uq_result_inputs.sampled_value_rows(columns, columns.index(pressure))
        assert rows == [{'sample': 1, 'value': '12,5', 'unit': 'Pa'},
                        {'sample': 2, 'value': '35,125', 'unit': 'Pa'}]
        assert uq_result_inputs.sampled_value_rows([], 0) == []
        assert uq_result_inputs.sampled_value_rows(columns, -1) == []
    finally:
        QLocale.setDefault(old)


def test_sampled_component_frequencies_identify_each_component_and_leak_size():
    from hyramgui.models import uq_result_inputs

    columns = uq_result_inputs.sampled_columns([
        {'valve': {'0.01': [0.002, 0.003], '1': [0.0004, 0.0005]}},
        {'valve': {'0.01': [0.004, 0.006], '1': [0.0008, 0.001]}},
    ])
    assert len({column['label'] for column in columns}) == 4
    assert columns[1] == {'label': 'Valve 2 (0.01% leak)', 'unit': '/yr',
                          'values': [0.003, 0.006]}
