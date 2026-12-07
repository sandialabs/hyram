#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import json
import os
import unittest
from pathlib import Path

from hyramgui.models import models
from hyramgui.models.enums import FuelMixType
from hyramgui.hygu.utils.validation import InputStatus
from hyramgui import app_settings


VERBOSE = False


class FileLoadTestCase(unittest.TestCase):
    def setUp(self):
        app_settings.BASE_DIR = Path(os.path.dirname(os.path.abspath(__file__)))
        app_settings.SESSION_DIR = app_settings.BASE_DIR.joinpath('out')
        app_settings.init()
        self.fixture_dir = app_settings.BASE_DIR.joinpath('fixtures')

    def test_initial_component_counts(self):
        state = models.State()
        self.assertEqual(state.n_compressors.value, 1)
        self.assertEqual(state.n_vessels.value, 2)
        self.assertEqual(state.n_valves.value, 7)
        self.assertEqual(state.n_extra1.value, 0)

    def test_load_custom_counts(self):
        state = models.State()
        state.load_data_from_file(self.fixture_dir.joinpath('qra_component_counts_all4.hrm'))
        self.assertEqual(state.n_compressors.value, 4)
        self.assertEqual(state.n_vessels.value, 4)
        self.assertEqual(state.n_valves.value, 4)
        self.assertEqual(state.n_extra1.value, 4)

    def test_load_defaults_after_custom(self):
        state = models.State()
        state.load_data_from_file(self.fixture_dir.joinpath('qra_component_counts_all4.hrm'))
        self.assertEqual(state.n_compressors.value, 4)
        self.assertEqual(state.n_vessels.value, 4)
        self.assertEqual(state.n_valves.value, 4)
        self.assertEqual(state.n_extra1.value, 4)

        state.load_data_from_file(self.fixture_dir.joinpath('qra_default_component_counts.hrm'))
        self.assertEqual(state.n_compressors.value, 1)
        self.assertEqual(state.n_vessels.value, 2)
        self.assertEqual(state.n_valves.value, 7)
        self.assertEqual(state.n_extra1.value, 0)

    def test_save_load_round_trip(self):
        """Saving state to a file and loading it back preserves values (the Save/Load path the
        settings + file menu use via app_form.save_file/load_save_file -> db.save_to_file)."""
        import tempfile

        state = models.State()
        state.n_compressors.value = 3
        state.n_vessels.value = 5
        state.seed.value = 12345

        with tempfile.TemporaryDirectory() as d:
            path = Path(d).joinpath('round_trip.hrm')
            state.save_to_file(path)

            loaded = models.State()
            loaded.load_data_from_file(path)

        self.assertEqual(loaded.n_compressors.value, 3)
        self.assertEqual(loaded.n_vessels.value, 5)
        self.assertEqual(loaded.seed.value, 12345)

    def test_legacy_file_gets_frozen_occupant_positions(self):
        """A file that holds only occupant groups and their distributions has to settle
        on positions as it loads, once, or the analysis it describes has no fixed
        answer."""
        state = models.State()
        state.load_data_from_file(self.fixture_dir.joinpath('qra_component_counts_all4.hrm'))

        # The fixture carries the default group: nine occupants placed by distribution.
        self.assertEqual(sum(grp['occupants'] for grp in state.occupant_data), 9)
        self.assertEqual(len(state.occupant_positions), 9)
        for row in state.occupant_positions:
            self.assertEqual(row['units'], 0)  # converted on the way in
            self.assertEqual(set(row), {'descrip', 'hours', 'units', 'x', 'y', 'z'})

    def test_occupant_positions_survive_a_round_trip(self):
        """Once frozen, the positions are the file's own; reloading must not redraw them."""
        import tempfile

        state = models.State()
        state.set_occupant_positions([
            {'descrip': 'Attendant', 'hours': 1200, 'units': 0, 'x': 3.5, 'y': 1.0, 'z': 2.25},
        ])

        with tempfile.TemporaryDirectory() as d:
            path = Path(d).joinpath('positions.hrm')
            state.save_to_file(path)

            loaded = models.State()
            loaded.load_data_from_file(path)

        self.assertEqual(loaded.occupant_positions, state.occupant_positions)

    def test_legacy_file_keeps_its_dispenser_failure_probabilities(self):
        """A file carrying a distribution per dispenser failure must load as the one
        number that distribution amounts to, not as the form's default."""
        state = models.State()
        state.fail_nozzle_ftc.pa = 0.05  # an 'ev' failure: the value is the probability
        state.acc_driveoff.distr = 'beta'
        state.acc_driveoff.pa = 1.0
        state.acc_driveoff.pb = 3.0      # beta mean = 1 / (1 + 3)

        data = state.to_dict()
        for slug in ('p_nozzle_ftc', 'p_acc_driveoff'):
            del data[slug]  # a file that carries only the distributions

        loaded = models.State()
        loaded.load_data_from_dict(data)
        self.assertAlmostEqual(loaded.p_nozzle_ftc.value_raw, 0.05, delta=1e-12)
        self.assertAlmostEqual(loaded.p_acc_driveoff.value_raw, 0.25, delta=1e-12)


