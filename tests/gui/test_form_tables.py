#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

"""Flow tests for the model-driven form tables (occupants, ignition bands).

The rows of these tables are Repeater delegates over a list the model owns, so the
things worth pinning are the contract between the two: the rows drawn match the model,
add/remove/duplicate go through the model and come back as rows, and a redraw followed
by an immediate persist round-trips the data unchanged -- losing it there is exactly
how an occupant group used to vanish on its first edit.
"""
import json
import unittest

from PySide6.QtCore import QCoreApplication, QMetaObject, QObject, Qt, Q_ARG

from tests.gui import test_qml_load
from tests.gui.test_qml_load import QmlLoadTestCase


def setUpModule():
    # The shared harness pins directories and creates the QGuiApplication; without
    # it the engine load blocks forever waiting for an application that never comes.
    test_qml_load.setUpModule()


def tearDownModule():
    test_qml_load.tearDownModule()


class _FormTableTestCase(QmlLoadTestCase):
    """Shares the loaded main.qml scene and its helpers."""

    form_id = None
    form_object_name = None

    @classmethod
    def setUpClass(cls):
        if cls is _FormTableTestCase:
            raise unittest.SkipTest('base class')
        super().setUpClass()

    def setUp(self):
        self._reload_form(self.form_id)
        self.form = self.root.findChild(QObject, self.form_object_name)
        self.assertIsNotNone(self.form, f'{self.form_object_name} not found')

    def repeater(self, name):
        item = self.root.findChild(QObject, name)
        self.assertIsNotNone(item, f'{name} not found in the loaded form')
        return item

    def invoke(self, obj, method, *args):
        QMetaObject.invokeMethod(obj, method, Qt.DirectConnection,
                                 *[Q_ARG("QVariant", a) for a in args])
        QCoreApplication.instance().processEvents()


class UqOccupantTableTestCase(_FormTableTestCase):
    form_id = 'qraUq'
    form_object_name = 'uqFormRoot'

    def model_groups(self):
        return json.loads(self.app_form.occupant_data)

    def test_the_rows_match_the_model(self):
        repeater = self.repeater('uqOccupantRepeater')
        self.assertEqual(repeater.property('count'), len(self.model_groups()))
        self.assertGreater(repeater.property('count'), 0)

    def test_add_and_remove_go_through_the_model(self):
        repeater = self.repeater('uqOccupantRepeater')
        before = len(self.model_groups())

        self.invoke(self.form, 'addOccupantGroup')
        self.assertEqual(len(self.model_groups()), before + 1)
        self.assertEqual(repeater.property('count'), before + 1)

        self.invoke(self.form, 'removeOccupantGroup', before)
        self.assertEqual(len(self.model_groups()), before)
        self.assertEqual(repeater.property('count'), before)

    def test_the_last_group_cannot_be_removed(self):
        while len(self.model_groups()) > 1:
            self.invoke(self.form, 'removeOccupantGroup', 0)
        self.invoke(self.form, 'removeOccupantGroup', 0)
        self.assertEqual(len(self.model_groups()), 1)

    def test_a_redraw_then_persist_round_trips_the_groups(self):
        """The first-edit-erase bug: a persist right after a rebuild must describe
        the model, not a half-built table."""
        before = self.model_groups()
        self.invoke(self.form, 'setUiOccupantData')
        self.invoke(self.form, 'setModelOccupantData')
        self.assertEqual(self.model_groups(), before)

    def test_redo_redraws_groups_when_another_redo_remains(self):
        repeater = self.repeater('uqOccupantRepeater')
        before = repeater.property('count')

        self.invoke(self.form, 'addOccupantGroup')
        self.app_form.db.num_samples.value += 1
        self.app_form.undo()
        self.app_form.undo()
        QCoreApplication.instance().processEvents()
        self.assertEqual(repeater.property('count'), before)

        self.app_form.redo()
        QCoreApplication.instance().processEvents()
        self.assertEqual(repeater.property('count'), before + 1)


