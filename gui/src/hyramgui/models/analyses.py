#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

from pathlib import Path
import warnings

import numpy as np

from hyram.phys import Cryogen, Surface, Pool
from hyram.phys._utils import PhysicsWarning

from . import phys_api
from .. import app_settings
from ..hygu.utils import helpers
from ..models.enums import PoolModel, MachSpeed


def _get_phase(gui_val):
    if gui_val in ['gas', 'liquid']:
        return gui_val
    else:
        return None


def do_physics_analysis(analysis_id, params: dict, global_status_dict: dict,
                        verbose=False):
    """
    Executes new analysis with dict of parameter values prepped for API consumption and queries for relevant results once complete.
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
    Use "mega" function for shared pre- and post-processing and error handling

    """
    # Update this process' version of GUI settings
    app_settings.SESSION_DIR = params['session_dir']

    # create output dir for this analysis
    als_name = helpers.convert_string_to_filename(params['analysis_name'])
    now_str = helpers.get_now_str()
    output_dirname = f'{now_str}_A{analysis_id:03d}_{als_name[0:10]}'
    output_dir = app_settings.SESSION_DIR.joinpath(output_dirname)
    Path.mkdir(output_dir, parents=True, exist_ok=True)

    # Update instance of api settings
    # pass manually since dir name based on time and may not be present in settings or idempotent
    # api_settings.OUTPUT_DIR = output_dir
    # api_settings.USING_GUI = True
    # api_settings.SESSION_DIR = app_settings.SESSION_DIR
    # api_settings.GUI_STATUS_DICT = global_status_dict
    # api_settings.ANALYSIS_ID = analysis_id

    results = {'status': 1}

    als_type = params['analysis_type']
    amb_p = params['amb_p']
    amb_t = params['amb_t']
    rel_p = params['rel_p']
    rel_t = params['rel_t']
    rel_phase = _get_phase(params['fluid_phase'])
    discharge = params['discharge']
    leak_d = params['leak_d']
    rel_species = params['fuel']
    if rel_species not in ['h2', 'ch4', 'c3h8']:
        rel_species = params['species_dict']
    else:
        rel_species = rel_species.upper()

    # for each analysis type, pass through data and return results for post-processing
    try:
        with warnings.catch_warnings(record=True) as warning_list:
            amb_fluid = phys_api.create_fluid('AIR', amb_t, amb_p)
            rel_fluid = phys_api.create_fluid(rel_species, rel_t, rel_p, density=None, phase=rel_phase)

            # param dict keys are slugs and must match api kwarg naming
            if als_type == 'plume':
                auto = params['plume_auto_limits']

                results = phys_api.analyze_jet_plume(amb_fluid, rel_fluid,
                                                     orif_diam=leak_d,
                                                     mass_flow=params['plume_mass_flow'],
                                                     rel_angle=params['rel_angle'],
                                                     dis_coeff=discharge,
                                                     nozzle_model=params['nozzle'],
                                                     create_plot=True,
                                                     contours=params['mole_contours'],
                                                     xmin=None if auto else params['plume_xmin'],
                                                     xmax=None if auto else params['plume_xmax'],
                                                     ymin=None if auto else params['plume_ymin'],
                                                     ymax=None if auto else params['plume_ymax'],
                                                     vmin=None if auto else params['plume_mole_min'],
                                                     vmax=None if auto else params['plume_mole_max'],
                                                     plot_title=params['plume_plot_title'],
                                                     output_dir=output_dir,
                                                     verbose=verbose)
                results['status'] = 1
                results['output_dir'] = output_dir

            elif als_type == 'accum':
                t_p_pts = np.array([params['pair_ts'], params['pair_ps']]).T if params['do_p_ts'] else None
                line_ps = np.array(params['line_ps']) if params['do_p_lines'] else None

                results = phys_api.analyze_accumulation(amb_fluid, rel_fluid,
                                                        tank_volume=params['tank_v'],
                                                        orif_diam=leak_d,
                                                        rel_height=params['rel_h'],
                                                        enclos_height=params['enclosure_h'],
                                                        floor_ceil_area=params['floor_ceil_a'],
                                                        ceil_vent_xarea=params['ceil_xarea'],
                                                        ceil_vent_height=params['ceil_h'],
                                                        floor_vent_xarea=params['floor_xarea'],
                                                        floor_vent_height=params['floor_h'],
                                                        orif_dis_coeff=params['discharge'],
                                                        vol_flow_rate=params['vent_flow'],
                                                        dist_rel_to_wall=params['rel_wall_dist'],
                                                        times=params['out_ts'],
                                                        tmax=params['t_max'],
                                                        rel_area=None,
                                                        rel_angle=params['rel_angle'],
                                                        nozzle_key=params['nozzle'],
                                                        temp_pres_points=t_p_pts,
                                                        pres_ticks=line_ps,
                                                        is_steady=params['is_blowdown'] == False,
                                                        create_plots=True, output_dir=output_dir, verbose=verbose)
                results['status'] = 1
                results['output_dir'] = output_dir

            elif als_type == 'flame':
                auto = params['flame_auto_limits']

                flame_contours = params['flame_contours'] if len(params['flame_contours']) > 0 else None
                (temp_plot_filepath,
                 heatflux_filepath,
                 flux_data,
                 mass_flow,
                 srad,
                 visible_length,
                 radiant_frac) = phys_api.jet_flame_analysis(amb_fluid, rel_fluid,
                                                             orif_diam=params['leak_d'],
                                                             mass_flow=params['plume_mass_flow'],
                                                             dis_coeff=params['discharge'],
                                                             rel_angle=params['rel_angle'],
                                                             nozzle_key=params['nozzle'],
                                                             rel_humid=params['humid'],
    
                                                             analyze_flux=True,
                                                             flux_plot_filename=None,
                                                             flux_coordinates=params['jet_flame_points'],
                                                             flux_contours=flame_contours,
                                                             flux_xlims=None if auto else [params['heat_xmin'], params['heat_xmax']],
                                                             flux_ylims=None if auto else [params['heat_ymin'], params['heat_ymax']],
                                                             flux_zlims=None if auto else [params['heat_zmin'], params['heat_zmax']],
    
                                                             create_temp_plot=True,
                                                             temp_plot_filename=None,
                                                             temp_plot_title="",
                                                             temp_contours=None,
                                                             temp_xlims=None if auto else [params['temp_xmin'], params['temp_xmax']],
                                                             temp_ylims=None if auto else [params['temp_ymin'], params['temp_ymax']],
                                                             output_dir=output_dir,
                                                             verbose=verbose)


                results = {
                    'status': 1,
                    'flux_data': flux_data,
                    'flux_plot_fpath': heatflux_filepath,
                    'temp_plot_fpath': temp_plot_filepath,
                    'mass_flow': mass_flow,
                    'srad': srad,
                    'visible_len': visible_length,
                    'radiant_frac': radiant_frac,
                    'output_dir': output_dir,
                }

            elif als_type == 'pooling':
                pool_conductivity = params['pool_conductivity']
                pool_diffusivity = params['pool_diffusivity']
                pool_t_init = params['pool_t_init']
                pool_flow = params['pool_mass_flow']
                pool_r_inflow = params['pool_r_inflow']
                pool_t_sim = params['pool_t_sim']
                pool_model = params['model']
                cryogen = Cryogen(rel_species)
                surface = Surface(thermal_conductivity=pool_conductivity,
                                  thermal_diffusivity=pool_diffusivity,
                                  temperature=pool_t_init)
                pool = Pool(cryogen, surface)
                if pool_model == PoolModel.gasp:
                    pool.solve_GASP(lambda t: pool_flow, pool_r_inflow, pool_t_sim)
                elif pool_model == PoolModel.shallow_water:
                    pool.solve_shallow(lambda t: pool_flow, pool_r_inflow, pool_t_sim)
                elif pool_model == PoolModel.engineering:
                    pool.time = np.linspace(0, pool_t_sim)
                    pool.radius = pool.radius_engineering(pool.time, lambda t: pool_flow)

                table_data = [
                    {'time': float(time), 'radius': float(radius)}
                    for time, radius in zip(pool.time, pool.radius)
                ]
                max_radius_index = int(np.argmax(pool.radius))
                summary = {
                    'final_radius': float(pool.radius[-1]),
                    'max_radius': float(pool.radius[max_radius_index]),
                    'time_at_max_radius': float(pool.time[max_radius_index]),
                }
                gasp_data = []
                if pool_model == PoolModel.gasp:
                    gasp_data = [
                        {
                            'time': float(time),
                            'height': float(pool.height[index]),
                            'velocity': float(pool.velocity[index]),
                            'mass': float(pool.mass[index]),
                            'vaporization_flow': float(pool.mdot_vap[index]),
                        }
                        for index, time in enumerate(pool.time)
                    ]
                plot_filepath = pool.plot_radius(savefig=True, directory=output_dir)
                results['status'] = 1
                results['output_dir'] = output_dir
                results['data'] = {
                    'table_data': table_data,
                    'summary': summary,
                    'gasp_data': gasp_data,
                    'plot': plot_filepath,
                }
                if verbose:
                    print(results)

            elif als_type == 'uo':
                auto = params['uo_auto_limits']
                overp_contours = params['uo_overp_contours'] if len(params['uo_overp_contours']) > 0 else None
                impulse_contours = params['uo_impulse_contours'] if len(params['uo_impulse_contours']) > 0 else None

                mach_speed = MachSpeed.value(params['mach_speed'])

                oxmin = params['uo_overp_xmin']
                oxmax = params['uo_overp_xmax']
                oymin = params['uo_overp_ymin']
                oymax = params['uo_overp_ymax']
                ozmin = params['uo_overp_zmin']
                ozmax = params['uo_overp_zmax']
                overp_xlims = None if auto or oxmin is None or oxmax is None or oxmin >= oxmax else (oxmin, oxmax)
                overp_ylims = None if auto or oymin is None or oymax is None or oymin >= oymax else (oymin, oymax)
                overp_zlims = None if auto or ozmin is None or ozmax is None or ozmin >= ozmax else (ozmin, ozmax)

                ixmin = params['uo_impulse_xmin']
                ixmax = params['uo_impulse_xmax']
                iymin = params['uo_impulse_ymin']
                iymax = params['uo_impulse_ymax']
                izmin = params['uo_impulse_zmin']
                izmax = params['uo_impulse_zmax']
                impulse_xlims = None if auto or ixmin is None or ixmax is None or ixmin >= ixmax else (ixmin, ixmax)
                impulse_ylims = None if auto or iymin is None or iymax is None or iymin >= iymax else (iymin, iymax)
                impulse_zlims = None if auto or izmin is None or izmax is None or izmin >= izmax else (izmin, izmax)

                data = phys_api.compute_overpressure(method=params['overp_method'],
                                                     locations=params['uo_points'],
                                                     ambient_fluid=amb_fluid,
                                                     release_fluid=rel_fluid,
                                                     orifice_diameter=params['leak_d'],
                                                     mass_flow=params['plume_mass_flow'],
                                                     release_angle=params['rel_angle'],
                                                     discharge_coefficient=params['discharge'],
                                                     nozzle_model=params['nozzle'],
                                                     bst_flame_speed=mach_speed,
                                                     tnt_factor=params['tnt_factor'],
                                                     overp_contours=overp_contours,
                                                     overp_xlims=overp_xlims,
                                                     overp_ylims=overp_ylims,
                                                     overp_zlims=overp_zlims,
                                                     impulse_contours=impulse_contours,
                                                     impulse_xlims=impulse_xlims,
                                                     impulse_ylims=impulse_ylims,
                                                     impulse_zlims=impulse_zlims,
                                                     create_overpressure_plot=True, output_dir=output_dir, verbose=verbose
                                                     )
                results['status'] = 1
                results['output_dir'] = output_dir
                results['data'] = data

        for wrng in warning_list:
            if wrng.category is PhysicsWarning:
                results["warning"] = str(wrng.message)

    except TypeError as err:
        if verbose:
            print(f"TypeError occurred during analysis: {err}")
        results = dict(status=-1, analysis_id=analysis_id, error=err, message=str(err))
    except ValueError as err:
        if verbose:
            print(f"ValueError occurred during analysis: {err}")
        results = dict(status=-1, analysis_id=analysis_id, error=err, message=str(err))
    except Exception as err:
        if verbose:
            print(f"Exception occurred during analysis: {err}")
        results = dict(status=-1, analysis_id=analysis_id, error=err,
                       message=f"Error during analysis: {err}")

    if results['status'] == -1:
        # analysis failed
        try:
            output_dir.rmdir()  # only removes empty dir
        except Exception:
            pass
        return results

    return results


