#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import matplotlib.pyplot as plt

from ..phys import (Flame, Jet, 
                    DevelopingFlow, Fluid, Orifice,
                    BST_method, TNT_method, 
                    Bauwens_method, 
                    Cryogen, Pool)


def calc_thermal_effects(developing_flow, locations,
                         chem, rel_humid, verbose=False):
    """
    Calculates thermal effects for all positions in QRA

    Parameters
    ----------
    developing_flow : DevelopingFlow object
        Specified DevelopingFlow for leak

    locations : list of tuples
        List of locations at which to determine thermal effects,
        each location is a tuple of 3 coordinates (m):
        [(x1, y1, z1), (x2, y2, z2), ...]

    chem : Combustion object
        Specified Combustion chemistry

    rel_humid : float
        Relative humidity between 0 and 1

    verbose : bool
        If True, extra output will be printed (default False)

    Returns
    -------
    fluxes : ndarray
        [W/m2] Heat flux for all positions for the given leak size
    """
    flame = Flame.from_developed_flow(
        developing_flow=developing_flow,
        chem=chem,
        verbose=verbose)
    fluxes = flame.generate_positional_flux(locations, rel_humid)
    return fluxes


def calc_overp_effects(developing_flow, locations, overp_method,
                       BST_mach_flame_speed=None, TNT_equivalence_factor=None,
                       verbose=False):
    """
    Calculates overpressure effects for all positions in QRA

    Parameters
    ----------
    developing_flow : DevelopingFlow object
        Specified DevelopingFlow for leak

    locations : list of locations
        List of locations at which to determine overpressure effects,
        each location is a tuple of 3 coordinates (m):
        [(x1, y1, z1), (x2, y2, z2), ...]

    overp_method : {'bst', 'tnt', 'bauwens'}
        Overpressure harm model identifier

    BST_mach_flame_speed : float
        If overp_method is 'bst', this must be specified
        Mach flame speed:
        0.2, 0.35, 0.7, 1.0, 1.4, 2.0, 3.0, 4.0, 5.2
        Detonation should use 5.2

    TNT_equivalence_factor : float
        If overp_method is 'tnt', this must be specified
        TNT equivalency factor

    verbose : bool
        If True, extra output will be printed (default is False)

    Returns
    -------
    overpressures : ndarray
        [Pa] Peak overpressure results for each position for the given leak

    impulses : ndarray
        [Pa*s] Impulse results for each position for the given leak
        Note: impulses are np.nan if impulse does not exist for specified model
    """
    jet = Jet.from_developed_flow(developing_flow=developing_flow, verbose=verbose)

    method = overp_method.lower()
    if method == 'bst':
        over_pressure_model = BST_method(jet_object=jet, mach_flame_speed=BST_mach_flame_speed)
    elif method == 'tnt':
        over_pressure_model = TNT_method(jet_object=jet, equivalence_factor=TNT_equivalence_factor)
    elif method == 'bauwens':
        over_pressure_model = Bauwens_method(jet_object=jet)
    else:
        raise ValueError('Invalid overpressure method name')

    overpressures = over_pressure_model.calc_overpressure(locations)
    impulses = over_pressure_model.calc_impulse(locations)

    return overpressures, impulses


def calc_pooling_overp_effects(developing_flow, locations, overp_method, surface,
                                BST_mach_flame_speed=None, TNT_equivalence_factor=None,
                                verbose=False):
    """
    Calculates overpressure effects for all positions in QRA

    Parameters
    ----------
    developing_flow : DevelopingFlow object
        Specified DevelopingFlow for leak

    locations : list of locations
        List of locations at which to determine overpressure effects,
        each location is a tuple of 3 coordinates (m):
        [(x1, y1, z1), (x2, y2, z2), ...]

    overp_method : {'bst', 'tnt', 'bauwens'}
        Overpressure harm model identifier

    BST_mach_flame_speed : float
        If overp_method is 'bst', this must be specified
        Mach flame speed:
        0.2, 0.35, 0.7, 1.0, 1.4, 2.0, 3.0, 4.0, 5.2
        Detonation should use 5.2

    TNT_equivalence_factor : float
        If overp_method is 'tnt', this must be specified
        TNT equivalency factor

    verbose : bool
        If True, extra output will be printed (default is False)

    Returns
    -------
    overpressures : ndarray
        [Pa] Peak overpressure results for each position for the given leak

    impulses : ndarray
        [Pa*s] Impulse results for each position for the given leak
        Note: impulses are np.nan if impulse does not exist for specified model
    """
    # Recreate developing flow based on pool evaporation
    cryogen = Cryogen(substance=developing_flow.fluid.species, P=developing_flow.ambient.P)

    surface.initialize_pool()
    pool = Pool(cryogen=cryogen, surface=surface)

    mass_flow = lambda t: developing_flow.mass_flow_rate
    pool_radius = pool.radius_engineering(t=60, mass_flow=mass_flow)
    pool_diameter = pool_radius * 2
    
    pool_developing_flow = DevelopingFlow(fluid=Fluid(species=developing_flow.fluid.species, 
                                               P = developing_flow.ambient.P, 
                                               T = developing_flow.fluid.T),
                                               orifice=Orifice(d=pool_diameter),
                                               ambient=developing_flow.ambient,
                                               mdot=developing_flow.mass_flow_rate,
                                               theta0=developing_flow.theta0,
                                               x0=developing_flow.x0,
                                               y0=developing_flow.y0,
                                               lam=developing_flow.lam,
                                               betaA=developing_flow.betaA,
                                               nn_specification=developing_flow._nn_specification,
                                               T_establish_min=developing_flow.T_establish_min,
                                               verbose=verbose)
                
    overpressures, impulses = calc_overp_effects(developing_flow=pool_developing_flow,
                                                 locations=locations,
                                                 overp_method=overp_method,
                                                 BST_mach_flame_speed=BST_mach_flame_speed,
                                                 TNT_equivalence_factor=TNT_equivalence_factor,
                                                 verbose=verbose)

    return overpressures, impulses


