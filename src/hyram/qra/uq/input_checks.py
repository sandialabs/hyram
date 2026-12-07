#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

from ..analysis import conduct_analysis
from ..defaults import default_leak_sizes
from ..fault_tree.component import valid_component_categories
from ..ignition_probs import valid_ign_probs_vars
from .distributions import UQMultiInput
from .defaults import default_dispenser_failure_names


leak_size_list_vars = ['ft_overrides', 'mass_flow_rates']

unsamplable_qra_vars = [
    'rel_species',
    'rel_phase', 
    'component_set', 
    'overp_method',
    'thermal_probit_id',
    'overp_probit_id',
    'nozzle_model',
    'verbose'
]
qra_vars = list(conduct_analysis.__code__.co_varnames)
uq_vars = (qra_vars
         + valid_component_categories
         + valid_ign_probs_vars)
# Contains all valid UQ Analysis variable names
SAMPLABLE_VARS = [name for name in uq_vars
                  if name not in unsamplable_qra_vars]


def check_leak_freq_parameter(parameter):
    """Check that a component leak frequency parameter is in the
    expected format for uncertainty quantification handling
    """
    if parameter.name not in valid_component_categories:
            raise ValueError(
                f"Component parameter name '{parameter.name}' invalid. " +
                f"Must be one of: {valid_component_categories}")
    if len(parameter.inputs) != len(default_leak_sizes):
        raise ValueError("Leak frequencies must be specified for " +
                        f"all {len(default_leak_sizes)} leak " +
                        f"sizes ({len(parameter.inputs)} given).")
    for input in parameter.inputs:
        if input.name not in default_leak_sizes:
            raise ValueError(
                f"Leak size '{input.name}' invalid. " +
                f"Valid sizes are: {default_leak_sizes}")    


def check_dispenser_failure_parameter(parameter:UQMultiInput):
    """Check that a dispenser failure parameter ais in the expected
    format for uncertainty quantification handling
    """
    if not isinstance(parameter, UQMultiInput):
        raise TypeError(
            'Dispenser failure set UQ parameters must be provided as ' +
            'a UQMultiInput object')
    for failure in parameter.inputs:
        if failure.name not in default_dispenser_failure_names:
            raise ValueError(
                f"Failure name '{failure.name}' invalid. " +
                f"Valid names are: {default_dispenser_failure_names}")


def check_occupant_location_parameter(parameter:UQMultiInput):
    """Check that an occupant location parameter is in the expected
    format for uncertainty quantification handling
    """
    default_dir_names = ['x', 'y', 'z']
    if len(parameter.inputs) != len(default_dir_names):
        raise ValueError(
            "Each occupant group location must be " +
            "specified for the x, y, and z directions.")
    for dir in parameter.inputs:
        if dir.name not in default_dir_names:
            raise ValueError(
                f"Location name '{dir.name}' invalid. " +
                f"Valid names are: {default_dir_names}")


def check_ign_probs_parameter(parameter:UQMultiInput):
    """Check that a parameters related to ignition probabilities
    is in the expected format for uncertainty quantification handling
    """
    if parameter.name not in valid_ign_probs_vars:
        raise ValueError(
            f"Ignition probability name '{parameter.name}' " +
            f"invalid. Valid names are: {valid_ign_probs_vars}")
    if parameter.name in ['immed_ign_probs', 'delayed_ign_probs']:
        if len(parameter.inputs) < 2:
            raise IndexError(
                f"Ignition probability variable '{parameter.name}' " +
                 'must contain a minimum of two entries')
    for input in parameter.inputs:
        if not isinstance(input.name, int):
            raise TypeError(
               f"Ignition probability input name '{input.name}' " +
                'invalid. Input names for ignition probabilities ' +
                'must be integers in order to discern order.')


def check_leak_size_input_parameter(parameter:UQMultiInput):
    """Check that all parameters related to the specific input related to
    leak size are in the expected format for
    uncertainty quantification handling
    """
    if parameter.name in ['ft_overrides', 'mass_flow_rates']:
        if parameter.name == 'ft_overrides':
            name_repr = 'Fault tree overrides'
        elif parameter.name == 'mass_flow_rates':
            name_repr = 'Mass flow rates'
        if len(parameter.inputs) != len(default_leak_sizes):
            raise ValueError(f"{name_repr} must be specified for " +
                            f"all {len(default_leak_sizes)} leak " +
                            f"sizes ({len(parameter.inputs)} given).")
        for input in parameter.inputs:
            if input.name not in default_leak_sizes:
                raise ValueError(
                    f"Leak size '{input.name}' invalid. " +
                    f"Valid sizes are: {default_leak_sizes}")
            

def check_uncertain_parameter(
        uncertain_parameter:UQMultiInput,
        static_parameters:dict):
    """Check that the given uncertain parameter is in the expected
    format for uncertainy quantification handling
    """
    if uncertain_parameter.name not in SAMPLABLE_VARS:
        raise ValueError(
            f"Uncertain input '{uncertain_parameter.name}' is not a valid " +
             "uncertain parameter.")
    if uncertain_parameter.name in static_parameters.keys():
        raise ValueError(
            f"Parameter '{uncertain_parameter.name}' passed as both " +
             "static and probabilistic")
    if uncertain_parameter.name in valid_component_categories:
        check_leak_freq_parameter(uncertain_parameter)
    elif uncertain_parameter.name=='failure_set':
        check_dispenser_failure_parameter(uncertain_parameter)
    elif uncertain_parameter.name.startswith('locations'):
        check_occupant_location_parameter(uncertain_parameter)   
    elif uncertain_parameter.name in valid_ign_probs_vars:
        check_ign_probs_parameter(uncertain_parameter)
    elif uncertain_parameter.name in leak_size_list_vars:
        check_leak_size_input_parameter(uncertain_parameter)