def do_plume_analysis(analysis_id, params: dict, status_dict: dict, verbose=False):
    params['analysis_type'] = 'plume'
    als_data = do_physics_analysis(analysis_id, params, status_dict, verbose=verbose)

    # postprocess
    status = als_data['status']
    if status == 1:
        # convert to list of contour dicts {contour, stream dist, horiz min dist, horiz max, vert min, vert max}
        mole_frac_dists = als_data['mole_frac_dists']
        streamline_dists = als_data['streamline_dists']

        contour_dicts = []
        ci = 0
        for contour, data in mole_frac_dists.items():
            # keys must match QML
            contour_dicts.append({
                'contour': contour,
                'stream': streamline_dists[ci],
                'hmin': data[0][0],
                'hmax': data[0][1],
                'vmin': data[1][0],
                'vmax': data[1][1],
            })
            ci += 1

        results = {
            'status': 1,
            'analysis_type': 'plume',
            'analysis_id': analysis_id,
            'plot_fpath': als_data['plot'],
            'mass_flow': als_data['mass_flow_rate'],
            'output_dir': als_data['output_dir'],
            'contour_dicts': contour_dicts
        }

    else:
        results = als_data  # pass through error messages

    return results


def do_accum_analysis(analysis_id, params: dict, status_dict: dict, verbose=False):
    params['analysis_type'] = 'accum'
    als_data = do_physics_analysis(analysis_id, params, status_dict, verbose=verbose)

    # postprocess
    status = als_data['status']
    if status == 1:
        arrs = np.array([
            params['out_ts'],
            als_data['pressures_per_time'],
            als_data['depths'],
            als_data['concentrations'],
            als_data['mass_flow_rates'],
        ]).T
        data_dicts = []
        for elem in arrs:
            data_dicts.append({
                'time': elem[0],
                'pres': float(elem[1]),
                'depth': float(elem[2]),
                'conc': float(elem[3]),
                'flow': float(elem[4]),
            })

        results = {
            'status': 1,
            'analysis_type': 'accum',
            'analysis_id': analysis_id,
            'acc_pressure_plot': als_data['pres_plot_filepath'],
            'acc_flam_plot': als_data['mass_plot_filepath'],
            'acc_layer_plot': als_data['layer_plot_filepath'],
            'acc_traj_plot': als_data['trajectory_plot_filepath'],
            'acc_flow_plot': als_data['mass_flow_plot_filepath'],
            'max_overp': als_data['overpressure'],
            'overp_t': als_data['time_of_overp'],
            'output_dir': als_data['output_dir'],
            'data_dicts': data_dicts
        }

    else:
        results = als_data  # pass through error messages

    return results


