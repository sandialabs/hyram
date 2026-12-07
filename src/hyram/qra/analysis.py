#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import numpy as np

from . import consequence, defaults, effects, event_tree, ignition_probs
from . import pipe_size, risk_metrics
from .fault_tree import get_total_leak_frequency_at_size
from .fault_tree.component import (
    create_default_component_set, get_leak_frequencies_at_size_for_set)
from .fault_tree.dispenser_failure import DispenserFailureSet
from ..phys import Fluid, Orifice, DevelopingFlow, Combustion


def conduct_analysis(pipe_inner_diam,
                     amb_temp, amb_pres,
                     rel_temp, rel_pres, rel_species,
                     locations,
                     rel_phase=None,
                     component_set=None,
                     failure_set=None,
                     occupant_hours=None,
                     ft_overrides=None,
                     ign_probs=None,
                     discharge_coeff=1,
                     mass_flow_rates=None,
                     detection_credit=0.9,
                     overp_method='bst',
                     tnt_factor=0.03,
                     bst_flame_speed=0.35,
                     thermal_probit_id='eise', exposure_time=30, overp_probit_id='head',
                     nozzle_model='yuce',
                     rel_angle=0, rel_humid=0.89,
                     pool_surface_spec=None,
                     verbose=False):
    """
    Quantitative risk assessment including scenario calculations and harm modeling

    Parameters
    ----------
    pipe_inner_diam : float
        [m] Inner diameter of system pipe

    amb_temp : float
        [K] Ambient temperature

    amb_pres : float
        [Pa] Ambient pressure (absolute)

    rel_temp : float
        [K] Fluid temperature

    rel_pres : float
        [Pa] Fluid pressure (absolute)

    rel_species : string or dict
        Release fluid species (e.g., 'h2', 'ch4') or dict of species and concentrations

    locations : list of lists
        List of Cartesian coordinates in the form [x, y, z] for each location

    rel_phase : {'gas', 'liquid', None}
        Fluid phase; "gas" is saturated vapor, "liquid" is saturated liquid.
        For fluid phase of `None`, the fluid temperature (`rel_temp`)
        and pressure (`rel_pres`) must be specified.
        Default is `None`.
        Note: None corresponds to default 'Fluid' in GUI.

    component_set : [Component] or None
        List of components (e.g. compressors). If `None`, the default component
        set for the given state is used. Default is `None`.

    failure_set : DispenserFailureSet or None
        Object representing dispenser failure properties
        and parameters. If `None`, the default failure set is used.
        Default is `None`.

    occupant_hours : float or [floats] or None
        List of hours present for each occupant.
        If a float, it is assumed that each occupant is present for
        the entered number of hours.
        If a list, the length of the list should be equal to length of
        locations inputs.
        If `None`, the default of 2000 hours per occupant is used.
        Default is `None`.

    ft_overrides : [floats] or None
        Intended as a way to override the fault tree calculations.
        If specified, should be list of annual leak frequencies [leaks/year],
        one for each of the different leak sizes.
        If None, then annual leak frequencies will be calculated
        using the implemented fault trees.
        Default is None.

    ign_probs : dict or None
        If None, then default values will be used.
        Otherwise, dictionary of ignition probaiblities with keys:

        - flow_thresholds: Sorted list of flow rates [kg/s] that separate the ignition probabilities.
        - immed_ign_probs: List of immediate ignition probabilities based on the mass flow rate thresholds.
        - delayed_ign_probs: List of delayed ignition probabilities based on the mass flow rate thresholds.
        - pooling_ign_probs: List of liquid pooling probabilities given delayed ignition based on the mass flow rate thresholds.

    discharge_coeff : float
        [-] Discharge coefficient to account for non-plug flow (always <=1, assumed to be 1 for plug flow)

    mass_flow_rates: [floats] or None
        Intended for use only for unchoked flow.
        If specified, should be list of mass flow rates [kg/s],
        one for each of the different leak sizes.
        If None, then mass flow rate will be calculated for choked flow.
        Default is None.

    detection_credit : float
        Probability of detecting flame/release, as fraction

    overp_method : {'tnt', 'bst', 'bauwens'}
        ID of unconfined overpressure model to use

    tnt_factor : float
        TNT mass equivalence factor for use with TNT unconfined overpressure model
        (unused if TNT overpressure model is not used).
        Default is 0.03 (3%).

    bst_flame_speed : float
        One of {0.2, 0.35, 0.7, 1.0, 1.4, 2.0, 3.0, 4.0, 5.2}.
        Mach flame speed for use with BST unconfined overpressure model
        (unused if BST overpressure model is not used).
        Default is 0.35.

    thermal_probit_id : {'eise', 'tsao', 'tno', 'lees'}
        ID of thermal probit model to use

    exposure_time : float
        [s] Duration of exposure to heat source

    overp_probit_id : {'leis', 'lhse', 'head', 'coll'}
        ID of overpressure probit model to use

    nozzle_model : {'yuce', 'ewan', 'birc', 'bir2', 'molk'}
        4-char key referencing notional nozzle model to use for high-pressure release

    rel_angle : float
        [rad] Leak release angle, 0 is horizontal, pi/2 is vertical

    rel_humid : float
        Relative humidity between 0.0 and 1.0

    pool_surface_spec : Surface
        Surface object specification for use with the pooling model.
        Must be provided if pooling probabilities are nonzero.

    verbose : bool
        If True, extra output will be printed (default False)

    Returns
    -------
    results : dict
        Compilation of analysis results containing:

            * air (float): Average Individual Risk is expected # of fatalities per exposed individual
            * far (float): Fatal Accident Rate is expected # of fatalities per 100 million exposed hours
            * total_pll (float): Potential Loss of Life is expected # of fatalities per system year
            * leak_results (list of dicts): 

        Each leak_results dictionary contains results specific to each leak size, specifically:

            * 'leak_size'
            * 'discharge_rate'
            * 'leak_diam'
            * 'component_leaks'
            * 'dispenser_failures'
            * 'frequency'
            * 'outcomes'

        The 'outcomes' key gives a list of dictionaries,
        each of which contains results specific to the outcome of that leak size, specifically:

            * 'outcome'
            * 'prob'
            * 'freq'
            * 'effects'
            * 'consequences'
            * 'pll'

        For the outcome-specific results, 'effects' are the physical effects for each location:

            * For 'Jet Fire' outcome, physical effect is heat flux in W/m2.
            * For 'Jet Explosion' and 'Pool Explosion' outcomes, physical effect is (overpressure, impulse) in Pa and Pa*s, respectively.
            * For the outcome-specific results, 'consequences' are the probability of fatality for each location.
    """
    if component_set is None:
        component_set = create_default_component_set(rel_species, rel_phase)

    if failure_set is None:
        failure_set = DispenserFailureSet()

    if overp_probit_id in ['head', 'coll'] and overp_method == 'bauwens':
        impulse_probit_error_msg = ('Overpressure method "Bauwens"'
                                    + ' does not produce impulse values,'
                                    + ' and so cannot be used with'
                                    + f' overpressure probit "{overp_probit_id}"')
        raise ValueError(impulse_probit_error_msg)
    
    if ign_probs is not None:
        for idx, pooling_prob in enumerate(ign_probs['pooling_ign_probs']):
            if pooling_prob != 0:
                if pool_surface_spec is None:
                    raise ValueError("Pooling calculation is enabled but surface is not specified. "
                                    + "Create a Surface object and pass it to this function as 'pool_surface_spec'.")
                if ign_probs['delayed_ign_probs'][idx] == 0:
                    raise ValueError("Pooling probability cannot be nonzero if delayed ignition probability is zero. ")

    params = locals()
    sorted_params = sorted(params)

    if verbose:
        print("=== BEGINNING ANALYSIS ===")
        print("Parameters:")
        for param_name in sorted_params:
            if param_name == 'component_set':
                print('component_set:')
                for comp in component_set:
                    print(comp)
            else:
                param_val = params[param_name]
                print(f'{param_name}: {str(param_val)}')
        print('')

    amb_fluid = Fluid(species='AIR', T=amb_temp, P=amb_pres)
    rel_fluid = Fluid(species=rel_species, T=rel_temp, P=rel_pres, phase=rel_phase)

    if ign_probs is None:
        ign_probs = defaults.get_default_ignition_probs(rel_species)

    leak_sizes = defaults.default_leak_sizes
    num_leak_sizes = len(leak_sizes)

    if mass_flow_rates is None:
        mass_flow_rates = [None] * num_leak_sizes

    if ft_overrides is None:
        ft_overrides = [None] * num_leak_sizes

    pipe_flow_area = pipe_size.calc_pipe_flow_area(pipe_inner_diam)

    if verbose:
        print(f"System pipe inner diameter {pipe_inner_diam:.3g} m, area {pipe_flow_area:.3g} m^2")

    end_state_consequence_types = {'Shutdown': None,
                                   'No Ignition': None,
                                   'Jet Fire': 'thermal',
                                   'Jet Explosion': 'overp',
                                   'Pool Explosion': 'pool'}
    scenario_freqs = np.zeros([num_leak_sizes, len(end_state_consequence_types)], dtype=float)
    scenario_fatalities = np.zeros_like(scenario_freqs)

    total_occupants = len(locations)

    chem = Combustion(Fluid(species=rel_fluid.species, T=amb_temp, P=amb_pres))

    effects_params = {
        'chem': chem,
        'rel_humid': rel_humid,
        'overp_method': overp_method,
        'bst_flame_speed': bst_flame_speed,
        'tnt_factor': tnt_factor,
        'surface_spec': pool_surface_spec
    }
    consequence_params = {
        'thermal_probit_id': thermal_probit_id,
        'exposure_time': exposure_time,
        'overp_probit_id': overp_probit_id
    }

    leak_results = {}

    for idx, leak_size in enumerate(leak_sizes):
        if verbose:
            print(f'{leak_size}% LEAK SIZE')
            print('----------------------------')
            print("RELEASE FREQUENCIES:")

        if ft_overrides[idx] is None:
            leak_freqs_by_component = get_leak_frequencies_at_size_for_set(
                component_set, leak_size)
            total_leak_freq = get_total_leak_frequency_at_size(
                leak_freqs_by_component, failure_set, leak_size)
            if verbose:
                print("component leak frequencies")
                for component in leak_freqs_by_component:
                    print(f"{component}: {leak_freqs_by_component[component]}")
        else:
            if verbose:
                print(f"fault tree override used: {ft_overrides[idx]}")
            leak_freqs_by_component = None
            total_leak_freq = ft_overrides[idx]

        if verbose:
            print(f"total leak frequency: {total_leak_freq}")
            print('----------------------------')

        orifice_leak_diam = pipe_size.calc_orifice_diameter(pipe_flow_area, leak_size/100)
        orifice = Orifice(orifice_leak_diam, discharge_coeff)
        developing_flow = DevelopingFlow(rel_fluid, orifice, amb_fluid,
                                         mdot=mass_flow_rates[idx], theta0=rel_angle,
                                         nn_specification=nozzle_model, verbose=verbose)

        discharge_rate = developing_flow.mass_flow_rate
        if verbose:
            print(f'({orifice_leak_diam:.3g} m leak diameter)')
            print(f'discharge rate: {discharge_rate:.3g} kg/s')
            print('----------------------------')

        (immed_ign_prob, delayed_ign_prob, pooling_ign_prob) = (
            ignition_probs.get_ignition_probability(discharge_rate, ign_probs))
        total_ign_prob = ignition_probs.calc_total_ign_prob(immed_ign_prob, delayed_ign_prob)
        no_ign_prob = event_tree.calc_probability_not_occur(total_ign_prob)
        cond_immed_ign_prob = ignition_probs.calc_cond_immed_ign_prob(immed_ign_prob, total_ign_prob)
        nonpool_ign_prob = 1 - pooling_ign_prob

        event_probabilities = [detection_credit, no_ign_prob, cond_immed_ign_prob, nonpool_ign_prob]
        end_state_probs_for_size = event_tree.calc_end_state_probabilities(event_probabilities)
        end_state_freqs = event_tree.calc_end_state_frequencies(total_leak_freq, end_state_probs_for_size)
        scenario_freqs[idx, :] = end_state_freqs

        if verbose:
            print('OUTCOME PROBABILITIES:')
            print(f'detection/isolation: {detection_credit}')
            print(f'no ignition: {no_ign_prob}')
            print(f'immediate ignition: {immed_ign_prob}')
            print(f'delayed ignition (non-pooling): {delayed_ign_prob}')
            print(f'pooling delayed ignition: {pooling_ign_prob}')
            print('----------------------------')

        outcome_results = {}
        for oidx, end_state_name in enumerate(end_state_consequence_types):
            outcome_freq = end_state_freqs[oidx]
            if outcome_freq == 0:
                end_state_effects = [None] * total_occupants
            else:
                end_state_effects = effects.calc_effects(
                    consequence_type=end_state_consequence_types[end_state_name],
                    developing_flow=developing_flow,
                    locations=locations,
                    effects_params=effects_params,
                    verbose=verbose)

            event_consequences = consequence.calc_event_consequence(
                consequence_type=end_state_consequence_types[end_state_name],
                end_state_effects=end_state_effects,
                consequence_params=consequence_params,
                verbose=verbose)
            scenario_fatalities[idx, oidx] = sum(event_consequences)

            if verbose:
                print(f"Collecting results for outcome {end_state_name} for {leak_size}% leak size...")
            outcome_result = {
                'prob': end_state_probs_for_size[oidx],
                'freq': outcome_freq,
                'effects': end_state_effects,
                'consequences': event_consequences
            }
            outcome_results[end_state_name] = outcome_result

        if verbose:
            print(f"Collecting results for {leak_size}% leak size...")
        if (leak_size == 100) and (ft_overrides[idx] is None):
            dispenser_failures = failure_set.to_dict()
        else:
            dispenser_failures = None
        leak_result = {
            'discharge_rate': discharge_rate,
            'leak_diam': orifice_leak_diam,
            'component_leaks': leak_freqs_by_component,
            'dispenser_failures': dispenser_failures,
            'frequency': total_leak_freq,
            'outcomes': outcome_results
        }
        leak_size_str = f'{leak_size}%'
        leak_results[leak_size_str] = leak_result

        if verbose:
            print('============================')

    if total_occupants == 0:
        occupant_avg_hours = 0
    else:
        if occupant_hours is None:
            occupant_hours = [defaults.default_occupant_hours] * total_occupants
        elif isinstance(occupant_hours, (int, float)):
            occupant_hours = [occupant_hours] * total_occupants
        else:
            if len(occupant_hours) != total_occupants:
                raise ValueError(
                    'Occupant hours must be specified for all ' +
                    'occupants. Occupant hours were given for ' +
                    f'{np.size(occupant_hours)} occupant(s), but ' +
                    f'{total_occupants} occupant locations were given.')
        total_occupant_hours = np.sum(occupant_hours)
        occupant_avg_hours = total_occupant_hours / total_occupants
        if verbose:
            print(f"Locations: {locations}")
            print(f'{total_occupants} Occupants for ' +
                  f'{occupant_avg_hours} average hours')
            print('')

    # Calculate risk statistics
    if verbose:
        print('Calculating overall risk metrics and risk contributions ' +
              'for each scenario...')
    plls = risk_metrics.calc_all_plls(scenario_freqs, scenario_fatalities)
    total_pll, pll_contributions = risk_metrics.calc_risk_contributions(plls)
    far = risk_metrics.calc_far(total_pll, total_occupants)
    air = risk_metrics.calc_air(far, occupant_avg_hours)

    # Add PLL contributions to leak_results event_dicts
    # TODO: PLL contributions aren't really a leak-specific result; depends on total PLL.
    #   Maybe this needs to be removed and done in post-processing?
    #   Also the 'pll' key is misleading.
    #   For now, function output matches current output, easier to change later.
    for idx, leak_result in enumerate(leak_results.values()):
        outcome_results = leak_result['outcomes']
        for jdx, end_state_name in enumerate(end_state_consequence_types):
            outcome_pll_contribs = pll_contributions[idx, :][jdx]
            leak_result['outcomes'][end_state_name]['pll'] = outcome_pll_contribs

    results = {
        'total_pll': total_pll,
        'far': far,
        'air': air,
        'leak_results': leak_results}

    if verbose:
        print(f"PLL: {total_pll:.5E}")
        print(f"FAR: {far:.5E}")
        print(f"AIR: {air:.5E}")
        print("ANALYSIS RESULTS:")
        for key, val in results.items():
            print(f"{key}: {val}")
        print("=== ANALYSIS COMPLETE ===")

    return results
