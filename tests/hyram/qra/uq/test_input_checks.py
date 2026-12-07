#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.
from copy import deepcopy
import unittest

from hyram.qra.uq.distributions import (
    ConstantInput, UncertainInput, UQMultiInput)
from hyram.qra.uq.input_checks import (
    check_leak_freq_parameter, check_dispenser_failure_parameter,
    check_occupant_location_parameter, check_ign_probs_parameter,
    check_leak_size_input_parameter)



dummy_logn_dist_params = {
    'mu': 0.1,
    'sigma': 1
}
dummy_beta_dist_params = {
    'a': 0.5,
    'b': 5e5
}


class TestCheckLeakFreqParameter(unittest.TestCase):
    """
    Test of UQ input check check_leak_freq_parameter.
    """
    def setUp(self):
        self.leak_freq_params = UQMultiInput(
            name='Compressor',
            quantity=2,
            inputs= [
                ConstantInput(name=0.01, value=0.05),
                ConstantInput(name=0.1, value=0.04),
                UncertainInput(name=1,
                            distribution_type='normal',
                            parameters={'mean': 0.03,
                                        'std_deviation': 0.003}),
                ConstantInput(name=10, value=0.02),
                UncertainInput(name=100,
                            distribution_type='uniform',
                            parameters={'lower_bound': 0.,
                                        'upper_bound': 0.01})
            ]
        )

    def test_check_leak_freq_parameter_invalid_name(self):
        """
        Check to make sure the proper exceptions are raised when
        the component names are not in the defaults
        """
        bad_leak_freq_params = deepcopy(self.leak_freq_params)
        bad_leak_freq_params.name = 'invalid'

        with self.assertRaises(ValueError) as error_msg:
            check_leak_freq_parameter(bad_leak_freq_params)

        self.assertIn(
            "Component parameter name 'invalid' invalid.",
            str(error_msg.exception))

    def test_check_leak_freq_parameter_invalid_length(self):
        """
        Check to make sure the proper exceptions are raised when
        the leak frequency parameters are not defined for
        all leak sizes
        """
        bad_leak_freq_params = deepcopy(self.leak_freq_params)
        bad_leak_freq_params.inputs = bad_leak_freq_params.inputs[:-1]

        with self.assertRaises(ValueError) as error_msg:
            check_leak_freq_parameter(bad_leak_freq_params)

        self.assertEqual(str(error_msg.exception),
            "Leak frequencies must be specified for all " +
            "5 leak sizes (4 given).")

    def test_check_leak_freq_parameter_invalid_size(self):
        """
        Check to make sure the proper exceptions are raised when
        the leak size names are not in the defaults
        """
        bad_leak_freq_params = deepcopy(self.leak_freq_params)
        bad_leak_freq_params.inputs[3].name = 2

        with self.assertRaises(ValueError) as error_msg:
            check_leak_freq_parameter(bad_leak_freq_params)

        self.assertIn(
            "Leak size '2' invalid.",
            str(error_msg.exception))


class TestCheckDispenserFailureParameter(unittest.TestCase):
    """
    Test of UQ input check check_dispenser_failure_parameter.
    """
    def test_check_dispenser_failure_parameter_invalid_name(self):
        """
        Check to make sure the proper exceptions are raised when
        the dispenser failure parameters names are not in the defaults
        """
        bad_dispenser_failure_params = UQMultiInput(
            name='failure_set',
            inputs=[
                UncertainInput(
                    name='Accident, driveoff',
                    distribution_type='lognormal',
                    parameters=dummy_logn_dist_params),
                UncertainInput(
                    name='Accident, gasoline fight',
                    distribution_type='beta',
                    parameters=dummy_beta_dist_params)
            ])

        with self.assertRaises(ValueError) as error_msg:
            check_dispenser_failure_parameter(bad_dispenser_failure_params)

        self.assertIn(
            "Failure name 'Accident, gasoline fight' invalid.",
            str(error_msg.exception))

    def test_check_dispenser_failure_parameter_invalid_type(self):
        """
        Check to make sure the proper exceptions are raised when
        the dispenser failure parameter is not a UQMultiInput object
        """
        bad_dispenser_failure_params = [
            ConstantInput(
                name='Manual valve, failure to close',
                value=0.001),
            ConstantInput(
                name='Solenoid valves, failure to close',
                value=0.002),
        ]

        with self.assertRaises(TypeError) as error_msg:
            check_dispenser_failure_parameter(bad_dispenser_failure_params)

        self.assertIn(
            "must be provided as a UQMultiInput object",
            str(error_msg.exception))


class TestCheckOccupantLocationParameter(unittest.TestCase):
    """
    Test of UQ input check check_occupant_location_parameter.
    """
    def setUp(self):
        self.occupant_location_parameters = UQMultiInput(
            name='locations',
            quantity=2,
            inputs=[
                UncertainInput(
                    name='x',
                    distribution_type='beta',
                    parameters=dummy_beta_dist_params),
                UncertainInput(
                    name='y',
                    distribution_type='lognormal',
                    parameters=dummy_logn_dist_params),
                ConstantInput(
                    name='z',
                    value=5)]
        )

    def test_check_occupant_location_parameter_invalid_name(self):
        """
        Check to make sure the proper exceptions are raised when
        the direction names are invalid
        """
        bad_location_params = deepcopy(
            self.occupant_location_parameters)
        bad_location_params.inputs[1].name = 'v'

        with self.assertRaises(ValueError) as error_msg:
            check_occupant_location_parameter(bad_location_params)

        self.assertIn(
            "Location name 'v' invalid.",
            str(error_msg.exception))

    def test_check_occupant_location_parameter_invalid_length(self):
        """
        Check to make sure the proper exceptions are raised when
        the leak frequency parameters are not defined for
        all leak sizes
        """
        bad_location_params = deepcopy(
            self.occupant_location_parameters)
        bad_location_params.inputs = bad_location_params.inputs[:-1]

        with self.assertRaises(ValueError) as error_msg:
            check_occupant_location_parameter(bad_location_params)

        self.assertEqual(str(error_msg.exception),
            "Each occupant group location must be " +
            "specified for the x, y, and z directions.")


