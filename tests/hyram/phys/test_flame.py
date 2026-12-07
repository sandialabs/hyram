#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import unittest
import numpy as np

from hyram.phys import Orifice, Flame, Fluid
from hyram.phys._flame import calc_transmissivity


VERBOSE = False


class TestAtmosphericTransmissivity(unittest.TestCase):
    """
    Test calculation of atmospheric transmissivity
    """
    def test_against_values_from_paper(self):
        path_lengths = [
            10, 100, 1000,
            10, 100, 1000,
            10, 100, 1000,
            10, 100, 1000
        ]  # m
        temperatures = [
            253, 253, 253,
            273, 273, 273,
            293, 293, 293,
            303, 303, 303
        ]  # K
        relative_humidities = [
            0.5, 0.5, 0.5,
            0.5, 0.5, 0.5,
            0.5, 0.5, 0.5,
            0.5, 0.5, 0.5
        ]
        calc_taus = []
        for path_length, amb_temp, rel_humid in zip(path_lengths,
                                                    temperatures,
                                                    relative_humidities):
            tau = calc_transmissivity(path_length, amb_temp, rel_humid)
            calc_taus.append(tau)
        taus_from_paper = [
            0.96, 0.86, 0.72,
            0.91, 0.78, 0.61,
            0.86, 0.71, 0.51,
            0.84, 0.67, 0.47
        ]
        for calc_tau, paper_tau in zip(calc_taus, taus_from_paper):
            tau_diff_pct = (calc_tau - paper_tau) / paper_tau * 100
            self.assertLessEqual(tau_diff_pct, 0.6)


class TestFlameObject(unittest.TestCase):
    """
    Tests of Flame class
    """
    release_fluid = Fluid('H2',
                          T=288,  # K
                          P=35e6)  # Pa
    ambient_fluid = Fluid('AIR',
                          T=288,  # K
                          P=101325)  # Pa
    leak_diam = 0.003  # m
    orifice = Orifice(leak_diam)
    flame = Flame(release_fluid,
                  orifice,
                  ambient_fluid,
                  verbose=VERBOSE)
    flame = flame

    def test_zero_occupants_positional_flux(self):
        locations = []
        rel_humid = 0.5
        fluxes = self.flame.generate_positional_flux(locations, rel_humid)
        self.assertEqual(len(fluxes), 0)

    def test_nn_spec(self):
        nn_str = 'yuce'
        nn_dict = {'conserve_momentum': True, 'T': 'solve_energy'}
        flame_nn_str = Flame(self.release_fluid,
                             self.orifice,
                             self.ambient_fluid,
                             nn_specification = nn_str,
                             verbose=VERBOSE)
        flame_nn_dict = Flame(self.release_fluid,
                              self.orifice,
                              self.ambient_fluid,
                              nn_specification = nn_dict,
                              verbose=VERBOSE)
        self.assertTrue(np.all(flame_nn_str.f_cl == flame_nn_dict.f_cl))
        self.assertTrue(np.all(flame_nn_str.B == flame_nn_dict.B))
        self.assertTrue(np.all(flame_nn_str.S == flame_nn_dict.S))