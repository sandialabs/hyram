#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import math
import os

import numpy as np

from .. import app_settings
from . import utils
from ..hygu.threads import progress_key
from ..hygu.utils import helpers
from pathlib import Path

from hyram.phys import Surface
from hyram.qra import DispenserFailureSet
from hyram.qra.analysis import conduct_analysis
from hyram.qra.effects import plot_effect_positions
from hyram.qra.fault_tree.component import Component

from . import uq_result_inputs, uq_runner
from .uq_statistics import UQ_RISK_METRICS, summarize_uq_results

MACH_KEYS_TO_VALS = {'s0.2': 0.2, 's0.35': 0.35, 's0.7': 0.7, 's1': 1, 's1.4': 1.4, 's2': 2, 's3': 3, 's4': 4, 's5.2': 5.2}


def _scalar(value: float | np.ndarray | None, fallback: float = 0.0) -> float:
    """Unbox a sampled scalar, using the fallback for an empty value."""
    if value is None:
        return float(fallback)
    flat = np.ravel(value)
    return float(flat[0]) if flat.size else float(fallback)


def _get_phase(gui_val):
    if gui_val in ['gas', 'liquid']:
        return gui_val
    else:
        return None


def _format_component_params(params, key, n_components) -> Component:
    """Formats component leak frequency data for backend. """
    values = [params[f'{key}_{size}'] for size in ('d01', 'd1', '1', '10', '100')]

    # A component the fuel has no leak frequency data for is left empty. The form rejects
    # that before an analysis can start, so an empty component here should have no
    # quantity; refuse rather than quietly scoring it as a zero leak frequency.
    if any(value is None for value in values):
        if n_components > 0:
            raise ValueError(f'No leak frequency data for {n_components} {key}(s)')
        values = [0.0 if value is None else value for value in values]

    return Component(name=key, quantity=n_components, leak_freqs=values)


