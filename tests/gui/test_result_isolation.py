#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

"""A result page describes its own analysis and nothing else.

Every result form is built on a State of its own, taken when the analysis was
submitted and handed to the analysis itself, so the two cannot disagree. The form the
user goes on editing is a different object.

That holds today because the snapshot is rebuilt rather than referenced -- nested
structures like the ignition bands and the occupant positions come out as new lists of
new dicts. It is easy to lose: a shallow copy somewhere in the snapshot, or a result
property reaching for the live state, and a finished result starts following the form.
Neither would fail any other test, and on screen it would look like a result that
quietly changed its own inputs.

So rather than name the properties that must not follow the form, these tests submit an
analysis, edit the form the way a user would, and require that nothing the result page
can show has moved.
"""
import os
import unittest

from hyramgui import app_settings
from hyramgui.forms.results import AnalysisResultsForm
from hyramgui.models import models, qra_analyses


# Properties that do work rather than report it: reading them writes a file.
_SIDE_EFFECTING = ('export',)


def _readable_properties(form) -> list[str]:
    """The result properties whose value is a plain readable datum.

    Read off the meta-object rather than listed by hand, so a property added later is
    covered without anyone remembering to add it here.
    """
    meta = form.metaObject()
    names = []
    for index in range(meta.propertyCount()):
        name = meta.property(index).name()
        if name == 'objectName' or any(word in name for word in _SIDE_EFFECTING):
            continue
        names.append(name)
    return names


def _snapshot_properties(form) -> dict:
    """Every plain-valued result property, as it reads right now."""
    values = {}
    for name in _readable_properties(form):
        try:
            value = form.property(name)
        except Exception:                       # a property that cannot be read here
            continue                            # is not one the page can show either
        if isinstance(value, (str, int, float, bool, type(None))):
            values[name] = value
    return values


def _edit_everything(state):
    """Change the form the way a user would after submitting an analysis.

    Nested structures are edited in place *before* being replaced. Only the in-place
    edit exercises aliasing: rebinding ``state.ignition_data`` to a new list leaves any
    other holder of the old list untouched, so a test that only rebinds would pass
    against a shallow snapshot and prove nothing. Both happen because the form does
    both -- a band is edited in place, a row is added by replacing the list.
    """
    for band in state.ignition_data:
        band['immed'] = 0.5
        band['delay'] = 0.5
        band['pooling'] = 0.5
        band['max'] = 42.0 if band.get('max') is not None else None
    for row in state.occupant_positions:
        row['descrip'] = 'Moved'
        row['x'] = row['y'] = row['z'] = 91.0
        row['hours'] = 4000
    for group in state.occupant_data:
        group['descrip'] = 'Moved group'

    state.analysis_name.value = 'Edited after submission'
    state.rel_phase.value = 'liquid'
    state.rel_t.value = 111.0
    state.amb_t.value = 222.0
    state.detection.value = 0.123
    state.exposure_time.value = 999.0
    state.n_vehicles.value = 4321
    state.pipe_d.value = 0.321
    state.ignition_data = [{'min': None, 'max': 42.0, 'immed': 0.5,
                            'delay': 0.5, 'pooling': 0.5}]
    state.occupant_positions = [{'descrip': 'Moved', 'x': 91.0, 'y': 92.0, 'z': 93.0,
                                 'hours': 4000, 'units': 0}]
    for slug in ('override_d01', 'override_d1', 'override_1', 'override_10',
                 'override_100'):
        getattr(state, slug).value = 0.00042


class ResultIsolationTestCase(unittest.TestCase):
    """A deterministic QRA result, against a form that keeps being edited."""

    analysis_type = 'qra'

    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        app_settings.init()

        # The submission path, as the app form performs it: the analysis runs on a State
        # rebuilt from a snapshot, and that same State backs the result form.
        cls.live = models.State()
        submitted = models.State()
        submitted.restore_from_snapshot(cls.live.get_state_snapshot())

        params = submitted.get_prepped_param_dict()
        params.update(session_dir=app_settings.SESSION_DIR,
                      analysis_name='IsolationTest', seed=1)
        results = cls.run_analysis(params)
        assert results['status'] == 1, results.get('message')
        submitted.qra_results = results['data']

        cls.submitted = submitted
        cls.form = AnalysisResultsForm(1, cls.analysis_type, models.State())
        cls.form.update_from_state_object(submitted)

    @staticmethod
    def run_analysis(params):
        return qra_analyses.do_qra_analysis(1, params, {})

    def test_the_result_does_not_hold_the_form_the_user_edits(self):
        self.assertIsNot(self.form.state, self.live)

    def test_the_snapshot_copies_nested_data_rather_than_pointing_at_it(self):
        """The failure this guards against is a shallow copy: the states compare equal
        and the aliasing only shows once someone edits the form."""
        self.assertIsNot(self.submitted.ignition_data, self.live.ignition_data)
        self.assertIsNot(self.submitted.ignition_data[0], self.live.ignition_data[0])
        self.assertIsNot(self.submitted.occupant_positions, self.live.occupant_positions)
        if self.live.occupant_positions:
            self.assertIsNot(self.submitted.occupant_positions[0],
                             self.live.occupant_positions[0])

    def test_nothing_the_page_shows_follows_the_form(self):
        """The whole of the invariant, asserted over every readable result property
        rather than a list someone has to maintain."""
        before = _snapshot_properties(self.form)
        self.assertGreater(len(before), 20, 'no result properties were read')

        _edit_everything(self.live)

        after = _snapshot_properties(self.form)
        moved = {name: (before[name], after[name])
                 for name in before if before.get(name) != after.get(name)}
        self.assertEqual(moved, {}, f'result properties followed the form: {moved}')

    def test_every_property_reads_without_raising(self):
        """One form class serves every analysis type, so a QRA result is asked for a
        plume plot whenever its page loads. Those reads raised: a state carries only its
        own analysis' outputs. Qt catches it and hands QML a null, so the page looked
        right while each load printed a dozen tracebacks -- and a real fault in one of
        these had nowhere to show up.
        """
        failures = {}
        for name in _readable_properties(self.form):
            try:
                self.form.property(name)
            except RuntimeError:
                # No Python converter for a form-field property. QML reads these; this
                # test cannot, and that is not a fault in the property.
                continue
            except Exception as err:
                failures[name] = f'{type(err).__name__}: {err}'
        self.assertEqual(failures, {})

    def test_the_edits_would_have_been_visible(self):
        """Guards the guard: an edit that changed nothing would make the test above pass
        for the wrong reason."""
        edited = models.State()
        _edit_everything(edited)
        self.assertNotEqual(edited.ignition_data, self.submitted.ignition_data)
        self.assertNotEqual(edited.rel_phase.value, self.submitted.rel_phase.value)
        self.assertNotEqual(edited.detection.value, self.submitted.detection.value)


class UqResultIsolationTestCase(ResultIsolationTestCase):
    """The same, for a UQ run, whose page has an echo of its own."""

    analysis_type = 'uq_qra'

    @staticmethod
    def run_analysis(params):
        params['num_samples'] = 2
        return qra_analyses.do_qra_uq_analysis(1, params, {})


if __name__ == '__main__':
    unittest.main()
