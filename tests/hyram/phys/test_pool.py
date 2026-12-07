#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import unittest

from scipy import constants
import numpy as np
from matplotlib.pyplot import Figure

from hyram.phys import Cryogen, Surface, Pool, Fluid, Orifice, Wind, Jet

VERBOSE = False
OUTPUT_DIR = 'out'


class TestPool(unittest.TestCase):
    """
    Tests of Pool class
    """
    LN2 = Cryogen('N2')
    concrete = Surface(thermal_conductivity=1.4, thermal_diffusivity=2.2e-5, temperature=273)
    pool = Pool(LN2, concrete)

    def test_shallow(self):
        mass_flow = lambda t: 2.5e-3*self.LN2.rho_l*(t<10)
        inflow_radius=0.1
        max_radius=20
        sim_time= 2

        self.pool.solve_shallow(mass_flow, inflow_radius, sim_time, max_radius)
        self.assertAlmostEqual(self.pool.time[-1], sim_time)
        self.assertTrue(np.all(self.pool.radius >= 0))
    
    def test_GASP(self):
        mass_flow = lambda t: 2.5e-3*self.LN2.rho_l*(t<10)
        inflow_radius=0.1
        sim_time= 2

        self.pool.solve_GASP(mass_flow, inflow_radius, sim_time)
        self.assertAlmostEqual(self.pool.time[-1], sim_time)
        self.assertTrue(np.all(self.pool.radius >= 0))
    
    def test_engineering(self):
        mass_flow = lambda t: 2.5e-3*self.LN2.rho_l*(t<10)
        sim_time= 2
        self.pool.solve_engineering(mass_flow, sim_time)

        self.assertAlmostEqual(self.pool.time[-1], sim_time)
        self.assertTrue(np.all(self.pool.radius >= 0))
        
    def test_plot(self):
        self.pool = Pool(self.LN2, self.concrete)
        with self.assertRaises(RuntimeError):
            fig = self.pool.plot_radius()
        mass_flow = lambda t: 2.5e-3*self.LN2.rho_l*(t<10)
        sim_time= 2
        self.pool.solve_engineering(mass_flow, sim_time)
        
        fig = self.pool.plot_radius()
        self.assertTrue(type(fig) == Figure)
        fig = self.pool.plot_radius(savefig=True, directory=OUTPUT_DIR)
        self.assertTrue(type(fig) == str)

class TestVaporizingPool(unittest.TestCase):
    '''
    Tests of vaporizing pool in a cross-wind
    '''
    def test_vaporizing_pool_in_cross_wind(self):
        LH2 = Fluid('H2', P = 101325*.8, phase = 'liquid')
        H2 = Fluid('H2', P = 101325*.8, phase = 'gas')
        o = Orifice(1)
        air = Fluid('air', P = 101325*.8, T = 273+10)
        winds = [Wind(v*constants.mile/constants.hour, theta = 0)
                 for v in [2,3,4]]
        jets = [Jet(H2, o, air, wind = w, theta0 = np.pi/2, 
                mdot = 10*constants.liter/constants.minute*LH2.rho, 
                c_entrain_parallel = 0.1, c_entrain_perpendicular = 5) for w in winds]
        extents = [jet.get_xy_distances_to_mole_fractions([.04])[.04] for jet in jets]
        xmaxes = [extent[0][1] for extent in extents]
        ymaxes = [extent[1][1] for extent in extents]
        self.assertTrue(np.all(xmaxes != 0)) #wind is pushing 4% x extent off the centerline
        self.assertTrue(np.all(np.diff(xmaxes) > 0)) #4% plume extent in x increases with increasing wind
        self.assertTrue(np.all(np.diff(ymaxes) < 0)) #4% plume extent in y decreases with increasing wind
        