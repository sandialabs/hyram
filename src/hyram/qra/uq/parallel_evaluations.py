#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import multiprocessing as mp
import functools
from typing import Callable, Optional
import warnings


def parallel_function_evaluations(input_function:Callable,
                                  input_dictionary_list:list,
                                  num_cpus:Optional[int]=None,
                                  additional_inputs:Optional[dict]=None
                                  ) -> list:
    """
    Takes a function with a dictionary input and executes in parallel fashion using
    the multiprocessing library.

    Parameters
    ----------
    input_function : Callable
        Function to evaluate
    input_dictionary_list : list
        All input parameters
    num_cpus : int, optional
        Number of threads to use, defaults to CPU count
    additional_input : dict, optional
        Additional arguments to pass to function as kwargs
    """
    max_cpus = mp.cpu_count()
    if num_cpus == None:
        num_cpus = max_cpus
    elif num_cpus > max_cpus:
        warnings.warn('num_cpus exceeds number of available CPUs on '+
                      'this system. Setting to maximum number of ' +
                     f'available CPUs ({max_cpus}).')
        num_cpus = max_cpus

    if additional_inputs == None:
        additional_inputs = {}

    pool_size = min(num_cpus, len(input_dictionary_list))
    f_partial = functools.partial(input_function, **additional_inputs)

    with mp.Pool(pool_size) as pool:
        results = pool.map(f_partial, input_dictionary_list)
    
    return results
