#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import unittest

from hyram.qra.fault_tree import dispenser_failure

class DispenserFailureTestCase(unittest.TestCase):
    """
    Evaluate creation of DispenserFailureSet objects
    """
    def setUp(self):
        self.num_vehicles = 3
        self.daily_fuelings = 2
        self.vehicle_days = 10
        self.prob_noz_popoff = 1e-8
        self.prob_noz_ftc = 2e-3
        self.prob_mvalve_ftc = 1e-3
        self.prob_svalve_ftc = 2e-3
        self.prob_svalve_ccf = 1e-4
        self.prob_prvalve_fto = 1e-7
        self.prob_coupl_ftc = 1e-4
        self.prob_overp = 1e-5
        self.prob_driveoff = 5e-5
        self.failures = {
            'Nozzle, pop-off': self.prob_noz_popoff,
            'Nozzle, failure to close': self.prob_noz_ftc,
            'Manual valve, failure to close': self.prob_mvalve_ftc,
            'Solenoid valves, failure to close': self.prob_svalve_ftc,
            'Solenoid valves, common-cause failure': self.prob_svalve_ccf,
            'Pressure-relief valve, failure to open': self.prob_prvalve_fto,
            'Breakaway coupling, failure to close': self.prob_coupl_ftc,
            'Accident, overpressure during fueling': self.prob_overp,
            'Accident, driveoff': self.prob_driveoff
        }

    def test_dispenserfailureset_creation(self):
        test_cfs = dispenser_failure.DispenserFailureSet(
            num_vehicles=self.num_vehicles,
            daily_fuelings=self.daily_fuelings,
            vehicle_days=self.vehicle_days,
            failures=self.failures)
        self.assertEqual(test_cfs.failures, self.failures)
        self.assertTrue(hasattr(test_cfs, 'freq_failure'))

    def test_dispenserfailureset_freq_failure(self):
        test_cfs = dispenser_failure.DispenserFailureSet(
            num_vehicles=self.num_vehicles,
            daily_fuelings=self.daily_fuelings,
            vehicle_days=self.vehicle_days,
            failures=self.failures)
        # regression test value based on existing develop branch
        exp_freq_failure = 3.120610200048e-07
        self.assertAlmostEqual(test_cfs.freq_failure, exp_freq_failure)

    def test_dispenserfailureset_to_dict(self):
        test_cfs = dispenser_failure.DispenserFailureSet(
            num_vehicles=self.num_vehicles,
            daily_fuelings=self.daily_fuelings,
            vehicle_days=self.vehicle_days,
            failures=self.failures)
        exp_keys = ['num_vehicles', 'daily_fuelings', 'vehicle_days', 'num_fuelings',
                    'prob_nozzle_release', 'prob_mvalve_ftc',
                    'prob_svalves_ftc', 'prob_driveoff', 'prob_overp_rupture',
                    'prob_accidents', 'prob_shutdown_fail', 'prob_failure',
                    'freq_overp_rupture', 'freq_driveoff', 'freq_nozzle_release',
                    'freq_mvalve_ftc', 'freq_svalves_ftc',
                    'freq_accidents', 'freq_shutdown_fail', 'freq_failure']
        self.assertEqual(list(test_cfs.to_dict().keys()), exp_keys)

    def test_dispenserfailureset_str(self):
        test_cfs = dispenser_failure.DispenserFailureSet(
            num_vehicles=self.num_vehicles,
            daily_fuelings=self.daily_fuelings,
            vehicle_days=self.vehicle_days,
            failures=self.failures)
        exp_str = 'Dispenser Failure Set: 3.12061e-07/yr'
        self.assertEqual(str(test_cfs), exp_str)

    def test_dispenserfailureset_repr(self):
        test_cfs = dispenser_failure.DispenserFailureSet(
            num_vehicles=self.num_vehicles,
            daily_fuelings=self.daily_fuelings,
            vehicle_days=self.vehicle_days,
            failures=self.failures)
        exp_repr = (
            'Dispenser Failure Set - ' + 
            'num_vehicles | 3 - ' + 
            'daily_fuelings | 2 - ' + 
            'vehicle_days | 10 - ' + 
            'Nozzle, pop-off | 1e-06% - ' + 
            'Nozzle, failure to close | 0.2% - ' + 
            'Manual valve, failure to close | 0.1% - ' + 
            'Solenoid valves, failure to close | 0.2% - ' + 
            'Solenoid valves, common-cause failure | 0.01% - ' + 
            'Pressure-relief valve, failure to open | 1e-05% - ' + 
            'Breakaway coupling, failure to close | 0.01% - ' + 
            'Accident, overpressure during fueling | 0.001% - ' + 
            'Accident, driveoff | 0.005% - ' + 
            'Failure freq: 3.12e-07/yr'
        )
        self.assertEqual(repr(test_cfs), exp_repr)

    def test_reject_missing_failures(self):
        missing_failures = {
            'Nozzle, pop-off': self.prob_noz_popoff,
            # all other failures are missing
        }
        with self.assertRaises(KeyError):
            dispenser_failure.DispenserFailureSet(failures=missing_failures)

    def test_reject_bad_failure(self):
        bad_failures = {
            'Nozzle, Pop-off': self.prob_noz_popoff,  # bad capitilization
            'Nozzle, failure to close': self.prob_noz_ftc,
            'Manual valve, failure to close': self.prob_mvalve_ftc,
            'Solenoid valves, failure to close': self.prob_svalve_ftc,
            'Solenoid valves, common-cause failure': self.prob_svalve_ccf,
            'Pressure-relief valve, failure to open': self.prob_prvalve_fto,
            'Breakaway coupling, failure to close': self.prob_coupl_ftc,
            'Accident, overpressure during fueling': self.prob_overp,
            'Accident, driveoff': self.prob_driveoff
        }
        with self.assertRaises(KeyError):
            dispenser_failure.DispenserFailureSet(failures=bad_failures)

    def test_reject_bad_failure_prob(self):
        bad_failures = {
            'Nozzle, pop-off': -0.2,  # negative probability
            'Nozzle, failure to close': self.prob_noz_ftc,
            'Manual valve, failure to close': self.prob_mvalve_ftc,
            'Solenoid valves, failure to close': self.prob_svalve_ftc,
            'Solenoid valves, common-cause failure': self.prob_svalve_ccf,
            'Pressure-relief valve, failure to open': self.prob_prvalve_fto,
            'Breakaway coupling, failure to close': self.prob_coupl_ftc,
            'Accident, overpressure during fueling': self.prob_overp,
            'Accident, driveoff': self.prob_driveoff
        }
        with self.assertRaises(ValueError):
            dispenser_failure.DispenserFailureSet(failures=bad_failures)
