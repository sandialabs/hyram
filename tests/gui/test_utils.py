#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

"""Unit tests for the pure helpers in hyramgui.utils."""
import unittest

from hyramgui import utils


class RoundToSigFigsTestCase(unittest.TestCase):
    def test_zero_returns_zero(self):
        self.assertEqual(utils.round_to_sig_figs(0, 3), 0)

    def test_rounds_small_and_large(self):
        self.assertEqual(utils.round_to_sig_figs(0.0012345, 3), 0.00123)
        self.assertEqual(utils.round_to_sig_figs(12345, 3), 12300)

    def test_negative_value(self):
        self.assertEqual(utils.round_to_sig_figs(-0.0012345, 2), -0.0012)


class FluidFormulaTestCase(unittest.TestCase):
    def test_name_aliases_normalize(self):
        self.assertEqual(utils.get_fluid_formula_from_name('Hydrogen'), 'h2')
        self.assertEqual(utils.get_fluid_formula_from_name('methane'), 'ch4')
        self.assertEqual(utils.get_fluid_formula_from_name('propane'), 'c3h8')

    def test_unknown_name_passes_through_lowercased(self):
        self.assertEqual(utils.get_fluid_formula_from_name('Argon'), 'argon')

    def test_blend_str_takes_first_species(self):
        self.assertEqual(utils.get_fluid_formula_from_blend_str('Hydrogen[1.00]'), 'h2')
        self.assertEqual(utils.get_fluid_formula_from_blend_str('Methane[0.5]&Propane[0.5]'), 'ch4')


if __name__ == '__main__':
    unittest.main()
