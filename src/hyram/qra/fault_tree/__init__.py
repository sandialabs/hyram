#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

def get_total_leak_frequency_at_size(random_leak_frequency_set,
                                     failure_set,
                                     leak_size):
    """
    Returns the total leak frequency, including 100% leaks from dispenser
    failures, for the given set of components and dispenser failures.
    """
    total_random_leak_freq = sum(random_leak_frequency_set.values())
    if (leak_size == 100) and (failure_set is not None):
        other_leak_freqs = failure_set.freq_failure
    else:
        other_leak_freqs = 0
    return total_random_leak_freq + other_leak_freqs
