#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import copy
import unittest

import scipy.constants as spc

from hyram.qra import analysis
from hyram.qra.fault_tree.dispenser_failure import DispenserFailureSet
from hyram.qra.fault_tree.component import create_component_set
from hyram.phys import Surface


VERBOSE = False

TEST_PARAMS = {
    "pipe_inner_diam": 0.245 * spc.inch,  # m
    "amb_temp": 15 + spc.zero_Celsius,  # K
    "amb_pres": 101325,  # Pa
    "rel_temp": 15 + spc.zero_Celsius,  # K
    "rel_pres": 35  * spc.mega,  # Pa
    "rel_species": 'H2',
    "locations": [
        (2.4, 0.0, 2.1),
        (17.9, 0.0, 5.1),
        (14.9, 0.0, 2.0),
        (14.9, 0.0, 4.1),
        (8.6, 0.0, 2.7),
        (15.2, 0.0, 4.4),
        (6.5, 0.0, 5.3),
        (15.6, 0.0, 1.6),
        (2.3, 0.0, 4.7)],
    "rel_phase": None,
    "component_set": create_component_set(
        categories=['valve', 'instrument', 'joint', 'hose', 'pipe'],
        quantities=[5, 3, 35, 1, 20],
        species='H2',
        saturated_phase=None),
    "failure_set": DispenserFailureSet(),
    "ft_overrides": None,
    "ign_probs": None,
    "discharge_coeff": 1,
    "mass_flow_rates": None,
    "detection_credit": 0.9,
    "overp_method": 'bst',
    "tnt_factor": 0.03,
    "bst_flame_speed": 0.35,
    "thermal_probit_id": 'eise',
    "exposure_time": 30,  # s
    "overp_probit_id": 'head',
    "nozzle_model": 'yuce',
    "rel_angle": 0,
    "rel_humid": 0.89,
    "verbose": VERBOSE
}


