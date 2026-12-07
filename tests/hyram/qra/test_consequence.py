#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import unittest

from hyram.qra import consequence


VERBOSE = False


class TestThermalConsequence(unittest.TestCase):
    """
    Tests of calculation of thermal consequences (total fatality probabilities)
    """
    def setUp(self):
        self.consequence_params = {'thermal_probit_id': 'eise',  # Eisenberg thermal probit
                                   'exposure_time': 30}  # seconds

    def test_zero_consequence_for_zero_effect(self):
        qrad = 0  # W/m2
        calculated_consequence = consequence.thermal_consequence(end_state_effect=qrad,
                                                                 consequence_params=self.consequence_params)
        self.assertEqual(calculated_consequence, 0)

    def test_calc_thermal_consequences(self):
        qrad = 30000  # W/m2
        calculated_consequence = consequence.thermal_consequence(end_state_effect=qrad,
                                                                  consequence_params=self.consequence_params)
        hand_calc_consequence = 0.66091332
        self.assertAlmostEqual(calculated_consequence, hand_calc_consequence)


class TestOverpressureConsequence(unittest.TestCase):
    """
    Tests of calculation of overpressure consequences (total fatality probabilities)
    """
    def setUp(self):
        self.consequence_params = {'overp_probit_id': 'head'}  # TNO Heat Impact overpressure probit

    def test_zero_consequence_for_zero_effect(self):
        end_state_effect = (0, 0)
        calculated_consequence = consequence.overpressure_consequence(end_state_effect=end_state_effect,
                                                                      consequence_params=self.consequence_params)
        self.assertEqual(calculated_consequence, 0)

    def test_reject_bad_effects(self):
        bad_end_state_effect = 1000  # missing impulse values
        with self.assertRaises(TypeError):
            consequence.overpressure_consequence(end_state_effect=bad_end_state_effect,
                                                 consequence_params=self.consequence_params)

    def test_calc_overpressure_consequences(self):
        end_state_effect = (20000, 21000)  # Pa, Pa*s
        calculated_consequence = consequence.overpressure_consequence(end_state_effect=end_state_effect,
                                                                      consequence_params=self.consequence_params)
        hand_calc_consequence = 0.27253636
        self.assertAlmostEqual(calculated_consequence, hand_calc_consequence)


class TestCalcEventConsequence(unittest.TestCase):
    """
    Tests of calculation of consequences (total fatality probabilities)
    """
    def test_no_consequences_for_no_occupants(self):
        consequence_type = 'thermal'
        qrads = []  # W/m2
        consequence_params = {'thermal_probit_id': 'eise',  # Eisenberg thermal probit
                              'exposure_time': 30}  # seconds
        consequences = consequence.calc_event_consequence(consequence_type=consequence_type,
                                                          end_state_effects=qrads,
                                                          consequence_params=consequence_params,
                                                          verbose=VERBOSE)
        self.assertEqual(len(consequences), 0)

    def test_zero_consequences_for_none_effects(self):
        consequence_type = 'thermal'
        effects = [None, None, None]
        consequence_params = {'thermal_probit_id': 'eise',  # Eisenberg thermal probit
                              'exposure_time': 30}  # seconds
        consequences = consequence.calc_event_consequence(consequence_type=consequence_type,
                                                          end_state_effects=effects,
                                                          consequence_params=consequence_params,
                                                          verbose=VERBOSE)
        for c in consequences:
            self.assertEqual(c, 0)

    def test_calc_none_consequence_type(self):
        consequence_type = None
        effects = [1, 2, 3]
        consequence_params = {}
        consequences = consequence.calc_event_consequence(consequence_type=consequence_type,
                                                          end_state_effects=effects,
                                                          consequence_params=consequence_params,
                                                          verbose=VERBOSE)
        for c in consequences:
            self.assertEqual(c, 0)

    def test_calc_thermal_fatality_probabilities(self):
        consequence_type = 'thermal'
        qrads = [20000, 30000, 40000, 50000]  # W/m2
        consequence_params = {'thermal_probit_id': 'eise',  # Eisenberg thermal probit
                              'exposure_time': 30}  # seconds
        calculated_consequences = consequence.calc_event_consequence(consequence_type=consequence_type,
                                                                     end_state_effects=qrads,
                                                                     consequence_params=consequence_params,
                                                                     verbose=VERBOSE)
        hand_calc_consequences = [0.16626498, 0.66091332, 0.91877996, 0.98455843]
        for calc, hand in zip(calculated_consequences, hand_calc_consequences):
            self.assertAlmostEqual(calc, hand)

    def test_calc_overpressure_fatality_probabilities(self):
        consequence_type = 'overp'
        effects = [(10000, 11000),
                   (20000, 21000),
                   (30000, 31000)]  # Pa, Pa*s
        consequence_params = {'overp_probit_id': 'head'}  # TNO Heat Impact overpressure probit
        calculated_consequences = consequence.calc_event_consequence(consequence_type=consequence_type,
                                                                     end_state_effects=effects,
                                                                     consequence_params=consequence_params,
                                                                     verbose=VERBOSE)
        hand_calc_consequences = [0.00000000, 0.27253637, 0.99999999]
        for calc, hand in zip(calculated_consequences, hand_calc_consequences):
            self.assertAlmostEqual(calc, hand)
