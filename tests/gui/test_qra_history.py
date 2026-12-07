#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

"""Undo/redo coverage for deterministic and uncertainty QRA inputs."""
from copy import deepcopy
import unittest

from hyramgui import app_settings
from hyramgui.hygu.utils.distributions import Distributions
from hyramgui.models.models import State


class QraHistoryTestCase(unittest.TestCase):
    """QRA inputs must round-trip through the shared state history."""

    @classmethod
    def setUpClass(cls):
        app_settings.init()

    def assert_history_round_trip(self, change):
        state = State()
        before = deepcopy(state.to_dict())
        history_length = len(state._history)

        change(state)
        after = deepcopy(state.to_dict())
        self.assertNotEqual(after, before)
        self.assertEqual(len(state._history), history_length + 1)

        state.undo_state_change()
        self.assertEqual(state.to_dict(), before)
        state.redo_state_change()
        self.assertEqual(state.to_dict(), after)

    def test_uq_controls_round_trip(self):
        changes = (
            lambda state: setattr(state.uq_study_type, 'value', 'random'),
            lambda state: setattr(state.num_samples, 'value', 51),
            lambda state: setattr(state.uq_rel_p, 'value', 36.0),
            lambda state: setattr(state.uq_rel_p, 'distr', Distributions.uni),
            lambda state: setattr(state.uq_valve_1, 'mu', -10.0),
        )
        for change in changes:
            with self.subTest(change=change):
                self.assert_history_round_trip(change)

    def test_qra_consequence_and_failure_inputs_round_trip(self):
        changes = (
            lambda state: setattr(state.qra_pool_conductivity, 'value', 1.5),
            lambda state: setattr(state.fail_nozzle_po, 'pa', -10.0),
            lambda state: setattr(state.p_nozzle_po, 'value', 0.2),
        )
        for change in changes:
            with self.subTest(change=change):
                self.assert_history_round_trip(change)

    def test_qra_tables_round_trip(self):
        def change_groups(state):
            state.set_occupant_data([
                {**state.occupant_data[0], 'occupants': 10},
            ])

        def change_positions(state):
            state.set_occupant_positions([
                {**state.occupant_positions[0], 'x': 2.0},
            ])

        def change_ignition(state):
            state.set_ignition_data(
                0, {**state.ignition_data[0], 'pooling': 0.1})

        for change in (change_groups, change_positions, change_ignition,
                       lambda state: state.add_ignition(0.05)):
            with self.subTest(change=change):
                self.assert_history_round_trip(change)


if __name__ == '__main__':
    unittest.main()