def calc_effects(consequence_type, developing_flow, locations, effects_params, verbose=False):
    """
    Calculate physical effects for different consequence types for all locations

    Parameters
    ----------
    consequence_type : str or None
        Specifies what type of effect model to use ('thermal', 'overp', or None)

    developing_flow : DevelopingFlow object
        Specified DevelopingFlow for leak

    locations : list of tuples
        List of locations at which to determine thermal effects,
        each location is a tuple of 3 coordinates (m):
        [(x1, y1, z1), (x2, y2, z2), ...]

    effects_params : dict
        Dictionary of modeling parameters used with the desired effects model.
        Includes:

            * 'chem': Combustion object, Specified Combustion chemistry
            * 'rel_humid': float, Relative humidity between 0 and 1
            * 'overp_method': {'bst', 'tnt', 'bauwens'}, Overpressure harm model identifier
            * 'bst_flame_speed': float, BST Mach flame speed: 0.2, 0.35, 0.7, 1.0, 1.4, 2.0, 3.0, 4.0, 5.2
            * 'tnt_factor': float, TNT equivalency factor

    verbose : bool, optional
        Toogle extra output to command line

    Returns
    -------
    end_state_effects : list
        Physical effect for each location.
        For 'thermal' consequence type, physical effect is heat flux in W/m2.
        For 'overp' consequence type, physical effect is 
        (overpressure, impulse) in Pa and Pa*s, respectively.
    """
    if verbose:
        print(f"Calculating {consequence_type} end state effects...")
    if len(locations) == 0:
        end_state_effects = []
    elif consequence_type == None:
        end_state_effects = [None] * len(locations)
    elif consequence_type == 'thermal':
        end_state_effects = calc_thermal_effects(
            developing_flow=developing_flow,
            locations=locations,
            chem=effects_params['chem'],
            rel_humid=effects_params['rel_humid'],
            verbose=verbose)
    elif consequence_type == 'overp':
        overpressures, impulses = calc_overp_effects(
                developing_flow=developing_flow,
                locations=locations,
                overp_method=effects_params['overp_method'],
                BST_mach_flame_speed=effects_params['bst_flame_speed'],
                TNT_equivalence_factor=effects_params['tnt_factor'],
                verbose=verbose)
        end_state_effects = list(zip(overpressures, impulses))
    elif consequence_type == 'pool':
        overpressures, impulses = calc_pooling_overp_effects(
                developing_flow=developing_flow,
                locations=locations,
                surface=effects_params['surface_spec'],
                overp_method=effects_params['overp_method'],
                BST_mach_flame_speed=effects_params['bst_flame_speed'],
                TNT_equivalence_factor=effects_params['tnt_factor'],
                verbose=verbose)
        end_state_effects = list(zip(overpressures, impulses))
    else:
        consequence_type_error_msg = ('Invalid consequence_type passed.'
                                    + ' Valid consequence_type inputs are'
                                    + ' "None", "thermal", and "overp".')
        raise ValueError(consequence_type_error_msg)
    if verbose:
        print(f"End state {consequence_type} effects:")
        print(end_state_effects)
    return end_state_effects


def plot_effect_positions(effects, effect_label, filename, title,
                          x_locations, z_locations):
    """
    Plots positions colored by effect
    (e.g., heat flux, peak overpressure, or impulse)

    Parameters
    ----------
    effects : array
        Effect values at each position for coloring points

    effect_label : string
        Text label for the effect being plotted

    filename : string
        filename for saving plot

    title : string
        title for plot

    x_locations : array
        x-dimensions of the locations to plot (m)

    z_locations : array
        z-dimensions of the locations to plot (m)
    """
    fig, ax = plt.subplots()

    # Blue square represents leak/release source
    ax.plot(0, 0, 'bs', markersize=8, label='Leak Source')

    # Arrow representing flame direction, does not represent length/width of leak
    if len(x_locations) == 0:
        max_x_distance = 4
    else:
        max_x_distance = max(x_locations)
    ax.arrow(0, 0, max_x_distance/4, 0, head_width=0.7, alpha=1, head_length=0.7, linewidth=0.3, fc='blue', ec='blue')

    # Plot occupant positions, colored by effect
    effect_ln = ax.scatter(x_locations, z_locations, s=36, c=effects, linewidths=0.5, edgecolors='black', cmap = plt.get_cmap('plasma'))

    # Plot formatting, colorbar, and saving
    ax.set_aspect('equal')
    ax.set_xlabel('X (m)')
    ax.set_ylabel('Z (m)')
    ax.set_title(title)
    cb = fig.colorbar(effect_ln)
    cb.set_label(effect_label)
    fig.savefig(filename, bbox_inches='tight')
    plt.close(fig)
