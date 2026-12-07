#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import unittest

from hyram.qra import defaults
from hyram.qra.uq.defaults import default_dispenser_failure_parameters
from hyram.qra.uq.distributions import ConstantInput, UncertainInput


class TestGetDefaultIgnitionProbabilities(unittest.TestCase):
    """
    Tests for getting default ignition probabilities for different species
    """
    def setUp(self):
        self.h2_ignition_probs = {
            'flow_thresholds': [0.125, 6.25],  # kg/s
            'immed_ign_probs': [0.008, 0.053, 0.23],
            'delayed_ign_probs': [0.004, 0.027, 0.12],
            'pooling_ign_probs': [0.0, 0.0, 0.0]
        }
        self.non_h2_ignition_probs = {
            'flow_thresholds': [1, 50],  # kg/s
            'immed_ign_probs': [0.007, 0.047, 0.2],
            'delayed_ign_probs': [0.003, 0.023, 0.1],
            'pooling_ign_probs': [0.0, 0.0, 0.0]
        }

    def test_reject_bad_species_type(self):
        bad_species = ['H2', 'CH4']

        self.assertRaises(TypeError,
                          defaults.get_default_ignition_probs,
                          bad_species)

    def test_get_default_ign_probs_pure_h2(self):
        species = 'H2'
        default_ign_probs = defaults.get_default_ignition_probs(species)

        self.assertEqual(default_ign_probs, self.h2_ignition_probs)

    def test_get_default_ign_probs_pure_non_h2(self):
        species = 'CH4'
        default_ign_probs = defaults.get_default_ignition_probs(species)

        self.assertEqual(default_ign_probs, self.non_h2_ignition_probs)

    def test_get_default_ign_probs_h2_mix(self):
        species = {'H2': 0.1, 'CH4': 0.9}
        default_ign_probs = defaults.get_default_ignition_probs(species)

        self.assertEqual(default_ign_probs, self.h2_ignition_probs)

    def test_get_default_ign_probs_non_h2_mix(self):
        species = {'C3H8': 0.1, 'CH4': 0.9}
        default_ign_probs = defaults.get_default_ignition_probs(species)

        self.assertEqual(default_ign_probs, self.non_h2_ignition_probs)


class TestGetDefaultComponentParameters(unittest.TestCase):
    """
    Tests for getting default component parameters for different species
    """
    def test_get_default_h2_gas_leak_frequencies(self):
        gas_h2_pipe_default_freqs = [8.02378743e-06,
                                     3.69732860e-06,
                                     9.56390055e-07,
                                     4.61261827e-07,
                                     1.46623172e-07]
        test_default_freqs = defaults.get_default_leak_frequencies('h2')
        for get_val, check_val in zip(test_default_freqs['pipe'], gas_h2_pipe_default_freqs):
            self.assertAlmostEqual(get_val, check_val)

    def test_get_default_ch4_liq_leak_frequencies(self):
        liq_ch4_hose_default_freqs = [1.51954441e-06,
                                      7.89169198e-06,
                                      4.13143773e-05,
                                      2.13387670e-04,
                                      1.10545308e-03]
        test_default_freqs = defaults.get_default_leak_frequencies('ch4', 'liquid')
        for get_val, check_val in zip(test_default_freqs['hose'], liq_ch4_hose_default_freqs):
            self.assertAlmostEqual(get_val, check_val)


class TestDefaultFailureSet(unittest.TestCase):
    """
    Tests to ensure the static values in default_failure_set
    align with associated UQ distributions
    """
    @classmethod
    def setUpClass(self):
        calc_values = {}
        for input in default_dispenser_failure_parameters.inputs:
            input_name = input.name
            if isinstance(input, ConstantInput):
                input_value = input.value
            elif isinstance(input, UncertainInput):
                if input.distribution_type == 'lognormal':
                    input_value = input.distribution.median()
                else:
                    input_value = input.distribution.mean()
            else:
                raise ValueError(f'Input {input} must be ConstantInput or UncertainInput')
            calc_values[input_name] = input_value
        self.calc_values = calc_values

    def test_nozzle_popoff(self):
        fail_name = 'Nozzle, pop-off'
        default_value = defaults.default_failure_set.failures[fail_name]
        calc_value = self.calc_values[fail_name]
        self.assertAlmostEqual(default_value, calc_value)

    def test_nozzle_ftc(self):
        fail_name = 'Nozzle, failure to close'
        default_value = defaults.default_failure_set.failures[fail_name]
        calc_value = self.calc_values[fail_name]
        self.assertAlmostEqual(default_value, calc_value)

    def test_manual_valve_ftc(self):
        fail_name = 'Manual valve, failure to close'
        default_value = defaults.default_failure_set.failures[fail_name]
        calc_value = self.calc_values[fail_name]
        self.assertAlmostEqual(default_value, calc_value)

    def test_solenoid_valve_ftc(self):
        fail_name = 'Solenoid valves, failure to close'
        default_value = defaults.default_failure_set.failures[fail_name]
        calc_value = self.calc_values[fail_name]
        self.assertAlmostEqual(default_value, calc_value)

    def test_solenoid_valve_ccf(self):
        fail_name = 'Solenoid valves, common-cause failure'
        default_value = defaults.default_failure_set.failures[fail_name]
        calc_value = self.calc_values[fail_name]
        self.assertAlmostEqual(default_value, calc_value)

    def test_prv_fto(self):
        fail_name = 'Pressure-relief valve, failure to open'
        default_value = defaults.default_failure_set.failures[fail_name]
        calc_value = self.calc_values[fail_name]
        self.assertAlmostEqual(default_value, calc_value)

    def test_breakaway_ftc(self):
        fail_name = 'Breakaway coupling, failure to close'
        default_value = defaults.default_failure_set.failures[fail_name]
        calc_value = self.calc_values[fail_name]
        self.assertAlmostEqual(default_value, calc_value)

    def test_overpressure(self):
        fail_name = 'Accident, overpressure during fueling'
        default_value = defaults.default_failure_set.failures[fail_name]
        calc_value = self.calc_values[fail_name]
        self.assertAlmostEqual(default_value, calc_value)

    def test_driveoff(self):
        fail_name = 'Accident, driveoff'
        default_value = defaults.default_failure_set.failures[fail_name]
        calc_value = self.calc_values[fail_name]
        self.assertAlmostEqual(default_value, calc_value)

    def test_num_fuelings(self):
        # TODO: change DispenserFailureSet so that num_vehicles, daily_fuelings, vehicle_days can be each tested explicitly
        calc_value = (self.calc_values['num_vehicles']
                      * self.calc_values['daily_fuelings']
                      * self.calc_values['vehicle_days'])
        default_value = (defaults.default_failure_set.freq_overp_rupture
                         / defaults.default_failure_set.failures['Pressure-relief valve, failure to open']
                         / defaults.default_failure_set.failures['Accident, overpressure during fueling'])
        self.assertAlmostEqual(default_value, calc_value, places=6)
