#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.
from copy import deepcopy
from typing import Optional, Union

from ..analysis import conduct_analysis
from ..fault_tree.component import Component, valid_component_categories
from ..fault_tree.dispenser_failure import DispenserFailureSet
from ..ignition_probs import valid_ign_probs_vars

from . import distributions
from .distributions import UQInput, UQMultiInput
from .parallel_evaluations import parallel_function_evaluations
from . import sampling
from .sampling import get_inputs_per_sample, create_study
from .input_checks import check_uncertain_parameter, leak_size_list_vars
from .defaults import default_dispenser_failure_parameters, create_default_component_parameters


def set_dispenser_failures(dispenser_failure_samples:dict):
    """Interprets the returns from a sampling analysis into a
     `DispenserFailureSet` object used for the QRA.

    Parameters
    ----------
    dispenser_failure_samples : dict
        Sampled values of the dispenser failures

    Returns
    -------
    DispenserFailureSet
        Updated dispenser failure set with sampled parameter failure
        probability values

    """
    dispenser_failure_args = {
        k: v[0] for k, v in dispenser_failure_samples.items()}
    num_vehicles = dispenser_failure_args.pop('num_vehicles')
    daily_fuelings = dispenser_failure_args.pop('daily_fuelings')
    vehicle_days = dispenser_failure_args.pop('vehicle_days')
    return DispenserFailureSet(
        num_vehicles=num_vehicles,
        daily_fuelings=daily_fuelings,
        vehicle_days=vehicle_days,
        failures=dispenser_failure_args)


def set_component(component_name:str,
                  leak_freq_sample:dict):
    """Interprets the returns from the sampling analysis into a
    component included in the QRA `component_set`.

    Parameters
    ----------
    component_name : str
        The name of the component type.

    leak_freq_sample : dict
        Sampled values of the leak frequencies for the given component.
        Each key corresponds to a valid leak size, and
        each value corresponds to the leak frequency at that size.

    Returns
    -------
    component : Component
        A Component object specifying the
        component category, quantity, and leak frequencies
        at each leak size.
    """
    sorted_leak_freqs = dict(sorted(leak_freq_sample.items()))
     # checks for quantity/freqs matching is upstream of here,
     # so just take length of first leak size
    return Component(
        name=component_name,
        quantity=len(sorted_leak_freqs[0.01]),
        leak_freqs=list(sorted_leak_freqs.values()))


def set_locations(location_samples:dict):
    """Interprets the returns from a sampling analysis into a list of
     locations to be used for the QRA.

    Parameters
    ----------
    location_samples : dict
        Sampled xyz values of the occupant locations

    Returns
    -------
    locations : list
        List of tuples indicating the xyz locations of all occupants
    """
    return list(zip(location_samples['x'],
                    location_samples['y'],
                    location_samples['z']))


def set_list_inputs(list_sample_values:dict):
    """Interprets the returns from a sampling analysis into a sorted 1D list
    to be used for the QRA.

    Parameters
    ----------
    list_sample_values : dict
        Sampled values of the given list input

    Returns
    -------
    input_list : list
        List of the samples sorted by leak size
    """
    sorted_values = dict(sorted(list_sample_values.items()))
    input_list = list(sorted_values.values())
    input_list_1d = [el for els in input_list for el in els] # flattens list
    return input_list_1d


def substitute_defaults(
        defaults:UQMultiInput,
        substitutions:UQMultiInput):
    """Overwrites the dictionary values for keys given in
    `substitutions`.
    """
    output = deepcopy(defaults)
    default_names = [inp.name for inp in defaults.inputs]
    output.quantity = substitutions.quantity
    for sub in substitutions.inputs:
        sub_idx = [i for i in range(len(default_names))
                   if default_names[i] == sub.name]
        if len(sub_idx):
            # sub_idx will always be length 0 or 1, so the [0]
            # indexing is just to remove the list
            output.inputs[sub_idx[0]] = sub
        else:
            output.inputs.append(sub)
    return output


def generate_component_parameters(
        substitutions:list[UQInput],
        species:Union[str, dict],
        saturated_phase:Optional[Union[str, None]]=None):
    component_parameters = []
    default_components = create_default_component_parameters(
            species, saturated_phase)
    for sub_component in substitutions:
        default_component = [
            comp for comp in default_components
            if comp.name == sub_component.name][0]
        component_parameters.append(
            substitute_defaults(default_component, sub_component))
    return component_parameters


def generate_dispenser_failure_parameters(
        substitutions:list[UQInput]):
    """Creates a dispenser failure set based on default parameters
    with the user-provided parameters substituted where appropriate.
    """
    return substitute_defaults(
        default_dispenser_failure_parameters, substitutions)