class TestConductAnalysis(unittest.TestCase):
    """
    Test calculation of QRA analysis
    """
    sat_component_set = create_component_set(
        categories=['vessel', 'flange', 'hose', 'pipe', 'valve'],
        quantities=[1, 8, 1, 30, 44],
        species='H2',
        saturated_phase='gas'
    )

    def test_reject_bauwens_with_impulse_probits(self):
        params = copy.deepcopy(TEST_PARAMS)
        for overp_probit_id in ['head', 'coll']:
            params['overp_method'] = 'bauwens'
            params['overp_probit_id'] = overp_probit_id
            with self.assertRaises(ValueError):
                analysis.conduct_analysis(**params)

    def test_sat_vapor(self):
        params = copy.deepcopy(TEST_PARAMS)
        params['rel_phase'] = 'gas'
        params['rel_temp'] = None
        params['rel_pres'] = 1e6
        params['component_set'] = self.sat_component_set
        analysis.conduct_analysis(**params)
        # TODO: come up with a better test assertion
        self.assertTrue(True)  # runs without error

    def test_sat_liquid(self):
        params = copy.deepcopy(TEST_PARAMS)
        params['rel_phase'] = 'liquid'
        params['rel_temp'] = None
        params['rel_pres'] = 1e6
        params['component_set'] = self.sat_component_set
        analysis.conduct_analysis(**params)
        # TODO: come up with a better test assertion
        self.assertTrue(True)  # runs without error

    def test_parse_leak_results(self):
        params = copy.deepcopy(TEST_PARAMS)
        params['ign_probs'] = {
            'flow_thresholds': [0.125, 6.25],
            'immed_ign_probs': [0.008, 0.053, 0.23],
            'delayed_ign_probs': [0.004, 0.027, 0.12],
            'pooling_ign_probs': [0.1, 0.1, 0.5]
        }
        params['pool_surface_spec'] = Surface(thermal_conductivity=2.25, thermal_diffusivity=1e-6)
        results = analysis.conduct_analysis(**params)
        leak_results = results['leak_results']
        for leak_size_str in leak_results:
            leak_result = leak_results[leak_size_str]
            discharge_rate = leak_result['discharge_rate']
            leak_diam = leak_result['leak_diam']
            leak_freqs_by_component = leak_result['component_leaks']
            dispenser_failures = leak_result['dispenser_failures']
            total_leak_freq = leak_result['frequency']
            self.assertGreater(discharge_rate, 0)
            self.assertGreater(leak_diam, 0)
            self.assertIn(type(leak_freqs_by_component), [dict, type(None)])
            self.assertIn(type(dispenser_failures), [dict, type(None)])
            self.assertGreater(total_leak_freq, 0)
            outcome_results = leak_result['outcomes']
            for outcome in outcome_results:
                outcome_result = outcome_results[outcome]
                end_state_prob = outcome_result['prob']
                outcome_freq = outcome_result['freq']
                end_state_effects = outcome_result['effects']
                end_state_consequences = outcome_result['consequences']
                self.assertGreaterEqual(end_state_prob, 0)
                self.assertGreater(outcome_freq, 0)
                self.assertEqual(len(end_state_effects), len(TEST_PARAMS['locations']))
                self.assertEqual(len(end_state_consequences), len(TEST_PARAMS['locations']))

    def test_unchoked_flow(self):
        params = copy.deepcopy(TEST_PARAMS)
        params['rel_pres'] = 151325  # Pa
        params['mass_flow_rates'] = [0.1, 0.2, 0.3, 0.4, 0.5]  # kg/s
        results = analysis.conduct_analysis(**params)
        leak_results = results['leak_results']
        for lr_idx, leak_result in enumerate(leak_results.values()):
            self.assertAlmostEqual(leak_result['discharge_rate'],
                                   params['mass_flow_rates'][lr_idx])

    def test_ft_override(self):
        params = copy.deepcopy(TEST_PARAMS)
        params['ft_overrides'] = [None, 1.1e-6, 1.1e-7, 1.1e-8, 1.1e-9]  # leaks/year
        results = analysis.conduct_analysis(**params)
        leak_results = results['leak_results']
        for lr_idx, leak_result in enumerate(leak_results.values()):
            if lr_idx != 0:  # first override not used above
                self.assertAlmostEqual(leak_result['frequency'],
                                       params['ft_overrides'][lr_idx])

    def test_conduct_analysis_regression(self):
        results = analysis.conduct_analysis(**TEST_PARAMS)
        pll = results['total_pll']
        # regression test value based on existing develop branch
        exp_risk_value = 3.494e-6
        self.assertAlmostEqual(pll, exp_risk_value, places=9)

    def test_zero_risk_for_zero_leak_frequency(self):
        nofreq_component_set = create_component_set(
            categories=['valve', 'instrument', 'joint', 'hose', 'pipe'],
            quantities=[5, 3, 35, 1, 20],
            frequencies=[
                [0, 0, 0, 0, 0],
                [0, 0, 0, 0, 0],
                [0, 0, 0, 0, 0],
                [0, 0, 0, 0, 0],
                [0, 0, 0, 0, 0]
            ]
        )
        zero_failure_set = DispenserFailureSet(
            num_vehicles=0,
            daily_fuelings=0,
            vehicle_days=0
        )
        params = copy.deepcopy(TEST_PARAMS)
        params['component_set'] = nofreq_component_set
        params['failure_set'] = zero_failure_set
        results = analysis.conduct_analysis(**params)
        pll = results['total_pll']
        self.assertEqual(pll, 0)

    def test_zero_risk_for_zero_components_zero_refuelings(self):
        zero_component_set = create_component_set(
            categories=['valve', 'instrument', 'joint', 'hose', 'pipe'],
            quantities=[0, 0, 0, 0, 0],
            species='H2'
        )
        zero_failure_set = DispenserFailureSet(
                num_vehicles=0,
                daily_fuelings=0,
                vehicle_days=0
        )
        params = copy.deepcopy(TEST_PARAMS)
        params['component_set'] = zero_component_set
        params['failure_set'] = zero_failure_set
        results = analysis.conduct_analysis(**params)
        pll = results['total_pll']
        self.assertEqual(pll, 0)

    def test_zero_risk_for_zero_occupants(self):
        params = copy.deepcopy(TEST_PARAMS)
        params['locations'] = []
        results = analysis.conduct_analysis(**params)
        pll = results['total_pll']
        self.assertEqual(pll, 0)

    def test_zero_risk_for_100pct_detection_isolation(self):
        params = copy.deepcopy(TEST_PARAMS)
        params['detection_credit'] = 1.0
        results = analysis.conduct_analysis(**params)
        pll = results['total_pll']
        self.assertEqual(pll, 0)

    def test_zero_risk_for_zero_ignition_probability(self):
        params = copy.deepcopy(TEST_PARAMS)
        params['ign_probs'] = {
            'flow_thresholds': [0.125, 6.25],
            'immed_ign_probs': [0, 0, 0],
            'delayed_ign_probs': [0, 0, 0],
            'pooling_ign_probs': [0, 0, 0]
        }
        results = analysis.conduct_analysis(**params)
        risk_value = results['total_pll']
        self.assertEqual(risk_value, 0)
        
    def test_occupant_hours_float_entry(self):
        # this will need to be adjusted if the default of 2000 hours/occupant
        # ever changes
        test_params = copy.deepcopy(TEST_PARAMS)
        test_params['occupant_hours'] = 2000
        default_results = analysis.conduct_analysis(**TEST_PARAMS)
        results2 = analysis.conduct_analysis(**test_params)
        self.assertEqual(default_results['air'], results2['air'])

    def test_occupant_hours_wrong_len(self):
        params = copy.deepcopy(TEST_PARAMS)
        params['occupant_hours'] = [2000, 2500]
        with self.assertRaises(ValueError) as error_msg:
            analysis.conduct_analysis(**params)

        exp_error_msg_section = (
            "Occupant hours were given for 2 occupant(s), but " +
            f"{len(params['locations'])} occupant locations were given")
        self.assertIn(
            exp_error_msg_section,
            str(error_msg.exception))
        
    def test_zero_overpressure(self):
        params = copy.deepcopy(TEST_PARAMS)
        params['ign_probs'] = {
            'flow_thresholds': [0.125, 6.25],
            'immed_ign_probs': [.5, .4, .1],
            'delayed_ign_probs': [0, 0, 0],
            'pooling_ign_probs': [0, 0, 0]
        }
        results = analysis.conduct_analysis(**params)
        all_thermal_consequences = []
        all_overp_consequences = []
        leak_results = results['leak_results']
        for leak_size_str in leak_results:
            for outcome in leak_results[leak_size_str]['outcomes']:
                outcome_dict = leak_results[leak_size_str]['outcomes'][outcome]
                if outcome == 'Jet Fire':
                    all_thermal_consequences.extend(outcome_dict['consequences'])
                if outcome == 'Explosion':
                    all_overp_consequences.extend(outcome_dict['consequences'])
        self.assertGreater(max(all_thermal_consequences), 0)
        for overp_consequence in all_overp_consequences:
            self.assertEqual(overp_consequence, 0)

    def test_zero_pooling(self):
        params = copy.deepcopy(TEST_PARAMS)
        params['ign_probs'] = {
            'flow_thresholds': [0.125, 6.25],
            'immed_ign_probs': [.5, .1, .1],
            'delayed_ign_probs': [.3, .2, .1],
            'pooling_ign_probs': [0, 0, 0]
        }
        results = analysis.conduct_analysis(**params)
        all_thermal_consequences = []
        all_overp_consequences = []
        leak_results = results['leak_results']
        for leak_size_str in leak_results:
            for outcome in leak_results[leak_size_str]['outcomes']:
                outcome_dict = leak_results[leak_size_str]['outcomes'][outcome]
                if outcome == 'Jet Fire':
                    all_thermal_consequences.extend(outcome_dict['consequences'])
                if outcome == 'Explosion':
                    all_overp_consequences.extend(outcome_dict['consequences'])
        self.assertGreater(max(all_thermal_consequences), 0)
        for overp_consequence in all_overp_consequences:
            self.assertEqual(overp_consequence, 0)

    def test_invalid_pooling_surface_spec(self):
        params = copy.deepcopy(TEST_PARAMS)
        params['ign_probs'] = {
            'flow_thresholds': [0.125, 6.25],
            'immed_ign_probs': [0, 0, 0],
            'delayed_ign_probs': [1, 1, 1],
            'pooling_ign_probs': [1, 1, 1]
        }

        with self.assertRaises(ValueError):
            analysis.conduct_analysis(**params)

    def test_invalid_pooling_delayed_prob(self):
        params = copy.deepcopy(TEST_PARAMS)
        params['ign_probs'] = {
            'flow_thresholds': [0.125, 6.25],
            'immed_ign_probs': [0.1, 0.2, 0.3],
            'delayed_ign_probs': [0, 0, 0],
            'pooling_ign_probs': [1, 1, 1]
        }

        with self.assertRaises(ValueError):
            analysis.conduct_analysis(**params)

    def test_pooling(self):
        params = copy.deepcopy(TEST_PARAMS)
        params['ign_probs'] = {
            'flow_thresholds': [0.125, 6.25],
            'immed_ign_probs': [0, 0, 0],
            'delayed_ign_probs': [0.1, 0.2, 0.3],
            'pooling_ign_probs': [0.5, 0.5, 0.5]
        }
        params['pool_surface_spec'] = Surface(thermal_conductivity=2.25, thermal_diffusivity=1e-6)
        results = analysis.conduct_analysis(**params)

        all_thermal_consequences = []
        all_overp_consequences = []
        all_pooling_consequences = []
        leak_results = results['leak_results']
        for leak_size_str in leak_results:
            for outcome in leak_results[leak_size_str]['outcomes']:
                outcome_dict = leak_results[leak_size_str]['outcomes'][outcome]
                if outcome == 'Jet Fire':
                    all_thermal_consequences.extend(outcome_dict['consequences'])
                if outcome == 'Explosion':
                    all_overp_consequences.extend(outcome_dict['consequences'])
                if outcome == 'Pool Explosion':
                    all_pooling_consequences.extend(outcome_dict['consequences'])

        self.assertGreater(results['total_pll'], 0)
        self.assertGreater(results['far'], 0)
        self.assertGreater(results['air'], 0)

        # Test that all consequence is 0 except for pooling
        for thermal_consequence in all_thermal_consequences:
            self.assertEqual(thermal_consequence, 0)
        for overp_consequence in all_overp_consequences:
            self.assertEqual(overp_consequence, 0)

        self.assertGreater(max(all_pooling_consequences), 0)