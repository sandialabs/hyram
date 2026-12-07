#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

from copy import deepcopy
import unittest

import numpy as np
from scipy.stats.qmc import LatinHypercube

from hyram.qra.uq import sampling
from hyram.qra.uq import distributions



num_samples = 3
random_seed = 1234
dummy_mixed_variables = [
    distributions.ConstantInput(
        name='input1',
        value=5
    ),
    distributions.UncertainInput(
        name='input2',
        distribution_type='normal',
        parameters={
            'mean': 10,
            'std_deviation': 2
        }
    ),
    distributions.UQMultiInput(
        name='input3',
        inputs=[
            distributions.UncertainInput(
                name='subinput1',
                distribution_type='normal',
                parameters={
                    'mean': 1500,
                    'std_deviation': 100
                }
            ),
            distributions.ConstantInput(
                name='subinput2',
                value=2000
            ),
        ]
    ),
    distributions.UQMultiInput(
        name='input3', # intentionally repeated to test duplicate handling
        quantity=2,
        inputs=[
            distributions.UncertainInput(
                name='subinput3',
                distribution_type='normal',
                parameters={
                    'mean': 1000,
                    'std_deviation': 50
                }
            )
        ]
    )
]


class SamplingTestCase(unittest.TestCase):
    """Class for unit tests of sampling module"""

    def setUp(self):
        """ function to specify common sampling inputs """
        self.variables = [
            distributions.UncertainInput(
                name='uncinp1',
                distribution_type='uniform',
                parameters={'lower_bound': 0, 'upper_bound': 1}),
            distributions.UncertainInput(
                name='uncinp2',
                distribution_type='normal',
                parameters={'mean': 10, 'std_deviation': 2}),
            distributions.ConstantInput(
                name='coninp',
                value=42),
            distributions.UQMultiInput(
                name='uqmultinp',
                quantity=2,
                inputs=[
                    distributions.UncertainInput(
                        name='sub_uncinp',
                        distribution_type='beta',
                        parameters={'a': 2, 'b': 0.2}),
                    distributions.ConstantInput(
                        name='sub_coninp',
                        value=10)
                ]
            )
        ]
        self.num_samples = 3
        self.random_seed = 1234
        self.optimization_method = 'random-cd'
        self.random_study = sampling.RandomStudy(
            sample_size=self.num_samples,
            variables=self.variables,
            random_seed=self.random_seed)
        self.lhs_study = sampling.LHSStudy(
            sample_size=self.num_samples,
            variables=self.variables,
            random_seed=self.random_seed,
            optimization=self.optimization_method)

    def test_randomstudy_init(self):
        """Check that the initialization routine succeeds for a
        random study object
        """
        self.assertEqual(self.random_study.num_uncertain_variables, 3)

    def test_lhsstudy_init(self):
        """Check that the initialization routine succeeds for a
        Latin hypercube study object
        """
        self.assertEqual(self.random_study.num_uncertain_variables, 3)
        self.assertTrue(isinstance(self.lhs_study.lhs_sampler,
                                   LatinHypercube))

    def test_lhsstudy_init_optimization_method_reset(self):
        """Check that the optimization method is reset to None if
        only one uncertain variable is given
        """
        lhs_study = sampling.LHSStudy(
            sample_size=self.num_samples,
            variables=[self.variables[0]],
            random_seed=self.random_seed,
            optimization=self.optimization_method)
        self.assertEqual(lhs_study.optimization, None)

    def test_check_variable_types_bad_type(self):
        """Check that the proper error is raised when an invalid type
        is passed to a study object
        """
        bad_variables = deepcopy(self.variables)
        bad_variables.append(4)
        with self.assertRaises(TypeError) as error_msg:
            sampling.UncertaintyStudy(
                sample_size=self.num_samples,
                variables=bad_variables)

        self.assertIn(
            "All study variables must be a ConstantInput, UncertainInput, ",
            str(error_msg.exception))

    def test_generate_samples_constant(self):
        """Check that the samples from a constant input are indeed constant
        """
        constant_var = distributions.ConstantInput(
            name='test var',
            value=1.234)
        study = sampling.RandomStudy(
            sample_size=self.num_samples,
            variables=[constant_var],
            random_seed=self.random_seed
        )
        self.assertTrue((np.array(study.samples) == 1.234).all())

    def test_generate_samples_trunc_normal(self):
        """Check that the bounding for truncated normal distributions
        works correctly in a sampling study
        """
        uncertain_var = distributions.UncertainInput(
            name='test var',
            distribution_type='trunc_normal',
            parameters={'mean': 0.5, 'std_deviation': 0.3,
                        'lower_bound': 0.3, 'upper_bound': 0.7})
        study = sampling.RandomStudy(
            sample_size=self.num_samples,
            variables=[uncertain_var],
            random_seed=self.random_seed
        )

        self.assertTrue((np.array(study.samples) > 0.3).all())
        self.assertTrue((np.array(study.samples) < 0.7).all())

    def test_generate_samples_trunc_lognormal(self):
        """Check that the bounding for truncated lognormal distributions
        works correctly in a sampling study
        """
        uncertain_var = \
            distributions.UncertainInput(
                name='test var',
                distribution_type='trunc_lognormal',
                parameters={'mu': -0.3, 'sigma': 0.3,
                            'lower_bound': 0.4, 'upper_bound': 1.2})
        study = sampling.RandomStudy(
            sample_size=self.num_samples,
            variables=[uncertain_var],
            random_seed=self.random_seed
        )

        self.assertTrue((np.array(study.samples) > .4).all())
        self.assertTrue((np.array(study.samples) < 1.2).all())

    def test_randomstudy_generate_samples_regression(self):
        """Check that the expected sampled list is returned in the expected
        format for the given random seed number
        """
        study = deepcopy(self.random_study)
        exp_samples = [
            [0.1915194503788923, 0.6221087710398319, 0.4377277390071145],
            [10.942870327464986, 7.618048610587071, 12.865413936852194],
            [42.0, 42.0, 42.0],
            [[0.8873046712837844, 0.9970903713508311],
             [0.90171425801262, 0.3107837491261674],
             [0.9983052483824809, 0.9733471600678182]],
            [[10.0, 10.0],
             [10.0, 10.0],
             [10.0, 10.0]]
        ]

        for i in range(len(exp_samples)):
            np.testing.assert_almost_equal(
                study.samples[i], exp_samples[i])

    def test_lhsstudy_generate_samples_regression(self):
        """Check that the expected sampled list is returned in the expected
        format for the given random seed number
        """
        study = deepcopy(self.lhs_study)
        exp_samples = [
            [0.3411000777672859, 0.2461025253788186, 0.919411235582405],
            [7.465817474307175, 11.71239478741146, 10.806145580152037],
            [42.0, 42.0, 42.0],
            [[0.4815109572901507, 0.9999995945429238],
             [0.9782563681943893, 0.9970793187666535],
             [0.8784468922636963, 0.9992871905519322]],
            [[10.0, 10.0],
             [10.0, 10.0],
             [10.0, 10.0]]
        ]

        for i in range(len(exp_samples)):
            np.testing.assert_almost_equal(
                study.samples[i], exp_samples[i])


