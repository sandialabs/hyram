#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import unittest

import scipy.constants as spc

from hyram.qra import uq
from hyram.qra.uq.distributions import ConstantInput, UncertainInput, UQMultiInput
from hyram.qra.uq.defaults import default_dispenser_failure_names
from hyram.phys import Surface

class TestSetDispenserFailures(unittest.TestCase):
    """
    Test calculation of UQ test_set_dispenser_failures.
    """
    def test_set_dispenser_failures(self):
        """
        Check that the parameters for dispenser failures are parsed
        into its subcomponents correctly
        """
        test_failure_set_samples = {name: [0.1] for name in
                                    default_dispenser_failure_names}
        test_dfs = uq.set_dispenser_failures(test_failure_set_samples)
        exp_failures = [failure_name for failure_name in
                        default_dispenser_failure_names if failure_name not in 
                        ['num_vehicles', 'daily_fuelings', 'vehicle_days']]
        self.assertListEqual(list(test_dfs.failures.keys()), exp_failures)


class TestSubstituteDefaults(unittest.TestCase):
    """
    Test substitute_defaults function
    """
    def test_substitute_defaults(self):
        """Check that defaults are properly overwritten"""
        defaults = UQMultiInput(
            name='test',
            inputs=[
                ConstantInput(name='a', value=1),
                ConstantInput(name='b', value=2),
                UncertainInput(name='c',
                            distribution_type='beta',
                            parameters={'a': 0.5, 'b': 5e5})
            ]
        )    
        subs = UQMultiInput(
            name='test',
            inputs=[
                UncertainInput(name='b',
                            distribution_type='lognormal',
                            parameters={'mu': 0.1, 'sigma': 1}),
                ConstantInput(name='c', value=3),
                ConstantInput(name='d', value=4),
            ]
        )
        test_output = uq.substitute_defaults(defaults, subs)
        exp_output_names = ['a', 'b', 'c', 'd']
        exp_output_types = [ConstantInput, UncertainInput,
                            ConstantInput, ConstantInput]
        
        self.assertListEqual(
            [out.name for out in test_output.inputs], exp_output_names)
        self.assertListEqual(
            [type(out) for out in test_output.inputs], exp_output_types)


class TestSetComponent(unittest.TestCase):
    """
    Test set_component function
    """
    def test_set_component(self):
        """
        Check that a component is correctly created with the given inputs,
        including correct sorted of leak frequencies
        """
        component_name = 'compressor'
        component_count = 2
        leak_freq_sample = {
            0.01: [0.01, 0.02],
            1:    [0.05, 0.06],
            0.1:  [0.03, 0.04],
            10:   [0.07, 0.08],
            100:  [0.09, 0.10]}
        test_component = uq.set_component(
            component_name=component_name,
            leak_freq_sample=leak_freq_sample)
        exp_leak_freqs = [[0.01, 0.02],
                          [0.03, 0.04],
                          [0.05, 0.06],
                          [0.07, 0.08],
                          [0.09, 0.10]]
        
        self.assertEqual(test_component.name, component_name)
        self.assertEqual(test_component.quantity, component_count)
        self.assertEqual(test_component.leak_freqs, exp_leak_freqs)


class TestSetLocations(unittest.TestCase):
    """
    Test set_locations function
    """
    def test_set_locations(self):
        """Check that the separated x/y/z sampled parameters are correctly
        stacked into (x, y, z) format
        """
        locations = {'x': [1, 2],
                     'y': [3, 4],
                     'z': [5, 6]}
        test_locations = uq.set_locations(locations)
        exp_locations = [(1, 3, 5), (2, 4, 6)]

        self.assertListEqual(test_locations, exp_locations)