class ShippedDemoFileTestCase(unittest.TestCase):
    """The demo files ship inside the bundle and are loaded by the app itself, so they
    have to satisfy the loader they are handed to.

    They went 96 fields out of date without anything noticing, at which point File -> New
    raised out of its slot: the form kept every value it had, said nothing, and forgot
    which file it was saved to. Nothing else covers them -- the other tests here build
    their fixtures from a live State, which is exactly the drift these files suffered.
    """

    def setUp(self):
        app_settings.BASE_DIR = Path(os.path.dirname(os.path.abspath(__file__)))
        app_settings.SESSION_DIR = app_settings.BASE_DIR.joinpath('out')
        app_settings.init()

    @property
    def demo_files(self):
        paths = sorted(models.State().demo_dir.glob('*.hrm'))
        self.assertTrue(paths, 'no demo files found to check')
        return paths

    def test_every_shipped_demo_file_describes_every_field(self):
        """Named per file, and listing what is absent: the loader reports only the first
        missing key, which says nothing about how far behind the file is."""
        for path in self.demo_files:
            with self.subTest(demo=path.name):
                state = models.State()
                with open(path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                missing = sorted({field.slug for field in state.fields} - set(data))
                self.assertEqual(missing, [], f'{path.name} is missing {len(missing)} fields')

    def test_every_shipped_demo_file_loads(self):
        for path in self.demo_files:
            with self.subTest(demo=path.name):
                models.State().load_data_from_file(path)

    def test_every_shipped_demo_file_loads_into_a_usable_form(self):
        """Loading is not enough: a file's values overwrite the form's, so a file can load
        and still describe an analysis the form would refuse. Caught a methane demo whose
        composition had been written as 1% rather than 100%."""
        for path in self.demo_files:
            with self.subTest(demo=path.name):
                state = models.State()
                state.load_data_from_file(path)
                self.assertAlmostEqual(sum(fuel.value_raw for fuel in state.fuels), 1.0,
                                       delta=1e-9, msg='fuel composition must sum to 1')
                resp = state.check_valid_shared_state()
                self.assertNotEqual(resp.status, InputStatus.ERROR, resp.message)

    def test_file_new_restores_the_defaults(self):
        """What File -> New does: the demo it loads is the default form, so a state that
        has been edited comes back to the value a fresh State starts at."""
        state = models.State()
        state.rel_t.value = 400
        state.n_valves.value = 99
        state.load_demo_file_data()
        self.assertEqual(state.rel_t.value, models.State().rel_t.value)
        self.assertEqual(state.n_valves.value, models.State().n_valves.value)