def conduct_uq_analysis(
        sampled_variables:dict,
        static_parameters:dict):
    """Takes a single set of uncertainty samples, maps the uncertain
     parameters to the QRA framework, and conducts the QRA.

    Parameters
    ----------
    sampled_variables : dict
        QRA analysis parameters that were sampled in the uncertainty study.
        Each key should match either an input argument to
        `hyram.qra.analysis.conduct_analysis` or a valid
        component types included in `hyram.qra.fault_tree.component`.

    static_parameters : dict
        Contains QRA analysis parameters not varied by sampling analysis

    Returns
    -------
    results : dict
        QRA analysis results
    """
    qra_inputs = deepcopy(static_parameters)
    # Components are handled one-by-one in the UQ, so create an empty list
    if 'component_set' not in static_parameters:
        qra_inputs['component_set'] = []
    if 'ign_probs' not in static_parameters:
        qra_inputs['ign_probs'] = {}
    for name, sampled_values in sampled_variables.items():
        # Parse inputs
        if name in valid_component_categories:
            qra_inputs['component_set'].append(
                set_component(name, sampled_values))
        elif name == 'failure_set':
            qra_inputs['failure_set'] = set_dispenser_failures(
                sampled_values)
        elif name == 'locations':
            qra_inputs['locations'] = (set_locations(sampled_values))
        elif name in valid_ign_probs_vars:
            qra_inputs['ign_probs'][name] = set_list_inputs(
                sampled_values)
        elif name in leak_size_list_vars:
            qra_inputs[name] = set_list_inputs(sampled_values)
        elif name == 'occupant_hours':
            qra_inputs['occupant_hours'] = set_list_inputs(sampled_values)
        else:
            qra_inputs[name] = sampled_values

    # Run QRA analysis
    results = conduct_analysis(**qra_inputs)
    return results


def evaluate_qra_uq(species:Union[str, dict],
                    study_type:str,
                    num_samples:int,
                    uncertain_parameters:list[UQInput],
                    static_parameters:dict,
                    saturated_phase:Optional[Union[str, None]]=None,
                    include_defaults:Optional[bool]=True,
                    num_cpus:Optional[int]=None,
                    random_seed:Optional[Union[int, None]]=None,
                    optimization_method:Optional[Union[str, None]]=None):
    """
    Evaluates ensemble of parameter samples in QRA analysis.

    Uncertain (probabilistic) inputs should be passed under
    `uncertain_parameters` as a list of `ConstantInput`, `UncertainInput`,
    and/or `UQMultiInput` objects. See `hyram.qra.uq.distributions` for
    details on the syntax for each of these classes.

    See 'test_qra_uq_complex_params' to see examples of uncertain parameters
    for components (leak frequencies), dispenser failures, occupant locations,
    and ignition probabilities uncertain input.

    Parameters
    ----------
    species : str or dict
        Fuel species to be used, which is a string for a pure fuel
        (e.g., 'hydrogen' or 'h2') or a dictionary for a mixture
        (e.g., {'h2': 0.1, 'ch4': 0.9})

    study_type : str
        Type of sampling analysis study to perform.
        Valid options are random sampling (`'random'`) or Latin hypercube
        sampling (`'lhs'`).

    num_samples : int
        Number of samples to include in the study

    uncertain_parameters : [UQInput]
        All QRA analysis uncertainty parameters varied by sampling analysis.
        Each parameter in the list should be defined as a
        `ConstantInput`, `UncertainInput`, or `UQMultiInput` object.

    static_parameters : dict
        All QRA analysis parameters not varied by sampling analysis.

    saturated_phase : str or None, optional
        State of the fuel. If `None`, gaseous fuel is assumed.
        Default is `None`.

    include_defaults : bool, optional
        If `True`, components not specified in `component_parameters` are
        set to their defaults for the given species. This argument is ignored
        if `species` is provided as a dictionary, as a fuel blend is assumed.
        Default is `True`.

    num_cpus : int or None, optional
        How many CPU cores to use in parallel for the UQ assessment.
        If `None`, the maximum number of available cores are used.
        Default is `None`.

    random_seed : int or None, optional
        A seed number used to create a random number generator state to
        allow for reproducible results. If `None`, the state itself will
        be random. Default is `None`.

    optimization_method : str or None, optional
        The optimization scheme used to improve the quality after sampling.
        Valid strings are 'random-cd' or 'lloyd'.
        See documentation for `scipy.stats.qmc.LatinHypercube`
        for more details.

    Returns
    -------
    results_list : list
        Result dictionaries for every parameter sample

    uq_samples : dict
        Sampled values of all uncertain parameters
    """
    # Input validation
    if len(uncertain_parameters) == 0:
        raise ValueError("Missing Probabilistic Parameters")

    # Set default leak frequency values, if applicable
    if include_defaults:
        included_component_parameters = [
            param for param in uncertain_parameters
            if param.name.lower() in valid_component_categories]
        non_component_parameters = [
            param for param in uncertain_parameters
            if param.name.lower() not in valid_component_categories]
        all_component_parameters = generate_component_parameters(
            included_component_parameters, species, saturated_phase)
        uncertain_parameters = (non_component_parameters
                              + all_component_parameters)

    # Apply the rest of the required dispenser failures if not specified
    fs_idx = [idx for idx, param in enumerate(uncertain_parameters)
              if param.name == 'failure_set']
    if len(fs_idx):
        uncertain_parameters[fs_idx[0]] = generate_dispenser_failure_parameters(
            deepcopy(uncertain_parameters[fs_idx[0]]))

    # Check format of uncertain parameters
    for parameter in uncertain_parameters:
        check_uncertain_parameter(parameter, static_parameters)

    # Set up the study and generate samples
    study = create_study(
        study_type=study_type,
        num_samples=num_samples,
        variables=uncertain_parameters,
        random_seed=random_seed,
        optimization_method=optimization_method)
    inputs_per_sample = get_inputs_per_sample(study)

    # Run parallel analyses
    results = \
        parallel_function_evaluations(
            input_function=conduct_uq_analysis,
            input_dictionary_list=inputs_per_sample,
            num_cpus=num_cpus,
            additional_inputs={'static_parameters': static_parameters})

    return results, study.samples