class TestSetListInputs(unittest.TestCase):
    """
    Test set_list_inputs function
    """
    def test_set_list_inputs(self):
        """
        Check that the sample dictionary for list inputs is correctly
        sorted and flattened into a 1D list
        """
        sample_dict1 = {1: ['one'], 3: ['three'], 2: ['two']}
        sample_dict2 = {'c': [5, 6], 'b': [4], 'a': [1, 2, 3]}
        test_input_list1 = uq.set_list_inputs(sample_dict1)
        test_input_list2 = uq.set_list_inputs(sample_dict2)
        exp_input_list1 = ['one', 'two', 'three']
        exp_input_list2 = [1, 2, 3, 4, 5, 6]
        
        self.assertEqual(test_input_list1, exp_input_list1)
        self.assertEqual(test_input_list2, exp_input_list2)


class TestEvaluateQRAUQ(unittest.TestCase):
    """
    Test evaluate_qra_uq function
    """
    rel_species = 'H2'
    study_type = 'random'
    num_samples = 3
    static_parameters = {
        "pipe_inner_diam": 0.245 * spc.inch,  # m
        "amb_temp": 15 + spc.zero_Celsius,  # K
        "amb_pres": 101325,  # Pa
        "rel_temp": 15 + spc.zero_Celsius,  # K
        "rel_pres": 35  * spc.mega,  # Pa
        "rel_phase": None,
        "ign_probs": None,
        "occupant_hours": None,
        "ft_overrides": None,
        "rel_species": rel_species,
        "discharge_coeff": 1,
        "mass_flow_rates": None,
        "detection_credit": 0.9,
        "overp_method": 'bst',
        "tnt_factor": 0.03,
        "bst_flame_speed": 0.35,
        "thermal_probit_id": 'eise',
        "exposure_time": 60,  # s
        "overp_probit_id": 'head',
        "nozzle_model": 'yuce',
        "rel_angle": 0,
        "rel_humid": 0.89,
        "pool_surface_spec": Surface(thermal_conductivity=2.25, thermal_diffusivity=1e-6),
        "verbose": False
    }

    occupant_location_parameters1 = UQMultiInput(
        name='locations',
        quantity=2,
        inputs=[
            UncertainInput(
                name='x',
                distribution_type='beta',
                parameters={'a': 0.5, 'b': 5e5}),
            UncertainInput(
                name='y',
                distribution_type='lognormal',
                parameters={'mu': 0.1, 'sigma': 1}),
            ConstantInput(
                name='z',
                value=5)]
    )
    occupant_location_parameters2 = UQMultiInput(
        name='locations',
        inputs=[
            UncertainInput(
                name='x',
                distribution_type='beta',
                parameters={'a': 0.5, 'b': 5e5}),
            UncertainInput(
                name='y',
                distribution_type='lognormal',
                parameters={'mu': 0.1, 'sigma': 1}),
            ConstantInput(
                name='z',
                value=6)]
    )

    flow_thresholds_parameters = UQMultiInput(
        name='flow_thresholds',
        inputs=[
            UncertainInput(
                name=1,
                distribution_type='beta',
                parameters={'a': 0.5, 'b': 5e5}),
            ConstantInput(
                name=2,
                value=2)
        ]
    )
    immed_ign_probs_parameters = UQMultiInput(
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
    delayed_ign_probs_parameters = UQMultiInput(
        name='delayed_ign_probs',
        inputs=[
            UncertainInput(
                name=1,
                distribution_type='normal',
                parameters={'mean': 0.04,
                            'std_deviation': 0.004}),
            UncertainInput(
                name=2,
                distribution_type='normal',
                parameters={'mean': 0.05,
                            'std_deviation': 0.005}),
            ConstantInput(
                name=3,
                value=0.06),
        ]
    )
    pooling_ign_probs_parameters = UQMultiInput(
        name='pooling_ign_probs',
        inputs=[
            UncertainInput(
                name=1,
                distribution_type='normal',
                parameters={'mean': 0.04,
                            'std_deviation': 0.004}),
            UncertainInput(
                name=2,
                distribution_type='normal',
                parameters={'mean': 0.05,
                            'std_deviation': 0.005}),
            ConstantInput(
                name=3,
                value=0.06),
        ]
    )

    def test_list_params(self):
        """
        Check to ensure sampling study runs successfully with
        mass flow rate, occupant hours, and fault tree overrides
        as probabilistic parameters
        """
        mass_flow_rate_parameters = UQMultiInput(
            name='mass_flow_rates',
            inputs=[
                ConstantInput(
                    name=0.01,
                    value=0.01),
                UncertainInput(
                    name=0.1,
                    distribution_type='beta',
                    parameters={'a': 0.2,
                                'b': 200}),
                UncertainInput(
                    name=1,
                    distribution_type='normal',
                    parameters={'mean': 0.03,
                                'std_deviation': 0.03}),
                UncertainInput(
                    name=10,
                    distribution_type='lognormal',
                    parameters={'mu': 0.4,
                                'sigma': 4}),
                UncertainInput(
                    name=100,
                    distribution_type='uniform',
                    parameters={'lower_bound': 0.005,
                                'upper_bound': 0.5})]
            )
        
        ft_overrides_parameters = UQMultiInput(
            name='ft_overrides',
            inputs=[
                ConstantInput(
                    name=0.01,
                    value=0.01),
                UncertainInput(
                    name=0.1,
                    distribution_type='beta',
                    parameters={'a': 1.1e-6,
                                'b': 200}),
                UncertainInput(
                    name=1,
                    distribution_type='normal',
                    parameters={'mean': 1.1e-7,
                                'std_deviation': 3e-8}),
                UncertainInput(
                    name=10,
                    distribution_type='lognormal',
                    parameters={'mu': 1.1e-8,
                                'sigma': 0.5}),
                UncertainInput(
                    name=100,
                    distribution_type='uniform',
                    parameters={'lower_bound': 1e-9,
                                'upper_bound': 1.2e-9})]
        )

        occupant_hours_group1_parameters = UQMultiInput(
                name='occupant_hours',
                quantity=3,
                inputs=[
                    UncertainInput(
                        name='group_1',
                        distribution_type='normal',
                        parameters={'mean': 2000,
                                    'std_deviation': 3e-8})])
        
        occupant_hours_group2_parameters = UQMultiInput(
                name='occupant_hours',
                quantity=2,
                inputs=[
                    UncertainInput(
                        name='group_2',
                        distribution_type='uniform',
                        parameters={'lower_bound': 1800,
                                    'upper_bound': 2400})])
        uncertain_parameters = [mass_flow_rate_parameters,
                                ft_overrides_parameters,
                                occupant_hours_group1_parameters,
                                occupant_hours_group2_parameters]
        static_parameters = self.static_parameters.copy()
        del static_parameters['mass_flow_rates']
        del static_parameters['ft_overrides']
        del static_parameters['occupant_hours']

        static_parameters['locations'] = [(2.4, 0.0, 2.1),
                                          (17.9, 0.0, 5.1),
                                          (14.9, 0.0, 2.0),
                                          (14.9, 0.0, 4.1),
                                          (8.6, 0.0, 2.7)]
        static_parameters["component_set"] = None
        static_parameters["failure_set"] = None

        results, uq_samples = uq.evaluate_qra_uq(
            species=self.rel_species,
            study_type=self.study_type,
            num_samples=self.num_samples,
            uncertain_parameters=uncertain_parameters,
            static_parameters=static_parameters,
        )

        all_total_pll_values = []
        for result in results:
            all_total_pll_values.append(result['total_pll'])

        self.assertEqual(self.num_samples,
                         len(all_total_pll_values))
        self.assertEqual(self.num_samples,
                         len(set(all_total_pll_values)))

        # Test that all parameters were generated
        for sample in uq_samples:
            self.assertEqual(self.num_samples, len(sample))

    def test_simple_params(self):
        """
        Check to ensure sampling study runs successfully with simple parameters
        """
        uncertain_parameters = [
            UncertainInput(
                name='amb_temp',
                distribution_type='normal',
                parameters={
                    'mean': 15 + spc.zero_Celsius,
                    'std_deviation': 5}),
            UncertainInput(
                name='amb_pres',
                distribution_type='normal',
                parameters={
                    'mean': 101325,
                    'std_deviation': 500}),
            UncertainInput(
                name='rel_temp',
                distribution_type='normal',
                parameters={
                    'mean': 15 + spc.zero_Celsius,
                    'std_deviation': 5}),
            UncertainInput(
                name='rel_pres',
                distribution_type='normal',
                parameters={
                    'mean': 3.5e7,
                    'std_deviation': 1e5})
        ]

        static_parameters = self.static_parameters.copy()
        del static_parameters['amb_temp']
        del static_parameters['amb_pres']
        del static_parameters['rel_temp']
        del static_parameters['rel_pres']

        static_parameters['locations'] = [(2.4, 0.0, 2.1),
                                          (17.9, 0.0, 5.1),
                                          (14.9, 0.0, 2.0),
                                          (14.9, 0.0, 4.1),
                                          (8.6, 0.0, 2.7),
                                          (15.2, 0.0, 4.4),
                                          (6.5, 0.0, 5.3),
                                          (15.6, 0.0, 1.6),
                                          (2.3, 0.0, 4.7)]
        static_parameters["component_set"] = None
        static_parameters["failure_set"] = None

        results, uq_samples = uq.evaluate_qra_uq(
            species=self.rel_species,
            study_type=self.study_type,
            num_samples=self.num_samples,
            uncertain_parameters=uncertain_parameters,
            static_parameters=static_parameters,
        )

        # Test that all parameters were generated
        for sample in uq_samples:
            self.assertEqual(self.num_samples, len(sample))

        all_total_pll_values = []
        for result in results:
            all_total_pll_values.append(result['total_pll'])

        self.assertEqual(self.num_samples,
                         len(all_total_pll_values))
        self.assertEqual(self.num_samples,
                         len(set(all_total_pll_values)))

    def test_complex_params(self):
        """
        Check to ensure sampling study runs successfully with
        component, dispenser, location, and ignition probabilities
        as probabilistic parameters
        """
        compressor_parameters = UQMultiInput(
            name='compressor',
            quantity=2,
            inputs=[
                ConstantInput(
                    name=0.01,
                    value=0.01),
                UncertainInput(
                    name=0.1,
                    distribution_type='lognormal',
                    parameters={'mu': -4.0,
                                'sigma': 0.4}),
                UncertainInput(
                    name=1,
                    distribution_type='normal',
                    parameters={'mean': 0.03,
                                'std_deviation': 0.003}),
                UncertainInput(
                    name=10,
                    distribution_type='trunc_normal',
                    parameters={'mean': 0.04,
                                'std_deviation': 0.01,
                                'upper_bound': 0.99,
                                'lower_bound': 0.0}),
                UncertainInput(
                    name=100,
                    distribution_type='uniform',
                    parameters={'lower_bound': 0.005,
                                'upper_bound': 0.5})
            ]
        )
        dispenser_parameters = UQMultiInput(
            name='failure_set',
            inputs=[
                UncertainInput(
                    name='Nozzle, pop-off',
                    distribution_type='normal',
                    parameters={'mean': 0.03, 'std_deviation': 0.01}),
                ConstantInput(
                    name='Nozzle, failure to close',
                    value=0.002),
                UncertainInput(
                    name='vehicle_days',
                    distribution_type='normal',
                    parameters={
                        'mean': 250,
                        'std_deviation': 20
                    }
                )
            ]
        )
        uncertain_parameters = [compressor_parameters,
                                dispenser_parameters,
                                self.occupant_location_parameters1,
                                self.occupant_location_parameters2,
                                self.flow_thresholds_parameters,
                                self.immed_ign_probs_parameters,
                                self.delayed_ign_probs_parameters,
                                self.pooling_ign_probs_parameters]
        static_parameters = self.static_parameters.copy()
        del static_parameters['ign_probs']

        results, _ = uq.evaluate_qra_uq(
            species=self.rel_species,
            study_type=self.study_type,
            num_samples=self.num_samples,
            uncertain_parameters=uncertain_parameters,
            static_parameters=static_parameters,
        )
        all_total_pll_values = []
        for result in results:
            all_total_pll_values.append(result['total_pll'])

        self.assertEqual(self.num_samples,
                         len(all_total_pll_values))
        self.assertEqual(self.num_samples,
                         len(set(all_total_pll_values)))
