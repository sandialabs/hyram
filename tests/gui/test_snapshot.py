"""
Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the GNU General Public License along with HyRAM+.
If not, see https://www.gnu.org/licenses/.
"""
import unittest

from hyramgui import app_settings
from hyramgui.models.models import State


class StateSnapshotTestCase(unittest.TestCase):
    """hygu replaced __deepcopy__ with a snapshot API, and renamed Event.notify
    to Event.emit. Analysis dispatch now copies the State via
    get_state_snapshot()/restore_from_snapshot() instead of copy.deepcopy.
    restore exercises field from_dict(), which fires the renamed Event.emit().
    """

    def setUp(self) -> None:
        app_settings.init()

    def test_snapshot_round_trip_preserves_values(self) -> None:
        st = State()
        st.analysis_name.value = 'My QRA'
        snap = st.get_state_snapshot()
        self.assertIsInstance(snap, dict)

        restored = State()
        restored.restore_from_snapshot(snap)
        self.assertEqual(restored.analysis_name.value, 'My QRA')

    def test_snapshot_produces_independent_copy(self) -> None:
        st = State()
        st.analysis_name.value = 'original'
        snap = st.get_state_snapshot()
        restored = State()
        restored.restore_from_snapshot(snap)
        # Mutating the source after the snapshot must not affect the restored copy.
        st.analysis_name.value = 'changed'
        self.assertEqual(restored.analysis_name.value, 'original')


if __name__ == '__main__':
    unittest.main()