class TestGetInputsPerSample(unittest.TestCase):
    """
    Tests for get_inputs_per_sample function
    """
    def test_get_inputs_per_sample_basic(self):
        """
        Check that the proper inputs are parsed from a list of samples
        for basic parameters
        """
        study = sampling.RandomStudy(
            sample_size=num_samples,
            variables=dummy_mixed_variables,
            random_seed=random_seed)
        test_inputs_per_sample = sampling.get_inputs_per_sample(study)
        exp_input1_val = 5
        exp_keys = ['input1', 'input2', 'input3']

        self.assertEqual(test_inputs_per_sample[0]['input1'], exp_input1_val)
        self.assertEqual(len(test_inputs_per_sample), num_samples)
        self.assertListEqual(list(test_inputs_per_sample[0].keys()),
                             exp_keys)

    def test_get_inputs_per_sample_multiinput_handling(self):
        """
        Check that the proper inputs are parsed from a list of samples
        for UQMultiInput parameters
        """
        study = sampling.RandomStudy(
            sample_size=num_samples,
            variables=dummy_mixed_variables,
            random_seed=random_seed)
        test_inputs_per_sample = sampling.get_inputs_per_sample(study)
        test_input3 = test_inputs_per_sample[0]['input3']
        exp_input3_keys = ['subinput1', 'subinput2', 'subinput3']
        exp_input3_lens = [1, 1, 2]
        exp_input3_subinput2_val = [2000]

        self.assertListEqual(list(test_input3.keys()),
                             exp_input3_keys)
        self.assertListEqual(
            [len(subinput) for subinput in test_input3.values()],
            exp_input3_lens)
        self.assertEqual(test_input3['subinput2'], exp_input3_subinput2_val)


class TestCreateStudy(unittest.TestCase):
    """
    Tests for create_study function
    """
    def test_create_study_basic(self):
        """Check that the proper study object is created with the correct
        number of samples
        """
        test_study_random = sampling.create_study(
            study_type='random',
            variables=dummy_mixed_variables,
            num_samples=num_samples
        )

        test_study_lhs = sampling.create_study(
            study_type='lhs',
            variables=dummy_mixed_variables,
            num_samples=num_samples
        )

        self.assertTrue(isinstance(test_study_random, sampling.RandomStudy))
        self.assertTrue(isinstance(test_study_lhs, sampling.LHSStudy))

    def test_create_study_complex(self):
        """Check that the proper study object with correct attributes is
        created when the optional arguments are used
        """
        test_study1 = sampling.create_study(
            study_type='lhs',
            num_samples=num_samples,
            variables=dummy_mixed_variables,
            random_seed=random_seed,
            optimization_method='random-cd'
        )

        test_study2 = sampling.create_study(
            study_type='lhs',
            num_samples=1,
            variables=dummy_mixed_variables[:2],  # only one ConstantInput and UncertainInput
            random_seed=random_seed,
            optimization_method='random-cd'
        )

        self.assertEqual(test_study1.optimization, 'random-cd')
        self.assertEqual(test_study1.random_seed, random_seed)
        self.assertEqual(test_study2.optimization, None)
        self.assertEqual(test_study2.random_seed, random_seed)