def _parse_qra_results(qra_results: dict, locations: list, output_dir: Path, now_str: str,
                       sample_index: int | None = None, rel_angle: float = 0.0) -> dict:
    """Augments a backend QRA result set with per-occupant-position effect arrays and
    saved position plots for GUI consumption. Mutates and returns ``qra_results``.

    Shared by the standard and UQ QRA entry points.

    Parameters
    ----------
    qra_results : dict
        A single QRA result set: the deterministic analysis' own, or the one sample
        of a UQ run that keeps its detail.
    locations : list
        Occupant (x, y, z) locations, one per occupant, in backend order.
    output_dir : Path
        Directory to write the position plot images into.
    now_str : str
        Timestamp string embedded in the plot filenames.
    sample_index : int, optional
        Which sample of a UQ run these results are, so its position plots are named
        for the draw they came from rather than overwriting each other.
    rel_angle : float
        Release angle from horizontal (radians) the effects were calculated with.
        Recorded for the interactive charts, which draw the source's direction arrow
        from it; the static plots the backend writes are left as they are. For a UQ run
        this is the value the displayed sample drew, not the distribution it came from.
    """
    leak_results = dict(qra_results['leak_results'])
    n_leak_sizes = len(leak_results)
    n_locations = len(locations)
    locations = np.array(locations)

    # Extract jet fire and explosion data for each leak size into top-level lists
    qrads_per_leak = np.zeros((n_leak_sizes, n_locations))
    overps_per_leak = np.zeros((n_leak_sizes, n_locations))
    impulses_per_leak = np.zeros((n_leak_sizes, n_locations))
    # Pool explosion effects only exist for a cryogenic release with nonzero pooling
    # ignition; they stay zero (and the results section stays hidden) otherwise.
    pool_overps_per_leak = np.zeros((n_leak_sizes, n_locations))
    pool_impulses_per_leak = np.zeros((n_leak_sizes, n_locations))

    xlocs, _, zlocs = locations.T

    qrad_plot_files = []
    overp_plot_files = []
    impulse_plot_files = []
    pool_overp_plot_files = []
    pool_impulse_plot_files = []
    has_pool_effects = False

    leak_result: dict
    for i, (_, leak_result) in enumerate(leak_results.items()):
        size_mm = leak_result['leak_diam']
        effects_pos_plot_title = f'{helpers.num_text(size_mm, ".3f")} mm Leak Size'

        # TODO: use enums instead of strings
        outcomes_dict = leak_result['outcomes']
        jetfire_outcome = outcomes_dict['Jet Fire']
        explosion_outcome = outcomes_dict['Jet Explosion']

        qrads_per_leak[i] = jetfire_outcome['effects']
        overps_per_leak[i] = np.array([overp for (overp, _) in explosion_outcome['effects']])
        impulses_per_leak[i] = np.array([impulse for (_, impulse) in explosion_outcome['effects']])

        if sample_index:
            filename_index = f'{i}_{now_str}-{sample_index}'
        else:
            filename_index = f'{i}_{now_str}'

        # Note the non-standard units for plotting
        qrad_plot_files.append(os.path.join(output_dir, f'HeatFluxPositionPlot{filename_index}.png'))
        plot_effect_positions(effects=qrads_per_leak[i] / 1000.,
                              effect_label='Radiative Heat Flux (kW/m$^2$)',
                              filename=qrad_plot_files[-1],
                              title=effects_pos_plot_title,
                              x_locations=xlocs,
                              z_locations=zlocs)

        overp_plot_files.append(os.path.join(output_dir, f'OverpressurePositionPlot{filename_index}.png'))
        plot_effect_positions(effects=overps_per_leak[i] / 1000.,
                              effect_label='Peak Overpressure (kPa)',
                              filename=overp_plot_files[-1],
                              title=effects_pos_plot_title,
                              x_locations=xlocs,
                              z_locations=zlocs)

        if np.nansum(impulses_per_leak[i]) > 0:
            impulse_plot_files.append(os.path.join(output_dir, f'ImpulsePositionPlot{filename_index}.png'))
            plot_effect_positions(effects=impulses_per_leak[i] / 1000.,
                                  effect_label='Impulse (kPa*s)',
                                  filename=impulse_plot_files[-1],
                                  title=effects_pos_plot_title,
                                  x_locations=xlocs,
                                  z_locations=zlocs)

        # A pool explosion only exists where its frequency is nonzero; the backend then
        # returns (overp, impulse) tuples, otherwise None per location. Keep the plot lists
        # index-aligned with the leak sizes by appending '' when there is nothing to draw.
        pool_effects = outcomes_dict['Pool Explosion']['effects']
        if pool_effects is not None and all(effect is not None for effect in pool_effects):
            has_pool_effects = True
            pool_overps_per_leak[i] = np.array([overp for (overp, _) in pool_effects])
            pool_impulses_per_leak[i] = np.array([impulse for (_, impulse) in pool_effects])

            pool_overp_plot_files.append(os.path.join(output_dir, f'PoolOverpressurePositionPlot{i}_{now_str}.png'))
            plot_effect_positions(effects=pool_overps_per_leak[i] / 1000.,
                                  effect_label='Pool Peak Overpressure (kPa)',
                                  filename=pool_overp_plot_files[-1],
                                  title=effects_pos_plot_title,
                                  x_locations=xlocs,
                                  z_locations=zlocs)

            if np.nansum(pool_impulses_per_leak[i]) > 0:
                pool_impulse_plot_files.append(os.path.join(output_dir, f'PoolImpulsePositionPlot{i}_{now_str}.png'))
                plot_effect_positions(effects=pool_impulses_per_leak[i] / 1000.,
                                      effect_label='Pool Impulse (kPa*s)',
                                      filename=pool_impulse_plot_files[-1],
                                      title=effects_pos_plot_title,
                                      x_locations=xlocs,
                                      z_locations=zlocs)
            else:
                pool_impulse_plot_files.append('')
        else:
            pool_overp_plot_files.append('')
            pool_impulse_plot_files.append('')

    qra_results['position_qrads'] = qrads_per_leak
    qra_results['position_overps'] = overps_per_leak
    qra_results['position_impulses'] = impulses_per_leak
    qra_results['position_pool_overps'] = pool_overps_per_leak
    qra_results['position_pool_impulses'] = pool_impulses_per_leak
    qra_results['qrad_plot_files'] = qrad_plot_files
    qra_results['overp_plot_files'] = overp_plot_files
    qra_results['impulse_plot_files'] = impulse_plot_files
    qra_results['pool_overp_plot_files'] = pool_overp_plot_files
    qra_results['pool_impulse_plot_files'] = pool_impulse_plot_files
    qra_results['has_pool_effects'] = has_pool_effects
    qra_results['positions'] = locations
    # Kept so the interactive charts can point the source arrow with the release rather
    # than assume a horizontal one.
    qra_results['rel_angle'] = float(rel_angle)

    return qra_results


