"""
Copyright 2015-2024 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the GNU General Public License along with HyRAM+.
If not, see https://www.gnu.org/licenses/.
"""
import unittest

from hyram.qra import fault_tree


VERBOSE = False
OUTPUT_DIR = 'out'


class GetTotalLeakFreqAtSizeTestCase(unittest.TestCase):
    """
    Test `get_total_leak_frequency_at_size` function
    """
    def setUp(self):
        self.random_leak_frequency_set = {
            'valve': 0.01,
            'hose': 0.02,
            'pipe': 0.03
        }

    def test_get_total_leak_frequency_at_size_non100(self):
        failure_set = fault_tree.dispenser_failure.DispenserFailureSet()
        leak_size = 10
        test_leak_freq = fault_tree.get_total_leak_frequency_at_size(
            self.random_leak_frequency_set,
            failure_set,
            leak_size
        )
        self.assertEqual(test_leak_freq, 0.06)

    def test_get_total_leak_frequency_at_size_100_wo_fs(self):
        failure_set = None
        leak_size = 100
        test_leak_freq = fault_tree.get_total_leak_frequency_at_size(
            self.random_leak_frequency_set,
            failure_set,
            leak_size
        )
        self.assertEqual(test_leak_freq, 0.06)

    def test_get_total_leak_frequency_at_size_100_w_fs(self):
        failure_set = fault_tree.dispenser_failure.DispenserFailureSet()
        leak_size = 100
        test_leak_freq = fault_tree.get_total_leak_frequency_at_size(
            self.random_leak_frequency_set,
            failure_set,
            leak_size
        )
        exp_leak_freq = 0.06 + failure_set.freq_failure
        self.assertEqual(test_leak_freq, exp_leak_freq)
