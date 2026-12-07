#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import unittest

from hyram.qra.uq import defaults
from hyram.qra.defaults import get_default_leak_frequencies


class TestCreateDefaultComponentParameters(unittest.TestCase):
    """
    Tests for getting default component parameters for different species
    """
    def test_reject_bad_species_type(self):
        bad_species = 'h20'
        self.assertRaises(ValueError,
                          defaults.create_default_component_parameters, bad_species)

    def test_get_default_component_parameters_gas_h2(self):
        species = 'H2'
        def_params = defaults.create_default_component_parameters(species)
        def_components_gas_h2 = ['compressor', 'vessel', 'filter', 'hose',
                                 'joint', 'pipe', 'valve', 'instrument']
        self.assertTrue(all(comp.name in def_components_gas_h2 for comp in def_params))

    def test_get_default_component_parameters_liq_h2(self):
        species = 'H2'
        phase = 'liquid'
        def_params = defaults.create_default_component_parameters(species, phase)
        def_components_liq_h2 = ['vessel', 'flange', 'hose', 'pipe', 'valve']
        self.assertTrue(all(comp.name in def_components_liq_h2 for comp in def_params))

    def test_get_default_component_parameters_gas_ch4(self):
        species = 'CH4'
        def_params = defaults.create_default_component_parameters(species)
        def_components_gas_ch4 = ['compressor', 'vessel', 'filter', 'hose',
                                  'joint', 'pipe', 'valve', 'instrument', 'exchanger']
        self.assertTrue(all(comp.name in def_components_gas_ch4 for comp in def_params))

    def test_get_default_component_parameters_liq_ch4(self):
        species = 'CH4'
        phase = 'liquid'
        def_params = defaults.create_default_component_parameters(species, phase)
        def_components_liq_ch4 = ['vessel', 'flange', 'hose',
                                    'pipe', 'valve', 'exchanger']
        self.assertTrue(all(comp.name in def_components_liq_ch4 for comp in def_params))

    def test_get_default_component_parameters_c3h8(self):
        species = 'C3H8'
        def_params = defaults.create_default_component_parameters(species)
        def_components_c3h8 = ['compressor', 'vessel', 'filter', 'flange',
                               'hose', 'pipe', 'valve']
        self.assertTrue(all(comp.name in def_components_c3h8 for comp in def_params))


class TestDefaultLeakFreqValues(unittest.TestCase):
    """
    Tests to ensure the static values in `get_default_leak_frequencies`
    align with associated UQ distributions
    """
    def check_scalar_to_median(self, specie, phase):
        static_freqs = get_default_leak_frequencies(specie, phase)
        freq_dists = defaults.get_default_leak_freq_dists(specie, phase)
        self.assertSequenceEqual(static_freqs.keys(), freq_dists.keys())
        for component in static_freqs:
            self.assertEqual(len(static_freqs[component]), len(freq_dists[component]))
            for leak_size_idx in range(len(static_freqs[component])):
                static_freq = static_freqs[component][leak_size_idx]
                calc_freq = freq_dists[component][leak_size_idx].distribution.median()
                self.assertAlmostEqual(static_freq, calc_freq, places=4)

    def test_scalar_to_median_leak_freqs_h2_gas(self):
        self.check_scalar_to_median(specie='h2', phase=None)

    def test_scalar_to_median_leak_freqs_h2_liq(self):
        self.check_scalar_to_median(specie='h2', phase='liquid')

    def test_scalar_to_median_leak_freqs_ch4_gas(self):
        self.check_scalar_to_median(specie='ch4', phase=None)

    def test_scalar_to_median_leak_freqs_ch4_liq(self):
        self.check_scalar_to_median(specie='ch4', phase='liquid')

    def test_scalar_to_median_leak_freqs_c3h8_gas(self):
        self.check_scalar_to_median(specie='c3h8', phase=None)

    def test_scalar_to_median_leak_freqs_c3h8_liq(self):
        self.check_scalar_to_median(specie='c3h8', phase='liquid')
