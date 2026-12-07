#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import unittest
import numpy as np

from hyram.phys._therm import CoolPropWrapper, Combustion, FluidSpecParser, FuelProperties
from hyram.phys import Fluid


VERBOSE = False


class TestPropsSI(unittest.TestCase):
    pressure = 1286500
    entropy = 10761.12726
    therm = CoolPropWrapper('H2')

    def test_wrapper_single(self):
        t = self.therm.PropsSI('T', P=self.pressure, S=self.entropy)
        self.assertTrue

    def test_wrapper_multi(self):
        h, rho = self.therm.PropsSI(['H', 'D'], P=self.pressure, S=self.entropy)
        self.assertTrue

    def test_wrapper_blend(self):
        therm = CoolPropWrapper("METHANE[0.5]&HYDROGEN[0.5]")
        t = therm.PropsSI('T', P=self.pressure, S=self.entropy)
        self.assertTrue

class TestCombustion(unittest.TestCase):
    H2 = Fluid('H2', P = 101325, T = 298)
    CH4 = Fluid('CH4', P = 101325, T = 298)
    comb_H2 = Combustion(H2)
    comb_CH4 = Combustion(CH4)

    def test_H2_absorption_coeff(self):
        self.assertAlmostEqual(self.comb_H2.absorption_coeff, 0.23, None, "H2 absorption coefficient not 0.23", 0.02)

    def test_CH4_absorption_coeff(self):
        self.assertAlmostEqual(self.comb_CH4.absorption_coeff, 0.5, None, "CH4 absorption coefficient not 0.5", 0.02)

class TestFluidSpecParser(unittest.TestCase):
    def test_process_fluid_specification(self):
        self.assertEqual(FluidSpecParser.process_fluid_specification('H2'), 
                         FluidSpecParser.process_fluid_specification('hydrogen'))
        self.assertEqual(FluidSpecParser.process_fluid_specification({'H2':1}), 
                         FluidSpecParser.process_fluid_specification('H2'))
        self.assertEqual(FluidSpecParser.process_fluid_specification({'H2':0.5, 'CH4':0.5}), 
                         FluidSpecParser.process_fluid_specification('H2[0.5]&CH4[0.5]'))
        self.assertEqual(FluidSpecParser.process_fluid_specification({'H2':0.5, 'CH4':0.5}), 
                         FluidSpecParser.process_fluid_specification('Hydrogen[0.5]&Methane[0.5]'))
        with self.assertRaises(ValueError):
            FluidSpecParser.process_fluid_specification({'H2':0.5, 'CH4':0.9})
        with self.assertRaises(ValueError):
            FluidSpecParser.process_fluid_specification({'H2':1.1})
        with self.assertRaises(ValueError):
            FluidSpecParser.process_fluid_specification({'H2':0.5, 'CH4':-0.5})
    def test_is_blend(self):
        self.assertTrue(FluidSpecParser.is_blend(FluidSpecParser.process_fluid_specification({'H2':.1, 'CH4':.9})))
        self.assertFalse(FluidSpecParser.is_blend(FluidSpecParser.process_fluid_specification('H2')))
    def test_eos(self):
        eos = FluidSpecParser.coolprop_string_to_abstract_state('H2[0.5]&CH4[0.5]')
        self.assertTrue(np.all(eos.get_mole_fractions() == np.array([0.5, 0.5])))
        
class TestFuelProperties(unittest.TestCase):
    def test_hydrogen(self):
        fuel_H2 = FuelProperties('H2')
        self.assertAlmostEqual(0.04, fuel_H2.LFL)
        self.assertAlmostEqual(0.75, fuel_H2.UFL)
        self.assertAlmostEqual(120e6, fuel_H2.dHc)
    
    def test_blend(self):
        blend_from_dict = FuelProperties({'H2':0.5, 'CH4':0.5})
        blend_from_string = FuelProperties('H2[0.5]&CH4[0.5]')
        fuel_H2 = FuelProperties('H2')
        self.assertEqual(blend_from_string.LFL, blend_from_dict.LFL)
        self.assertEqual(blend_from_string.UFL, blend_from_dict.UFL)
        self.assertEqual(blend_from_string.dHc, blend_from_dict.dHc)
        self.assertNotEqual(blend_from_string.LFL, fuel_H2.LFL)
        self.assertNotEqual(blend_from_string.UFL, fuel_H2.UFL)
        self.assertNotEqual(blend_from_string.dHc, fuel_H2.dHc)
        
    def test_unknown_fuel(self):
        with self.assertRaises(ValueError):
            FuelProperties('ammonia')