def do_qra_analysis(analysis_id, params: dict, global_status_dict: dict, verbose=False):
    """
    Executes QRA analysis with parameters formatted for backend, and parses relevant results once complete.
    Also updates sub-process copy of settings.

    Parameters
    ----------
    analysis_id : int
        Unique analysis id
    params : dict
        Map of prepped parameters ready for analysis {slug: Characterization}

    Notes
    -----
    Called within new process via cloned state object.
    Dict is used to avoid sub-processing issues with cloning state object.

    """
    # Update this process' version of GUI settings
    app_settings.SESSION_DIR = params['session_dir']

    # create output dir for this analysis
    als_name = helpers.convert_string_to_filename(params['analysis_name'])
    now_str = helpers.get_now_str()
    output_dirname = f'{now_str}_A{analysis_id:03d}_{als_name[0:10]}'
    output_dir = app_settings.SESSION_DIR.joinpath(output_dirname)
    Path.mkdir(output_dir, parents=True, exist_ok=True)

    analysis_results = dict(status=1, message="", data={}, output_dir=output_dir, analysis_type='qra')

    rel_species = utils.release_species(params['fuel'], params['species_dict'])
    rel_phase = _get_phase(params['fluid_phase'])

    #
    # Convert component leak frequency data
    #
    component_keys = ['compressor', 'vessel', 'valve', 'instrument', 'joint', 'hose', 'pipe', 'filter', 'flange',
                      'exchanger', 'vaporizer', 'arm', 'extra1', 'extra2']
    quantity_keys = ['n_compressor', 'n_vessel', 'n_valve', 'n_instrument', 'n_joint', 'n_hose', 'n_pipe',
                     'n_filter', 'n_flange', 'n_exchanger', 'n_vaporizer', 'n_arm', 'n_extra1', 'n_extra2']
    component_set = []
    for comp_key, quant_key in zip(component_keys, quantity_keys):
        n_components = math.ceil(params[quant_key])
        comp = _format_component_params(params, comp_key, n_components)
        component_set.append(comp)

    #
    # Convert dispenser failure data
    #
    # Note backend requires the key/name formatting
    failure_records = {
        'Nozzle, pop-off': params['p_nozzle_po'],
        'Nozzle, failure to close': params['p_nozzle_ftc'],
        'Manual valve, failure to close': params['p_mvalve_ftc'],
        'Solenoid valves, failure to close': params['p_svalve_ftc'],
        'Solenoid valves, common-cause failure': params['p_svalve_ccf'],
        'Pressure-relief valve, failure to open': params['p_pvalve_fto'],
        'Breakaway coupling, failure to close': params['p_coupling_ftc'],
        'Accident, overpressure during fueling': params['p_acc_fuel_overp'],
        'Accident, driveoff': params['p_acc_driveoff'],
    }
    failure_set = DispenserFailureSet(num_vehicles=params['n_vehicles'],
                                      daily_fuelings=params['n_fuelings'],
                                      vehicle_days=params['n_vehicle_days'],
                                      failures=failure_records)

    f_release_overrides = [params['override_d01'],
                           params['override_d1'],
                           params['override_1'],
                           params['override_10'],
                           params['override_100']]

    #
    # Convert ignition data into dict
    #
    ign_data = params['ignition_data']
    immed_ign_probs = [elem['immed'] for elem in ign_data]
    delay_ign_probs = [elem['delay'] for elem in ign_data]
    pooling_ign_probs = [elem['pooling'] for elem in ign_data]
    ign_thresholds = [elem['max'] for elem in ign_data if elem['max'] is not None]
    ign_probs = {
        'flow_thresholds': ign_thresholds,
        'immed_ign_probs': immed_ign_probs,
        'delayed_ign_probs': delay_ign_probs,
        'pooling_ign_probs': pooling_ign_probs,
    }

    # Surface a cryogenic release pools on, for the pooling consequence. The backend only
    # uses it when a pooling ignition probability is nonzero; harmless otherwise.
    pool_surface_spec = Surface(thermal_conductivity=params['qra_pool_conductivity'],
                                thermal_diffusivity=params['qra_pool_diffusivity'],
                                temperature=params['qra_pool_t_init'])

    # One row per occupant, so the positions the analysis runs on are the positions the
    # form shows. Hours are one value per occupant, in the same order as the locations.
    occupant_rows = params['occupant_positions']
    locations = [utils.occupant_location(row) for row in occupant_rows]
    occupant_hours = [row['hours'] for row in occupant_rows]

    #
    # Prep other misc data
    #
    # Set up mass flow as list (ignored if choked flow)
    leak_sizes_to_idx = ['ld01', 'ld1', 'l1', 'l10', 'l100']
    leak_id = params['mass_flow_leak']
    mass_flow_rates = None
    if leak_id in leak_sizes_to_idx:
        mass_leak_size_idx = leak_sizes_to_idx.index(leak_id)
        mass_flow_rates = [None] * 5
        mass_flow_rates[mass_leak_size_idx] = params['mass_flow']

    mach_speed = MACH_KEYS_TO_VALS[params['mach_speed']]

    pipe_d = params.get('pipe_d', None)
    if pipe_d is None:
        pipe_d = params['pipe_od'] - 2 * params['pipe_thick']

    analysis_parameters = {
        "pipe_inner_diam": pipe_d,
        "amb_temp": params['amb_t'],
        "amb_pres": params['amb_p'],
        "rel_temp": params['rel_t']if rel_phase is None else None,
        "rel_pres": params['rel_p'],
        "rel_species": rel_species,
        "rel_phase": rel_phase,
        "component_set": component_set,
        "failure_set": failure_set,
        "ign_probs": ign_probs,
        "occupant_hours": occupant_hours,
        "ft_overrides": f_release_overrides,
        "discharge_coeff": params['discharge'],
        "mass_flow_rates": mass_flow_rates,
        "detection_credit": params['detection'],
        "overp_method": params['overp_method'],
        "tnt_factor": params['tnt_factor'],
        "bst_flame_speed": mach_speed,
        "thermal_probit_id": params['thermal_probit'],
        "exposure_time": params['exposure_t'],
        "overp_probit_id": params['overp_probit'],
        "nozzle_model": params['nozzle'],
        "rel_angle": params['rel_angle'],
        "rel_humid": params['humid'],
        "pool_surface_spec": pool_surface_spec,
        "verbose": verbose
    }

    try:
        # Straight to the backend's QRA rather than through the uncertainty study, which
        # would sample the occupant positions and spin a process pool to evaluate the
        # single scenario a deterministic analysis has.
        qra_results = conduct_analysis(locations=locations, **analysis_parameters)
        analysis_results['data'] = _parse_qra_results(
            qra_results, locations, output_dir, now_str,
            rel_angle=analysis_parameters['rel_angle'])

        # The ignition probabilities the run was given, rather than whatever the form
        # holds when the result is opened.
        analysis_results['data']['ignition_bands'] = utils.ignition_band_rows(
            thresholds=[f'{value:g}' for value in ign_probs['flow_thresholds']],
            immed=[f'{value:g}' for value in ign_probs['immed_ign_probs']],
            delay=[f'{value:g}' for value in ign_probs['delayed_ign_probs']],
            pooling=[f'{value:g}' for value in ign_probs['pooling_ign_probs']])

    except ValueError as exc:
        msg = "Invalid input. {}".format(str(exc))
        analysis_results["message"] = msg
        analysis_results['status'] = -1
        if verbose:
            print(msg)

    except Exception as exc:
        msg = "Analysis failed: {}".format(str(exc))
        analysis_results["message"] = msg
        analysis_results['status'] = -1
        if verbose:
            print(msg)

    return analysis_results


