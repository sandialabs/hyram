#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import unittest

import numpy as np

from hyram.qra.uq import distributions


class SingleInputsTestCase(unittest.TestCase):
    """class for unit tests of
    ConstantInput and UncertainInput classes
    """
    def test_distribution_str(self):
        """unit test of printing out distribution information"""
        uncertain_var1 = distributions.UncertainInput(
            name='test var1',
            distribution_type='normal',
            parameters={'mean': 0.5, 'std_deviation': 0.3})
        exp_uncertain_str = (
            "test var1 is a probabilistic variable " +
            "represented with a norm distribution and " +
            "parameters {'mean': 0.5, 'std_deviation': 0.3}")

        self.assertEqual(str(uncertain_var1), exp_uncertain_str)

    def test_distribution_repr(self):
        uncertain_var1 = distributions.UncertainInput(
            name='test var1',
            distribution_type='normal',
            parameters={'mean': 0.5, 'std_deviation': 0.3})
        exp_uncertain_repr = ('test var1, norm, mean = 0.5, ' +
                              'parameters: mean=0.5, std_deviation=0.3')

        self.assertEqual(
            repr(uncertain_var1), exp_uncertain_repr)

    def test_generate_samples_normal(self):
        uncertain_var = distributions.UncertainInput(
            name='test var',
            distribution_type='normal',
            parameters={'mean': 0.5, 'std_deviation': 0.3})
        exp_mean = 0.5
        exp_std = 0.3

        self.assertEqual(uncertain_var.distribution.mean(), exp_mean)
        self.assertEqual(uncertain_var.distribution.std(), exp_std)

    def test_generate_samples_lognormal(self):
        uncertain_var = distributions.UncertainInput(
            name='test var',
            distribution_type='lognormal',
            parameters={'mu': 0.5, 'sigma': 0.3})
        exp_median = np.exp(0.5)
        exp_variance = (np.exp(0.3**2) - 1)*(np.exp(2*0.5 + 0.3**2))

        self.assertEqual(
            uncertain_var.distribution.median(),
            exp_median)
        self.assertAlmostEqual(
            uncertain_var.distribution.var(),
            exp_variance)

    def test_generate_samples_uniform(self):
        uncertain_var = distributions.UncertainInput(
            name='test var',
            distribution_type='uniform',
            parameters={'lower_bound': -1, 'upper_bound': 3})
        exp_mean = 1
        exp_std = np.sqrt(4/3)
        
        self.assertEqual(uncertain_var.distribution.mean(), exp_mean)
        self.assertEqual(uncertain_var.distribution.std(), exp_std)
        
    def test_plot_distribution_uncertain(self):
        alt_name = 'alt_name'
        plot_limits = [-2, 2]
        uncertain_var = distributions.UncertainInput(
            name='test var',
            distribution_type='normal',
            parameters={'mean': 0.5, 'std_deviation': 0.3})
        uncertain_var.plot_distribution()
        uncertain_var.plot_distribution(alternative_name=alt_name,
                                        plot_limits=plot_limits)


class MultiInputsTestCase(unittest.TestCase):
    """class for unit tests of UQMultiInput class"""
    def setUp(self):
        self.name = 'test var'
        self.inputs = [
            distributions.ConstantInput(name='a', value=1),
            distributions.UncertainInput(name='b',
                           distribution_type='normal',
                           parameters={'mean': 2,
                                       'std_deviation': 0.25}),
            distributions.ConstantInput(name='c', value=3)]
        self.quantity = 4

    def test_uqmultiinput_badinputs(self):
        bad_inputs = [
            distributions.ConstantInput(name='a', value=1),
            distributions.UncertainInput(name='b',
                           distribution_type='normal',
                           parameters={'mean': 2,
                                       'std_deviation': 0.25}),
            'bad input']
        with self.assertRaises(TypeError) as error_msg:
            _ = distributions.UQMultiInput(
                name=self.name,
                inputs=bad_inputs)

        self.assertEqual(str(error_msg.exception),
                        "All inputs must be either a ConstantInput " +
                        "or UncertainInput object")
        
    def test_uqmultiinput_badquantity(self):
        bad_quantity = -2
        with self.assertRaises(ValueError) as error_msg:
            _ = distributions.UQMultiInput(
                name=self.name,
                quantity=bad_quantity,
                inputs=self.inputs)

        self.assertEqual(str(error_msg.exception),
                         'Quantity (-2) must be a non-negative integer')
        
    def test_distribution_str(self):
        """unit test of printing out distribution information"""
        multiinput = distributions.UQMultiInput(
            name=self.name,
            inputs=self.inputs)
        exp_multiinput_str = (
            'test var is a UQ variable ' +
            'with 2 constant inputs and 1 uncertain inputs')

        self.assertEqual(str(multiinput), exp_multiinput_str)

    def test_distribution_str_w_quantity(self):
        """unit test of printing out distribution information"""
        multiinput = distributions.UQMultiInput(
            name=self.name,
            quantity=self.quantity,
            inputs=self.inputs)
        exp_multiinput_str = (
            'test var is a UQ variable representing 4 objects ' +
            'with 2 constant inputs and 1 uncertain inputs')

        self.assertEqual(str(multiinput), exp_multiinput_str)

    def test_distribution_repr_w_quantity(self):
        multiinput = distributions.UQMultiInput(
            name=self.name,
            quantity=self.quantity,
            inputs=self.inputs)
        exp_multiinput_repr = (
            "UQMultiInput test var (4) | " +
            "Constant inputs: [a = 1, c = 3] | " +
            "Uncertain inputs: [b, norm, mean = 2.0, " +
            "parameters: mean=2, std_deviation=0.25]"
        )

        self.assertEqual(repr(multiinput), exp_multiinput_repr)

    def test_distribution_repr(self):
        multiinput = distributions.UQMultiInput(
            name=self.name,
            inputs=self.inputs)
        exp_multiinput_repr = (
            "UQMultiInput test var | " +
            "Constant inputs: [a = 1, c = 3] | " +
            "Uncertain inputs: [b, norm, mean = 2.0, " +
            "parameters: mean=2, std_deviation=0.25]"
        )

        self.assertEqual(repr(multiinput), exp_multiinput_repr)
