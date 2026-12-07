#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import json
import unittest

from hyram.phys import Surface

from hyramgui.models import models
from hyramgui.models.enums import FuelMixType
from hyramgui.models.uq_result_inputs import describe_static_parameters
from hyramgui import app_settings


VERBOSE = False


class StateTestCase(unittest.TestCase):
    def setUp(self):
        app_settings.init()

    def test_initial_values(self):
        state = models.State()
        self.assertEqual(state.fuel_mix.value, FuelMixType.h2)
        self.assertEqual(state.conc_h2.value, 100)
        self.assertEqual(state.conc_ch4.value, 0)
        self.assertEqual(state.conc_pro.value, 0)


class PoolSurfaceUnitsTestCase(unittest.TestCase):
    surface_fields = {
        'pool_conductivity': ('thermal_conductivity', 'W/(m-K)', 3.75),
        'pool_diffusivity': ('thermal_diffusivity', 'm<sup>2</sup>/s', 1.23456789e-5),
        'qra_pool_conductivity': ('thermal_conductivity', 'W/(m-K)', 0.0),
        'qra_pool_diffusivity': ('thermal_diffusivity', 'm<sup>2</sup>/s', 4.56789123e-6),
    }

    def setUp(self) -> None:
        app_settings.init()
        self.state = models.State()

    def test_surface_fields_have_one_fixed_si_unit(self) -> None:
        for name, (unit_type, unit, _) in self.surface_fields.items():
            with self.subTest(field=name):
                field = getattr(self.state, name)
                self.assertEqual(field.unit_type.label, unit_type)
                self.assertEqual(field.unit_choices_display, [unit])
                self.assertEqual(field.unit, field.unit_type.std_unit)

    def test_legacy_unitless_sessions_preserve_values_and_gain_units(self) -> None:
        snapshot = self.state.get_state_snapshot()
        for name, (_, _, value) in self.surface_fields.items():
            snapshot[name].update(unit_type='unitless', unit=None, value=value)

        self.state.restore_from_snapshot(snapshot)

        params = self.state.get_prepped_param_dict()
        for name, (unit_type, unit, value) in self.surface_fields.items():
            with self.subTest(field=name):
                field = getattr(self.state, name)
                self.assertEqual(params[name], value)
                self.assertEqual(field.unit_type.label, unit_type)
                self.assertEqual(field.unit_choices_display, [unit])
                self.assertEqual(field.unit, field.unit_type.std_unit)

    def test_fixed_units_and_values_survive_json_round_trip_and_history(self) -> None:
        for name, (_, _, value) in self.surface_fields.items():
            getattr(self.state, name).set_value_raw(value)
        saved = json.loads(json.dumps(self.state.get_state_snapshot()))
        restored = models.State()
        restored.restore_from_snapshot(saved)
        restored.pool_conductivity.value = 5.0
        restored.undo_state_change()
        self.assertEqual(restored.pool_conductivity.value_raw, 3.75)
        restored.redo_state_change()
        self.assertEqual(restored.pool_conductivity.value_raw, 5.0)
        restored.undo_state_change()

        params = restored.get_prepped_param_dict()
        for name, (unit_type, unit, value) in self.surface_fields.items():
            with self.subTest(field=name):
                field = getattr(restored, name)
                self.assertEqual(params[name], value)
                self.assertEqual(field.unit_type.label, unit_type)
                self.assertEqual(field.unit_choices_display, [unit])

    def test_sessions_without_qra_surface_fields_get_fixed_unit_defaults(self) -> None:
        snapshot = self.state.get_state_snapshot()
        for name in ('qra_pool_conductivity', 'qra_pool_diffusivity', 'qra_pool_t_init'):
            snapshot.pop(name)

        self.state.restore_from_snapshot(snapshot)

        self.assertEqual(self.state.qra_pool_conductivity.value_raw, 1.4)
        self.assertEqual(self.state.qra_pool_diffusivity.value_raw, 2.2e-5)
        self.assertEqual(self.state.qra_pool_conductivity.unit_choices_display, ['W/(m-K)'])
        self.assertEqual(self.state.qra_pool_diffusivity.unit_choices_display, ['m<sup>2</sup>/s'])

    def test_uq_surface_summary_uses_the_same_units(self) -> None:
        surface = Surface(thermal_conductivity=3.75, thermal_diffusivity=1.23456789e-5,
                          temperature=273.0)

        rows = describe_static_parameters({'pool_surface_spec': surface})

        units = {row['label']: row['unit'] for row in rows}
        self.assertEqual(units['Thermal conductivity'], 'W/(m-K)')
        self.assertEqual(units['Thermal diffusivity'], 'm<sup>2</sup>/s')


