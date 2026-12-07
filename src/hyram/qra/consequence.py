#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

from . import probits


def thermal_consequence(end_state_effect, consequence_params):
    """
    Calculates thermal consequence fatality probability

    Parameters
    ----------
    end_state_effect : float
        Physical response for thermal consequence is heat flux in W/m2

    consequence_params : dict
        Dictionary holding modeling decisions/specifications used to enacted the desired consequence model

        thermal_probit_id : str (item in consequence_params dict)
            String to identify thermal probit to use
            See probits.py for details

        exposure_time : float (item in consequence_params dict)
            Exposure time (seconds) for use in thermal probit

    Returns
    -------
    thermal_fatality_prob : float
        Probability of fatality from thermal effect
    """
    thermal_probit_id = consequence_params['thermal_probit_id']
    heatflux = end_state_effect
    exposure_time = consequence_params['exposure_time']
    thermal_fatality_prob = probits.compute_thermal_fatality_prob(thermal_probit_id,
                                                                  heatflux,
                                                                  exposure_time)
    return thermal_fatality_prob


def overpressure_consequence(end_state_effect, consequence_params):
    """
    Calculates overpressure fatality probability

    Parameters
    ----------
    end_state_effect : float
        Physical responses for overpressure consequence is a pair of values (overp, impulse),
        where overp is the peak overpressure in Pa, and impulse is the impulse in Pa*s

    consequence_params : dict
        Dictionary holding modeling decisions/specifications used to enacted the desired consequence model

        overp_probit_id : str (item in consequence_params dict)
            String to identify thermal probit to use
            See probits.py for details

    Returns
    -------
    overp_fatality_prob : float
        Probability of fatality from overpressure effect
    """
    overp_probit_id = consequence_params['overp_probit_id']
    overpressure, impulse = end_state_effect
    overp_fatality_prob = probits.compute_overpressure_fatality_prob(overp_probit_id,
                                                                     overpressure,
                                                                     impulse)
    return overp_fatality_prob


def calc_event_consequence(consequence_type,
                           end_state_effects,
                           consequence_params,
                           verbose=False):
    """
    Calculate consequence for different consequence types for all locations

    Parameters
    ----------
    consequence_type : str
        Specifies what type of consequence model to use ('thermal', 'overp', or None)

    end_state_effects : list
        Physical responses associated with outcome for each location

    consequence_params : dict
        Dictionary of modeling parameters used with the desired consequence model

    verbose : bool, optional
        Toogle extra output to command line

    Returns
    -------
    consequence_probs : array
        Consequence for each location
    """
    if consequence_type == None:
        return [0.0] * len(end_state_effects)
    elif consequence_type == 'thermal':
        consequence_model =  thermal_consequence
    elif consequence_type == 'overp' or consequence_type == 'pool':
        consequence_model = overpressure_consequence
    else:
        consequence_type_error_msg = ('Invalid consequence_type passed.'
                                    + ' Valid consequence_type inputs are'
                                    + ' "None", "thermal", "overp", and "pool".')
        raise ValueError(consequence_type_error_msg)

    if verbose:
        print(f"Calculating {consequence_type} fatality probabilities...")
    consequence_probs = []
    for end_state_effect in end_state_effects:
        if end_state_effect is None:
            consequence_prob = 0.0
        else:
            consequence_prob = consequence_model(end_state_effect, consequence_params)
        consequence_probs.append(consequence_prob)

    if verbose:
        print(f"Consequence {consequence_type} results:")
        print(consequence_probs)
    return consequence_probs
