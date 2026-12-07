#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import os
import unittest

import numpy as np

from hyram.qra import effects
from hyram.phys import Orifice, DevelopingFlow, Combustion, Fluid
from hyram.utilities import misc_utils

OUTPUT_DIR = 'out'
VERBOSE = False


class TestThermalEffects(unittest.TestCase):
    """
    Test calculation of thermal effects
    """
    def setUp(self):
        amb_fluid = Fluid('AIR',
                          T=288,  # K
                          P=101325)  # Pa
        rel_fluid = Fluid('H2',
                          T=288,  # K
                          P=35e6)  # Pa
        rel_angle = 0  # radians
        leak_diams = [0.001, 0.003]  # m
        orifices = [Orifice(leak_diam) for leak_diam in leak_diams]
        not_nozzle_model = 'yuce'

        self.developing_flows = [DevelopingFlow(rel_fluid, o, amb_fluid,
                                                theta0=rel_angle,
                                                nn_specification=not_nozzle_model,
                                                verbose=VERBOSE) for o in orifices]
        self.chem = Combustion(rel_fluid)
        self.locations = [(5, 0, 1), (6, 1, 2), (7, 0, 2)]  # m
        self.rel_humid = 0.89
        self.verbose=VERBOSE

    def test_calc_thermal_effects(self):
        for developing_flow in self.developing_flows:
            fluxes = effects.calc_thermal_effects(developing_flow,
                                                  self.locations,
                                                  self.chem,
                                                  self.rel_humid,
                                                  self.verbose)
            self.assertGreater(max(fluxes), 0)

    def test_zero_occupants(self):
        no_locations = []
        for developing_flow in self.developing_flows:
            fluxes = effects.calc_thermal_effects(developing_flow,
                                                  no_locations,
                                                  self.chem,
                                                  self.rel_humid,
                                                  self.verbose)
            self.assertEqual(len(fluxes), 0)


class TestOverpressureEffects(unittest.TestCase):
    """
    Test calculation of overpressure effects
    """
    def setUp(self):
        leak_diams = [0.001, 0.003]  # m
        orifices = [Orifice(leak_diam) for leak_diam in leak_diams]
        notional_nozzle_model = 'yuce'
        release_fluid = Fluid('H2',
                              T=288,  # K
                              P=35e6)  # Pa
        ambient_fluid = Fluid('AIR',
                              T=288,  # K
                              P=101325)  # Pa
        release_angle = 0  # radians

        self.developing_flows = [DevelopingFlow(release_fluid, o, ambient_fluid,
                                                theta0=release_angle,
                                                nn_specification=notional_nozzle_model,
                                                verbose=VERBOSE) for o in orifices]
        self.overp_method = 'bst'
        self.locations = [(5, 0, 1), (6, 1, 2), (7, 0, 2)]  # m
        self.BST_mach_flame_speed = 0.35
        self.TNT_equivalence_factor = 0.03
        self.verbose = VERBOSE

    def test_calc_overp_effects_TNT(self):
        overp_method = 'tnt'
        for developing_flow in self.developing_flows:
            overpressures, impulses = effects.calc_overp_effects(developing_flow,
                                                                 self.locations,
                                                                 overp_method,
                                                                 self.BST_mach_flame_speed,
                                                                 self.TNT_equivalence_factor,
                                                                 self.verbose)
            self.assertGreater(max(overpressures), 0)
            self.assertGreater(max(impulses), 0)

    def test_calc_overp_effects_BST(self):
        for developing_flow in self.developing_flows:
            overpressures, impulses = effects.calc_overp_effects(developing_flow,
                                                                 self.locations,
                                                                 self.overp_method,
                                                                 self.BST_mach_flame_speed,
                                                                 self.TNT_equivalence_factor,
                                                                 self.verbose)
            self.assertGreater(max(overpressures), 0)
            self.assertGreater(max(impulses), 0)

    def test_calc_overp_effects_Bauwens(self):
        overp_method = 'bauwens'
        for developing_flow in self.developing_flows:
            overpressures, impulses = effects.calc_overp_effects(developing_flow,
                                                                 self.locations,
                                                                 overp_method,
                                                                 self.BST_mach_flame_speed,
                                                                 self.TNT_equivalence_factor,
                                                                 self.verbose)
            self.assertGreaterEqual(max(overpressures), 0)
            self.assertTrue(np.all(np.isnan(impulses)))

    def test_zero_occupants(self):
        no_locations = []
        for developing_flow in self.developing_flows:
            overpressures, impulses = effects.calc_overp_effects(developing_flow,
                                                                 no_locations,
                                                                 self.overp_method,
                                                                 self.BST_mach_flame_speed,
                                                                 self.TNT_equivalence_factor,
                                                                 self.verbose)
            self.assertEqual(len(overpressures), 0)
            self.assertEqual(len(impulses), 0)


