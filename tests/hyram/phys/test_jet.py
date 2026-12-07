#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import unittest
import numpy as np

from hyram.phys import Fluid, Jet, Orifice


VERBOSE = False


class TestJetObject(unittest.TestCase):
    """
    Tests of Jet class
    """
    release_fluid = Fluid('H2',
                          T=298,  # K
                          P=35e6)  # Pa
    ambient_fluid = Fluid('AIR',
                          T=298,  # K
                          P=101325)  # Pa
    orifice = Orifice(d=0.003)  # m
    jet = Jet(release_fluid,
              orifice,
              ambient_fluid,
              verbose=VERBOSE)

    def test_get_xy_distances_to_molefrac_horizontal(self):
        #  Default jet object input for theta0 is 0, which is horizontal
        mole_fraction = 0.04
        distances = self.jet.get_xy_distances_to_mole_fractions(mole_fraction)
        self.assertEqual(distances[mole_fraction][0][0], 0)
        self.assertGreater(distances[mole_fraction][0][1], 0)
        self.assertLess(distances[mole_fraction][1][0], 0)
        self.assertGreater(distances[mole_fraction][1][1], 0)

    def test_get_xy_distances_to_molefrac_vertical(self):
        vertical_jet = Jet(self.jet.fluid,
                           self.jet.developing_flow.orifice,
                           self.jet.ambient,
                           theta0=1.570796)  # 90 deg
        mole_fraction = 0.04
        distances = vertical_jet.get_xy_distances_to_mole_fractions(mole_fraction)
        self.assertLess(distances[mole_fraction][0][0], 0)
        self.assertGreater(distances[mole_fraction][0][1], 0)
        self.assertAlmostEqual(distances[mole_fraction][1][0], 0)
        self.assertGreater(distances[mole_fraction][1][1], 0)

    def test_get_xy_distances_to_multiple_molefracs(self):
        mole_fractions = [0.04, 0.1]
        distances = self.jet.get_xy_distances_to_mole_fractions(mole_fractions)
        for mole_frac in mole_fractions:
            self.assertIn(mole_frac, distances)
        sorted_mole_fracs = sorted(mole_fractions)
        self.assertLessEqual(distances[sorted_mole_fracs[0]][0][0],
                             distances[sorted_mole_fracs[1]][0][0])
        self.assertGreater(distances[sorted_mole_fracs[0]][0][1],
                           distances[sorted_mole_fracs[1]][0][1])
        self.assertLess(distances[sorted_mole_fracs[0]][1][0],
                        distances[sorted_mole_fracs[1]][1][0])
        self.assertGreater(distances[sorted_mole_fracs[0]][1][1],
                           distances[sorted_mole_fracs[1]][1][1])
    
    def test_nn_spec(self):
        nn_str = 'yuce'
        nn_dict = {'conserve_momentum': True, 'T': 'solve_energy'}
        jet_nn_str = Jet(self.release_fluid,
                         self.orifice,
                         self.ambient_fluid,
                         nn_specification = nn_str,
                         verbose=VERBOSE)
        jet_nn_dict = Jet(self.release_fluid,
                          self.orifice,
                          self.ambient_fluid,
                          nn_specification = nn_dict,
                          verbose=VERBOSE)
        self.assertTrue(np.all(jet_nn_str.X_cl == jet_nn_dict.X_cl))
        self.assertTrue(np.all(jet_nn_str.B == jet_nn_dict.B))
        self.assertTrue(np.all(jet_nn_str.S == jet_nn_dict.S))
        
    def test_invalid_mole_frac_contour_levels(self):
        with self.assertRaises(ValueError):
            self.jet.plot_moleFrac_contour(contour_levels=0)
        with self.assertRaises(ValueError):
            self.jet.plot_moleFrac_contour(contour_levels=1)
        with self.assertRaises(ValueError):
            self.jet.plot_moleFrac_contour(contour_levels=[0, 1])