class StateSpeciesTestCase(unittest.TestCase):
    def setUp(self):
        app_settings.init()

    def test_species_output_h2(self):
        state = models.State()
        state.set_fuel_mix(FuelMixType.h2)
        species_dict = state.get_conc_dict()

        self.assertEqual(len(species_dict), 1)
        self.assertTrue('hydrogen' in species_dict)
        self.assertEqual(species_dict['hydrogen'], 100)

    def test_species_output_ch4(self):
        state = models.State()
        state.set_fuel_mix(FuelMixType.ch4)
        species_dict = state.get_conc_dict()

        self.assertEqual(len(species_dict), 1)
        self.assertTrue('methane' in species_dict)
        self.assertEqual(species_dict['methane'], 100)

    def test_species_output_c3h8(self):
        state = models.State()
        state.set_fuel_mix(FuelMixType.c3h8)
        species_dict = state.get_conc_dict()

        self.assertEqual(len(species_dict), 1)
        self.assertTrue('propane' in species_dict)
        self.assertEqual(species_dict['propane'], 100)

    def test_species_output_manual_mix(self):
        state = models.State()
        state.conc_h2.value = 25
        state.conc_ch4.value = 25
        state.conc_pro.value = 50
        species_dict = state.get_conc_dict()

        self.assertEqual(len(species_dict), 3)
        self.assertTrue('hydrogen' in species_dict)
        self.assertEqual(species_dict['hydrogen'], 25)
        self.assertTrue('methane' in species_dict)
        self.assertEqual(species_dict['methane'], 25)
        self.assertTrue('propane' in species_dict)
        self.assertEqual(species_dict['propane'], 50)

    def test_species_output_nist1(self):
        state = models.State()
        state.set_fuel_mix(FuelMixType.nist1)
        species_dict = state.get_conc_dict()

        self.assertEqual(len(species_dict), 10)
        self.assertTrue('hydrogen' not in species_dict)
        self.assertTrue('propane' in species_dict)
        self.assertEqual(species_dict['methane'], 96.521)

    def test_species_output_nist2(self):
        state = models.State()
        state.set_fuel_mix(FuelMixType.nist2)
        species_dict = state.get_conc_dict()

        self.assertEqual(len(species_dict), 10)
        self.assertTrue('hydrogen' not in species_dict)
        self.assertTrue('propane' in species_dict)
        self.assertEqual(species_dict['methane'], 90.673)

    def test_species_output_rg2(self):
        state = models.State()
        state.set_fuel_mix(FuelMixType.rg2)
        species_dict = state.get_conc_dict()

        self.assertEqual(len(species_dict), 9)
        self.assertTrue('hydrogen' not in species_dict)
        self.assertTrue('propane' in species_dict)
        self.assertEqual(species_dict['methane'], 85.905)

    def test_species_output_gu1(self):
        state = models.State()
        state.set_fuel_mix(FuelMixType.gu1)
        species_dict = state.get_conc_dict()

        self.assertEqual(len(species_dict), 7)
        self.assertTrue('hydrogen' not in species_dict)
        self.assertTrue('propane' in species_dict)
        self.assertEqual(species_dict['methane'], 81.441)

    def test_species_output_gu2(self):
        state = models.State()
        state.set_fuel_mix(FuelMixType.gu2)
        species_dict = state.get_conc_dict()

        self.assertEqual(len(species_dict), 7)
        self.assertTrue('hydrogen' not in species_dict)
        self.assertTrue('propane' in species_dict)
        self.assertEqual(species_dict['methane'], 81.212)

    def test_species_change_conc_to_100_h2(self):
        """Updates h2 concentration but doesn't clear others"""
        state = models.State()
        state.set_fuel_mix(FuelMixType.gu2)
        state.conc_h2.value = 100

        species_dict = state.get_conc_dict()
        self.assertEqual(len(species_dict), 8)
        self.assertTrue('hydrogen' in species_dict)
        self.assertEqual(species_dict['hydrogen'], 100)
        self.assertEqual(state.conc_h2.value, 100)
        self.assertEqual(state.conc_ch4.value, 81.212)

    def test_species_change_conc_to_50_ch4(self):
        state = models.State()
        state.set_fuel_mix(FuelMixType.nist1)
        state.conc_ch4.value = 50

        species_dict = state.get_conc_dict()
        self.assertEqual(len(species_dict), 10)
        self.assertTrue('hydrogen' not in species_dict)
        self.assertEqual(species_dict['methane'], 50)
        self.assertEqual(state.conc_ch4.value, 50)
        self.assertEqual(state.conc_h2.value, 0)
        self.assertEqual(state.conc_pro.value, 0.46)


class AccumulationValidationTestCase(unittest.TestCase):
    def setUp(self):
        app_settings.init()
        self.state = models.State()

    def test_output_times_cannot_be_empty(self):
        self.state.out_ts.value = []

        response = self.state.check_valid_accum()

        self.assertEqual(response.message, 'Enter at least one output pressure time')

    def test_maximum_time_covers_every_output_time(self):
        self.state.out_ts.value = [1, 29.5, 12]
        self.state.t_max.value = 20

        response = self.state.check_valid_accum()

        self.assertEqual(response.message, 'Enter maximum time greater than output times')

    def test_intersection_times_and_pressures_must_pair(self):
        self.state.do_p_ts.value = True
        self.state.pair_ts.value = [1, 15, 20]
        self.state.pair_ps.value = [13.8, 15]

        response = self.state.check_valid_accum()

        self.assertEqual(response.message, 'Enter one pressure for each intersection time')