class TestCheckIgnProbsParameter(unittest.TestCase):
    """
    Test of UQ input check check_ign_probs_parameter.
    """
    def setUp(self):
        self.immed_ign_probs_parameters = UQMultiInput(
            name='immed_ign_probs',
            inputs=[
                UncertainInput(
                    name=1,
                    distribution_type='normal',
                    parameters={'mean': 0.01,
                                'std_deviation': 0.001}),
                UncertainInput(
                    name=2,
                    distribution_type='normal',
                    parameters={'mean': 0.02,
                                'std_deviation': 0.002}),
                ConstantInput(
                    name=3,
                    value=0.03),
            ]
        )
        self.flow_thresholds_parameters = UQMultiInput(
            name='flow_thresholds',
            inputs=[
                UncertainInput(
                    name=1,
                    distribution_type='beta',
                    parameters=dummy_beta_dist_params),
                ConstantInput(
                    name=2,
                    value=2)
            ]
        )

    def test_check_ign_probs_parameter_bad_length(self):
        """
        Check to make sure the proper exceptions are raised when
        the length of the ignition probability parameters does not match
        the number of required keys
        """
        bad_immed_ign_probs_params = deepcopy(self.immed_ign_probs_parameters)
        # only send 1 immed_ign_probs entry
        bad_immed_ign_probs_params.inputs = \
            [bad_immed_ign_probs_params.inputs[0]]
        with self.assertRaises(IndexError) as error_msg:
            check_ign_probs_parameter(bad_immed_ign_probs_params)

        self.assertIn(
            "'immed_ign_probs' must contain a minimum of two entries",
            str(error_msg.exception))

    def test_check_ign_probs_parameter_invalid_toplvl_name(self):
        """
        Check to make sure the proper exceptions are raised when
        the ignition probability top-level key name is invalid
        """
        bad_flow_thresholds_params = deepcopy(self.flow_thresholds_parameters)
        bad_flow_thresholds_params.name = 'bad key'

        with self.assertRaises(ValueError) as error_msg:
            check_ign_probs_parameter(bad_flow_thresholds_params)

        self.assertIn(
            "Ignition probability name 'bad key' invalid.",
            str(error_msg.exception))

    def test_check_ign_probs_parameter_invalid_sublvl_name(self):
        """
        Check to make sure the proper exceptions are raised when
        the ignition probability sub-level key names are invalid
        """
        bad_immed_ign_probs_params = deepcopy(self.immed_ign_probs_parameters)
        bad_immed_ign_probs_params.inputs[0].name = 'bad key'

        with self.assertRaises(TypeError) as error_msg:
            check_ign_probs_parameter(bad_immed_ign_probs_params)

        self.assertIn(
            "Ignition probability input name 'bad key' invalid.",
            str(error_msg.exception))


class TestCheckLeakSizeInputParameter(unittest.TestCase):
    """
    Test of UQ input check check_leak_size_input_parameter.
    """
    def setUp(self):
        self.mass_flow_rates_params = UQMultiInput(
            name='mass_flow_rates',
            inputs= [
                ConstantInput(name=0.01, value=0.05),
                ConstantInput(name=0.1, value=0.04),
                UncertainInput(name=1,
                            distribution_type='normal',
                            parameters={'mean': 0.03,
                                        'std_deviation': 0.003}),
                ConstantInput(name=10, value=0.02),
                UncertainInput(name=100,
                            distribution_type='uniform',
                            parameters={'lower_bound': 0.,
                                        'upper_bound': 0.01})
            ]
        )

    def test_check_leak_size_input_parameter_invalid_leak_size(self):
        """
        Check that the proper error is raised when the inputs related to
        leak size contain an invalid leak size
        """
        bad_mfr_params = deepcopy(self.mass_flow_rates_params)
        bad_mfr_params.inputs[0].name = 0.02

        with self.assertRaises(ValueError) as error_msg:
            check_leak_size_input_parameter(bad_mfr_params)

        self.assertIn(
            "Leak size '0.02' invalid.",
            str(error_msg.exception))

    def test_check_leak_size_input_parameter_missing_leak_size(self):
        """
        Check that the proper error is raised when the inputs related to
        leak size do not contain all the required leak sizes
        """
        bad_mfr_params = deepcopy(self.mass_flow_rates_params)
        bad_mfr_params.inputs = bad_mfr_params.inputs[:-1]

        with self.assertRaises(ValueError) as error_msg:
            check_leak_size_input_parameter(bad_mfr_params)

        self.assertEqual(
            str(error_msg.exception),
            "Mass flow rates must be specified for all " +
            "5 leak sizes (4 given).")

