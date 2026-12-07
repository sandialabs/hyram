#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

from typing import Optional

from ..fault_tree.dispenser_failure import DispenserFailureSet
from . import component_leak_frequencies


default_leak_sizes = [0.01, 0.10, 1, 10, 100]

default_occupant_hours = 2000  # hours per year


default_failure_set = DispenserFailureSet(
    num_vehicles=20,
    daily_fuelings=2,
    vehicle_days=250,
    failures={
        'Nozzle, pop-off': 8.191135225813216e-07,
        'Nozzle, failure to close': 0.002,
        'Manual valve, failure to close': 0.001,
        'Solenoid valves, failure to close': 0.002,
        'Solenoid valves, common-cause failure': 0.000127659574468085,
        'Pressure-relief valve, failure to open': 8.001057112661898e-06,
        'Breakaway coupling, failure to close': 9.937394415184339e-05,
        'Accident, overpressure during fueling': 1.1279661481245145e-05,
        'Accident, driveoff': 5.160415192262326e-05
    }
)


def get_default_ignition_probs(species):
    """
    Returns the default ignition probabilites
    based on whether or not the species in question contains hydrogen

    Input
    -----
    species : str or dict
        Species in question,
        which is a string for a pure fuel
        (e.g., 'hydrogen' or 'h2')
        or a dictionary for a mixture
        (e.g., {'h2': 0.1, 'ch4': 0.9})

    Output
    ------
    ignition_probs : dict
        Dictonary with default ignition probabilities
        for both immediate and delayed ignition
        based on mass flow rate thresholds.
        The dictionary will be of the form:
        {'flow_thresholds': flow_thresholds,
        'immed_ign_probs': immed_ign_probs,
        'delayed_ign_probs': delayed_ign_probs}
    """
    h2_strs = ['h2', 'hydrogen']
    if isinstance(species, str):
        species_contains_h2 = any([h2_str in species.lower() for h2_str in h2_strs])
    elif isinstance(species, dict):
        mix_species = [specie.lower() for specie in species]
        species_contains_h2 = any([h2_str in mix_species for h2_str in h2_strs])
    else:
        raise TypeError(f'species input must be str or dict ({type(species)})')

    if species_contains_h2:
        flow_thresholds = [0.125, 6.25]  # kg/s
        immed_ign_probs = [0.008, 0.053, 0.23]
        delayed_ign_probs = [0.004, 0.027, 0.12]
    else:  # generic ignition probabilities
        flow_thresholds = [1, 50]  # kg/s
        immed_ign_probs = [0.007, 0.047, 0.2]
        delayed_ign_probs = [0.003, 0.023, 0.1]

    pooling_ign_probs = [0, 0, 0]

    ignition_probs = {
        'flow_thresholds': flow_thresholds,
        'immed_ign_probs': immed_ign_probs,
        'delayed_ign_probs': delayed_ign_probs,
        'pooling_ign_probs': pooling_ign_probs
    }
    return ignition_probs


def get_default_leak_frequencies(
        species:str,
        saturated_phase:Optional[str]=None):
    """
    Gets the default leak frequencies based on specie and phase.

    Parameters
    ----------
    species : str
        Species in question. Default frequencies are only provided
        for pure fuel compositions (i.e. no blends).

    saturated_phase : str or None, optional
        State of the fuel. If `None`, gaseous fuel is assumed.
        Saturated phases may be specified by either `'gas'` or `'liquid'`
        Default is `None`.

    Returns
    -------
    default_freqs : dict
        Default frequencies for each leak size sorted by component category
    """
    if isinstance(species, dict):
        raise TypeError('Default leak frequencies are only provided for ' +
                        'pure fuel compositions (no blends)')

    species = species.lower()

    if species in ['h2', 'hydrogen']:
        if saturated_phase in ['gas', 'liquid']:
            default_freqs = component_leak_frequencies.h2_liq_leak_freqs
        else:
            default_freqs = component_leak_frequencies.h2_gas_leak_freqs
    elif species in ['ch4', 'methane']:
        if saturated_phase in ['gas', 'liquid']:
            default_freqs = component_leak_frequencies.ch4_liq_leak_freqs
        else:
            default_freqs = component_leak_frequencies.ch4_gas_leak_freqs
    elif species in ['c3h8', 'propane']:
        if saturated_phase in ['gas', 'liquid']:
            default_freqs = component_leak_frequencies.c3h8_liq_leak_freqs
        else:
            default_freqs = component_leak_frequencies.c3h8_gas_leak_freqs
    else:
        raise ValueError('Species not recognized. Valid entires are ' +
                         "'hydrogen', 'h2', 'methane', 'ch4, 'propane', or 'c3h8.")
    return default_freqs