class TestCalcEffects(unittest.TestCase):
    """
    Test calculation of all physical effects
    """
    def setUp(self):
        rel_temp = 288  # K
        rel_pres = 35e6  # Pa
        amb_temp = 288  # K
        amb_pres = 101325  # Pa
        rel_angle = 0  # radians
        leak_diam = 0.001  # m
        not_nozzle_model = 'yuce'
        rel_humid = 0.89
        overp_method = 'bst'
        bst_flame_speed = 0.35
        tnt_factor = 0.03
        locations = [(5, 0, 1), (6, 1, 2), (7, 0, 2)]  # m

        amb_fluid = Fluid('AIR',
                          T=amb_temp,  # K
                          P=amb_pres)  # Pa
        rel_fluid = Fluid('H2',
                          T=rel_temp,  # K
                          P=rel_pres)  # Pa
        orifice = Orifice(leak_diam)
        chem = Combustion(rel_fluid)

        self.developing_flow = DevelopingFlow(rel_fluid, orifice, amb_fluid,
                                              theta0=rel_angle,
                                              nn_specification=not_nozzle_model,
                                              verbose=VERBOSE)
        self.locations = locations
        self.effects_params = {
            'chem': chem,
            'rel_humid': rel_humid,
            'overp_method': overp_method,
            'bst_flame_speed': bst_flame_speed,
            'tnt_factor': tnt_factor
        }
        self.verbose=VERBOSE

    def test_zero_occupants(self):
        no_locations = []
        no_effects = effects.calc_effects(consequence_type='thermal',
                                          developing_flow=self.developing_flow,
                                          locations=no_locations,
                                          effects_params=self.effects_params,
                                          verbose=self.verbose)
        self.assertEqual(len(no_effects), 0)

    def test_bad_effect_type(self):
        effect_type = 'na'
        with self.assertRaises(ValueError):
            effects.calc_effects(consequence_type=effect_type,
                                 developing_flow=self.developing_flow,
                                 locations=self.locations,
                                 effects_params=self.effects_params,
                                 verbose=self.verbose)

    def test_none_effects(self):
        effect_type = None
        end_state_effects = effects.calc_effects(consequence_type=effect_type,
                                                 developing_flow=self.developing_flow,
                                                 locations=self.locations,
                                                 effects_params=self.effects_params,
                                                 verbose=self.verbose)
        for effect in end_state_effects:
            self.assertIsNone(effect)

    def test_thermal_effects(self):
        effect_type = 'thermal'
        end_state_effects = effects.calc_effects(consequence_type=effect_type,
                                                 developing_flow=self.developing_flow,
                                                 locations=self.locations,
                                                 effects_params=self.effects_params,
                                                 verbose=self.verbose)
        for heatflux in end_state_effects:
            self.assertGreaterEqual(heatflux, 0)

    def test_overp_effects(self):
        effect_type = 'overp'
        end_state_effects = effects.calc_effects(consequence_type=effect_type,
                                                 developing_flow=self.developing_flow,
                                                 locations=self.locations,
                                                 effects_params=self.effects_params,
                                                 verbose=self.verbose)
        for overp, impulse in end_state_effects:
            self.assertGreaterEqual(overp, 0)
            self.assertGreaterEqual(impulse, 0)


class TestEffectPlots(unittest.TestCase):
    """
    Test plotting of thermal and overpressure effects
    """
    def test_plot_effect_positions(self):
        test_effects = [0.06, 0.01]
        effect_label = 'Test Effect [units]'
        output_dir = misc_utils.get_output_folder(OUTPUT_DIR)
        filename = 'test_effect_positions.png'
        filepathname = os.path.join(output_dir, filename)
        title = 'Test Effect Positions Plot'
        x_locations = [1, 5]
        z_locations = [1, 2]
        effects.plot_effect_positions(test_effects,
                                      effect_label,
                                      filepathname,
                                      title,
                                      x_locations,
                                      z_locations)
        self.assertTrue(os.path.isfile(filepathname))