def do_qra_uq_analysis(analysis_id, params: dict, global_status_dict: dict,
                       verbose=False):
    """Run a UQ QRA from picklable form data and prepare its result snapshot."""
    app_settings.SESSION_DIR = params['session_dir']

    als_name = helpers.convert_string_to_filename(params['analysis_name'])
    now_str = helpers.get_now_str()
    output_dirname = f'{now_str}_A{analysis_id:03d}_{als_name[0:10]}'
    output_dir = app_settings.SESSION_DIR.joinpath(output_dirname)
    Path.mkdir(output_dir, parents=True, exist_ok=True)

    analysis_results = dict(status=1, message="", output_dir=output_dir, analysis_type='uq_qra')

    occupant_input_list = utils.create_occupant_multi_inputs(params['occupant_data'])
    component_input_list = utils.create_component_multi_inputs(params)
    flow_threshold_uqm, immed_uqm, delay_uqm, pooling_uqm = utils.create_ignition_inputs(params['ignition_data'])
    dispenser_uqm = utils.create_dispenser_multi_input(params)
    occupant_hours_lists = utils.create_occupant_hours_list(params['occupant_data'])

    rel_species = utils.release_species(params['fuel'], params['species_dict'])
    rel_phase = _get_phase(params['fluid_phase'])

    f_release_overrides = [params['override_d01'],
                           params['override_d1'],
                           params['override_1'],
                           params['override_10'],
                           params['override_100']]

    # The study variables override every value in this baseline for each sample.
    ign_data = params['ignition_data']
    immed_ign_probs = [elem['immed'] for elem in ign_data]
    delay_ign_probs = [elem['delay'] for elem in ign_data]
    pooling_ign_probs = [elem['pooling'] for elem in ign_data]
    ign_thresholds = [elem['max'] for elem in ign_data if elem['max'] is not None]
    ign_probs = {
        'flow_thresholds': ign_thresholds,
        'immed_ign_probs': immed_ign_probs,
        'delayed_ign_probs': delay_ign_probs,
        'pooling_ign_probs': pooling_ign_probs,
    }

    # Used only when a sample has a nonzero pooling ignition probability.
    pool_surface_spec = Surface(thermal_conductivity=params['qra_pool_conductivity'],
                                thermal_diffusivity=params['qra_pool_diffusivity'],
                                temperature=params['qra_pool_t_init'])

    # A supplied mass flow replaces the choked-flow result for one leak size.
    leak_sizes_to_idx = ['ld01', 'ld1', 'l1', 'l10', 'l100']
    leak_id = params['mass_flow_leak']
    mass_flow_rates = None
    if leak_id in leak_sizes_to_idx:
        mass_leak_size_idx = leak_sizes_to_idx.index(leak_id)
        mass_flow_rates = [None] * 5
        mass_flow_rates[mass_leak_size_idx] = params['mass_flow']

    mach_speed = MACH_KEYS_TO_VALS[params['mach_speed']]

    pipe_d = params.get('pipe_d', None)
    if pipe_d is None:
        pipe_d = params['pipe_od'] - 2 * params['pipe_thick']

    static_parameters = {
        "pipe_inner_diam": pipe_d,
        "rel_temp": params['uq_rel_t'] if rel_phase is None else None,
        "rel_species": rel_species,
        "rel_phase": rel_phase,
        "ign_probs": ign_probs,
        "occupant_hours": occupant_hours_lists,
        "ft_overrides": f_release_overrides,
        "discharge_coeff": params['discharge'],
        "mass_flow_rates": mass_flow_rates,
        "detection_credit": params['detection'],
        "overp_method": params['overp_method'],
        "tnt_factor": params['tnt_factor'],
        "bst_flame_speed": mach_speed,
        "thermal_probit_id": params['thermal_probit'],
        "exposure_time": params['exposure_t'],
        "overp_probit_id": params['overp_probit'],
        "nozzle_model": params['nozzle'],
        "rel_angle": params['rel_angle'],
        "rel_humid": params['humid'],
        "pool_surface_spec": pool_surface_spec,
        "verbose": verbose
    }

    # Study variable names are backend parameter names.
    amb_t = params['uq_amb_t']
    amb_t.name = 'amb_temp'
    amb_p = params['uq_amb_p']
    amb_p.name = 'amb_pres'
    rel_p = params['uq_rel_p']
    rel_p.name = 'rel_pres'
    rel_t = params['uq_rel_t']
    rel_t.name = 'rel_temp'
    rel_angle = params['uq_rel_angle']
    rel_angle.name = 'rel_angle'
    del static_parameters['rel_angle']

    uncertain_parameters = ([] +
                            component_input_list +
                            occupant_input_list +
                            [
                                amb_t,
                                amb_p,
                                rel_p,
                                rel_angle,
                                dispenser_uqm,
                                flow_threshold_uqm,
                                immed_uqm,
                                delay_uqm,
                                pooling_uqm
                            ])

    if rel_phase is None:
        uncertain_parameters.append(rel_t)
        del static_parameters['rel_temp']

    seed = params['seed']
    study_type = params['uq_study_type']
    num_samples = params['num_samples']

    def report_progress(completed, total):
        # The analysis-id entry is the cancellation flag, not progress storage.
        global_status_dict[progress_key(analysis_id)] = (completed, total)

    def was_canceled():
        return global_status_dict.get(analysis_id, True) is False

    try:
        study, inputs_per_sample = uq_runner.build_study(
            study_type=study_type,
            num_samples=num_samples,
            uncertain_parameters=uncertain_parameters,
            static_parameters=static_parameters,
            random_seed=seed)

        # Keep full detail for the median-PLL sample; workers reduce the others to metrics.
        qra_results, sample_metrics, detail_index = uq_runner.evaluate_samples(
            inputs_per_sample, static_parameters, UQ_RISK_METRICS,
            detail_metric=UQ_RISK_METRICS[0], on_progress=report_progress,
            is_canceled=was_canceled)

        detail_inputs = inputs_per_sample[detail_index]
        # Locations and angle must come from the same sample as the displayed effects.
        axes = detail_inputs['locations']
        locations = list(zip(axes['x'], axes['y'], axes['z']))
        detail_rel_angle = _scalar(detail_inputs.get('rel_angle'),
                                   static_parameters.get('rel_angle', 0.0))
        analysis_results['data'] = _parse_qra_results(qra_results, locations, output_dir,
                                                     now_str, sample_index=detail_index,
                                                     rel_angle=detail_rel_angle)
        analysis_results['data']['uq'] = summarize_uq_results(
            sample_metrics, detail_index=detail_index,
            detail_metric=UQ_RISK_METRICS[0])
        # Summaries reflect the built study, including constant distributions.
        analysis_results['data']['uq'].update({
            'sampled_inputs': uq_result_inputs.sampled_columns(inputs_per_sample),
            'inputs': uq_result_inputs.describe_uncertain_parameters(study.variables),
            'static_inputs': (uq_result_inputs.describe_static_parameters(static_parameters)
                              + uq_result_inputs.describe_constant_parameters(study.variables)),
            'ignition_bands': uq_result_inputs.describe_ignition_bands(study.variables),
            'study_type': study_type,
            'seed': seed,
        })

    except uq_runner.AnalysisCanceled:
        analysis_results['message'] = "Analysis canceled"
        analysis_results['status'] = 2

    except ValueError as err:
        msg = "Invalid input. {}".format(str(err))
        analysis_results["message"] = msg
        analysis_results['status'] = -1
        if verbose:
            print(msg)

    except Exception as err:
        msg = "Analysis failed: {}".format(str(err))
        analysis_results["message"] = msg
        analysis_results['status'] = -1
        if verbose:
            print(msg)

    return analysis_results