def do_jet_flame_analysis(analysis_id, params: dict, status_dict: dict,
                          verbose=False):
    params['analysis_type'] = 'flame'
    results = do_physics_analysis(analysis_id, params, status_dict, verbose=verbose)

    # postprocess
    status = results['status']
    if status == 1:
        flux_dicts = []
        flux_results = results['flux_data']
        for i, point in enumerate(params['jet_flame_points']):
            flux_dicts.append(dict(x=point[0], y=point[1], z=point[2], flux=flux_results[i]))

        results |= {
            'analysis_type': 'flame',
            'analysis_id': analysis_id,
            'flux_data': flux_dicts,
        }
    return results


def do_unconf_overp_analysis(analysis_id, params: dict, status_dict: dict,
                             verbose=False):
    params['analysis_type'] = 'uo'
    results = do_physics_analysis(analysis_id, params, status_dict, verbose=verbose)

    # postprocess
    status = results['status']
    if status == 1:
        results |= {
            'analysis_type': 'uo',
            'analysis_id': analysis_id,
        }
    return results


def do_pooling_analysis(analysis_id, params: dict, status_dict: dict,
                        verbose=False):
    params['analysis_type'] = 'pooling'
    results = do_physics_analysis(analysis_id, params, status_dict, verbose=verbose)

    # postprocess
    status = results['status']
    if status == 1:
        results |= {
            'analysis_type': 'pooling',
            'analysis_id': analysis_id,
        }
    return results