class UqIgnitionTableTestCase(_FormTableTestCase):
    form_id = 'qraUq'
    form_object_name = 'uqFormRoot'

    def model_bands(self):
        return json.loads(self.app_form.ignition_data)

    def test_the_rows_match_the_model(self):
        repeater = self.repeater('uqIgnitionRepeater')
        self.assertEqual(repeater.property('count'), len(self.model_bands()))

    def test_the_final_band_hides_its_delete_button(self):
        # Repeater delegates have no QObject parent, so findChild cannot reach
        # them; they are visual children of the Repeater's container.
        repeater = self.repeater('uqIgnitionRepeater')
        rows = sorted((child for child in repeater.parent().childItems()
                       if child.objectName().startswith('ignitionRow')),
                      key=lambda row: int(row.objectName()[len('ignitionRow'):]))
        self.assertEqual(len(rows), repeater.property('count'))
        self.assertTrue(rows[-1].property('hideDelete'))
        self.assertFalse(rows[0].property('hideDelete'))

    def test_a_redraw_then_persist_round_trips_a_band(self):
        before = self.model_bands()
        self.invoke(self.form, 'setUiIgnitionData')
        self.invoke(self.form, 'setModelIgnitionData', 0)
        self.assertEqual(self.model_bands(), before)

    def test_redo_redraws_bands_when_another_redo_remains(self):
        repeater = self.repeater('uqIgnitionRepeater')
        before = repeater.property('count')

        self.app_form.add_ignition(0.05)
        self.app_form.db.num_samples.value += 1
        self.app_form.undo()
        self.app_form.undo()
        QCoreApplication.instance().processEvents()
        self.assertEqual(repeater.property('count'), before)

        self.app_form.redo()
        QCoreApplication.instance().processEvents()
        self.assertEqual(repeater.property('count'), before + 1)

class QraOccupantPositionTableTestCase(_FormTableTestCase):
    form_id = 'qra'
    form_object_name = 'qraFormRoot'

    def model_positions(self):
        return json.loads(self.app_form.occupant_positions)

    def test_the_rows_match_the_model(self):
        repeater = self.repeater('qraOccupantRepeater')
        self.assertEqual(repeater.property('count'), len(self.model_positions()))
        self.assertGreater(repeater.property('count'), 0)

    def test_add_duplicate_and_remove_go_through_the_model(self):
        repeater = self.repeater('qraOccupantRepeater')
        before = len(self.model_positions())

        self.invoke(self.form, 'addOccupantPosition')
        self.assertEqual(len(self.model_positions()), before + 1)

        self.app_form.duplicate_occupant_position(0)
        self.invoke(self.form, 'setUiOccupantPositions')
        positions = self.model_positions()
        self.assertEqual(len(positions), before + 2)
        self.assertEqual(positions[0], positions[1])

        self.invoke(self.form, 'removeOccupantPosition', 0)
        self.invoke(self.form, 'removeOccupantPosition', 0)
        self.assertEqual(len(self.model_positions()), before)
        self.assertEqual(repeater.property('count'), before)

    def test_units_apply_to_every_row(self):
        self.invoke(self.form, 'addOccupantPosition')
        self.invoke(self.form, 'setOccupantUnits', 2)
        self.assertTrue(all(row['units'] == 2 for row in self.model_positions()))
        self.invoke(self.form, 'setOccupantUnits', 0)
        self.assertTrue(all(row['units'] == 0 for row in self.model_positions()))
        self.invoke(self.form, 'removeOccupantPosition', 0)

    def test_a_redraw_then_persist_round_trips_the_positions(self):
        before = self.model_positions()
        self.invoke(self.form, 'setUiOccupantPositions')
        self.invoke(self.form, 'setModelOccupantPositions')
        self.assertEqual(self.model_positions(), before)


# The shared-scene base must not re-run the QmlLoadTestCase tests it inherits for
# its harness; None makes the loader skip the name.
for _name in ('test_main_qml_produces_a_root_object',
              'test_main_qml_loads_without_qml_warnings',
              'test_changeform_sets_active_form_id',
              'test_event_diagrams_open_from_help_in_both_qra_forms',
              'test_fault_diagrams_open_from_help_for_every_leak_size',
              'test_qra_override_disables_component_cell',
              'test_uq_form_num_samples_and_override_disable',
              'test_settings_page_present',
              'test_every_form_loads_without_qml_warnings'):
    setattr(_FormTableTestCase, _name, None)


if __name__ == '__main__':
    unittest.main()
