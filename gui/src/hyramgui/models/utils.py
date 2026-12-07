"""
Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the GNU General Public License along with HyRAM+.
If not, see https://www.gnu.org/licenses/.

"""
import math

import scipy.constants as constants

from hyram.qra.fault_tree.component import valid_component_categories
from hyram.qra.uq.distributions import ConstantInput, UQMultiInput, UncertainInput
from ..models.enums import LeakSizeType
from ..models.species import species_dict

MACH_PAIRS = {'s0.2': 0.2, 's0.35': 0.35, 's0.7': 0.7, 's1': 1, 's1.4': 1.4, 's2': 2, 's3': 3, 's4': 4, 's5.2': 5.2}


def ignition_band_rows(thresholds, immed, delay, pooling) -> list[dict]:
    """Combine formatted ignition values into release-rate bands."""
    # Probabilities define the bands; thresholds only provide their boundaries.
    band_count = max(len(immed), len(delay), len(pooling))
    rows = []
    for index in range(band_count):
        if not thresholds:
            rate = ''
        elif index == 0:
            rate = f"< {thresholds[0]}"
        elif index <= len(thresholds) - 1:
            rate = f"{thresholds[index - 1]} - {thresholds[index]}"
        else:
            rate = f"≥ {thresholds[-1]}"
        rows.append({
            'rate': rate,
            'immed': immed[index] if index < len(immed) else '',
            'delay': delay[index] if index < len(delay) else '',
            'pooling': pooling[index] if index < len(pooling) else '',
        })
    return rows


def get_phase(gui_val):
    if gui_val in ['gas', 'liquid']:
        return gui_val
    else:
        return None


def create_component_multi_inputs(params) -> list:
    """Creates list of UQMultiInputs for component leak frequencies from prepped state param dict."""
    component_inputs = []

    for key in valid_component_categories:
        n_components = math.ceil(params[f'n_{key}'])
        if n_components <= 0:
            continue

        inputs = [params[f'uq_{key}_{size}'] for size in ('d01', 'd1', '1', '10', '100')]

        # A component the fuel has no leak frequency data for is left empty and preps to
        # None. The form rejects that before an analysis can start, so reaching here with
        # a quantity means something bypassed validation.
        if any(unc_input is None for unc_input in inputs):
            raise ValueError(f'No leak frequency data for {n_components} {key}(s)')

        p_01, p_1, p1, p10, p100 = inputs
        p_01.name = 0.01
        p_1.name = 0.1
        p1.name = 1
        p10.name = 10
        p100.name = 100
        # Names and leak-size values are backend contracts.
        uq_input = UQMultiInput(name=key, quantity=n_components, inputs=[p_01, p_1, p1, p10, p100])
        component_inputs.append(uq_input)

    return component_inputs


def create_dispenser_multi_input(params):

    def _create_failure_input(failure_param, name):
        distr = failure_param['distr']
        if distr == 'beta':
            inp = UncertainInput(name=name, distribution_type='beta', parameters={'a': failure_param['pa'], 'b': failure_param['pb']})
        elif distr == 'ln':
            inp = UncertainInput(name=name, distribution_type='lognormal', parameters={'mu': failure_param['pa'], 'sigma': failure_param['pb']})
        else:
            inp = ConstantInput(name=name, value=failure_param['pa'])
        return inp

    failure_inputs = [
        _create_failure_input(params['nozzle_po'], name='Nozzle, pop-off'),
        _create_failure_input(params['nozzle_ftc'], name='Nozzle, failure to close'),
        _create_failure_input(params['mvalve_ftc'], name='Manual valve, failure to close'),
        _create_failure_input(params['svalve_ftc'], name='Solenoid valves, failure to close'),
        _create_failure_input(params['svalve_ccf'], name='Solenoid valves, common-cause failure'),
        _create_failure_input(params['pvalve_fto'], name='Pressure-relief valve, failure to open'),
        _create_failure_input(params['coupling_ftc'], name='Breakaway coupling, failure to close'),
        _create_failure_input(params['acc_fuel_overp'], name='Accident, overpressure during fueling'),
        _create_failure_input(params['acc_driveoff'], name='Accident, driveoff'),
        ConstantInput(name='num_vehicles', value=params['n_vehicles']),
        ConstantInput(name='daily_fuelings', value=params['n_fuelings']),
        ConstantInput(name='vehicle_days', value=params['n_vehicle_days']),
    ]
    # The backend recognizes this container by name.
    result = UQMultiInput(name='failure_set', inputs=failure_inputs)
    return result


# The occupant position units, in the order the tables store them: display name,
# abbreviation, and multiplier to meters. The stored *index* is the persistence
# contract -- a saved file holds it, and the conversion reads by it -- so the
# selector, the axis headings and the conversion all come from this one table (the
# QML reads it through the app form) and cannot be reordered apart.
OCCUPANT_UNITS = (('Meter', 'm', 1.0),
                  ('Inch', 'in', constants.inch),
                  ('Foot', 'ft', constants.foot),
                  ('Yard', 'yd', constants.yard))
OCCUPANT_UNITS_TO_METERS = [factor for _name, _abbrev, factor in OCCUPANT_UNITS]

# The occupant position distributions, likewise index-stored: display name and the
# backend's distribution key.
OCCUPANT_DISTRIBUTIONS = (('Normal', 'normal'),
                          ('Uniform', 'uniform'),
                          ('Constant', 'constant'))


def release_species(fuel_key: str, concentrations: dict) -> str | dict:
    """Return a canonical backend species name or a mixture composition."""
    species = species_dict.get(fuel_key)
    if species is not None and species.coolprop:
        return species.coolprop
    return concentrations


def occupant_location(row: dict) -> list:
    """One occupant position table row as backend (x, y, z) coordinates in meters."""
    unit = OCCUPANT_UNITS_TO_METERS[row['units']]
    return [row['x'] * unit, row['y'] * unit, row['z'] * unit]


def freeze_occupant_positions(occupant_sets: list, seed: int | None = None) -> list:
    """Draw each occupant group's positions once and return fixed rows.

    This converts distribution-based saved groups into the direct positions required by
    deterministic QRA while preserving the file's seed.
    """
    rows = []
    for occupant_set in occupant_sets:
        quantity = int(occupant_set['occupants'])
        axis_values = {}
        for axis in ('x', 'y', 'z'):
            axis_input = _create_occupant_axis_input(
                axis, occupant_set['units'], occupant_set[f'{axis}d'],
                occupant_set[f'{axis}a'], occupant_set[f'{axis}b'])
            axis_values[axis] = _sample_occupant_axis(axis_input, quantity, seed)

        for i in range(quantity):
            rows.append({
                'descrip': occupant_set['descrip'],
                'hours': occupant_set['hours'],
                'units': 0,  # already converted, so the whole table reads in one unit
                'x': axis_values['x'][i],
                'y': axis_values['y'][i],
                'z': axis_values['z'][i],
            })
    return rows


def _sample_occupant_axis(axis_input, quantity: int, seed) -> list:
    """One draw of an axis for every occupant in a group, in meters.

    Draws as hyram.qra.uq.sampling.RandomStudy does: a shape of (1 sample, group size),
    with the seed handed to the distribution itself rather than to a generator threaded
    through the axes, so a file lands on the positions its own seed describes.

    Values retain full precision because position affects the reported risk.
    """
    if isinstance(axis_input, ConstantInput):
        values = [axis_input.value] * quantity
    else:
        values = axis_input.distribution.rvs(size=(1, quantity), random_state=seed)[0]
    return [float(value) for value in values]


def failure_probability(name: str, data: dict) -> float:
    """The one number a dispenser failure distribution amounts to.

    A beta distribution stands for a count of failures against a count of demands, so
    its mean is the probability it encodes; a lognormal's median is its central value.
    The deterministic form asks for that probability outright, so this serves only the
    save files that carry a distribution instead.
    """
    distr = data['distr']

    if distr == 'beta':
        return float(UncertainInput(name=name, distribution_type='beta',
                                    parameters={'a': data['pa'], 'b': data['pb']}).distribution.mean())
    elif distr == 'ln':
        return float(UncertainInput(name=name, distribution_type='lognormal',
                                    parameters={'mu': data['pa'], 'sigma': data['pb']}).distribution.median())
    else:  # 'ev'
        return float(ConstantInput(name=name, value=data['pa']).value)


def _create_occupant_axis_input(axis, units, distr_index, pa, pb):
    unit = OCCUPANT_UNITS_TO_METERS[units]

    # input distribution values are indexes from the occupant distribution selector
    distr_key = OCCUPANT_DISTRIBUTIONS[distr_index][1]

    if distr_key == 'normal':
        result = UncertainInput(name=axis, distribution_type='normal', parameters={'mean': pa * unit, 'std_deviation': pb * unit})

    elif distr_key == 'uniform':
        result = UncertainInput(name=axis, distribution_type='uniform', parameters={'lower_bound': pa * unit, 'upper_bound': pb * unit})

    else:
        result = ConstantInput(name=axis, value=pa * unit)

    return result


def create_occupant_multi_inputs(occupant_sets):
    occupant_inputs = []
    for occupant_set in occupant_sets:
        x_input = _create_occupant_axis_input('x', occupant_set['units'], occupant_set['xd'], occupant_set['xa'], occupant_set['xb'])
        y_input = _create_occupant_axis_input('y', occupant_set['units'], occupant_set['yd'], occupant_set['ya'], occupant_set['yb'])
        z_input = _create_occupant_axis_input('z', occupant_set['units'], occupant_set['zd'], occupant_set['za'], occupant_set['zb'])

        multi_input = UQMultiInput(name='locations', quantity=occupant_set['occupants'], inputs=[x_input, y_input, z_input])  # 'locations' required by backend

        occupant_inputs.append(multi_input)

    return occupant_inputs


def create_occupant_hours_list(occupant_sets) -> list:
    """Builds a flat per-occupant exposure-hours list spanning all occupant groups.

    The backend merges every 'locations' group into a single occupant list (see
    hyram.qra.uq.get_inputs_per_sample), so the hours list must contain one entry
    per occupant, ordered to match that concatenation: each group's `hours` value
    repeated by its occupant `quantity`, in group order.
    Its length equals total sampled occupant count. Backend uses it only for the
    average-hours -> AIR metric (summed, not position-matched).
    """
    hours_list = []
    for occupant_set in occupant_sets:
        hours_list.extend([occupant_set['hours']] * occupant_set['occupants'])
    return hours_list


def create_ignition_inputs(ignition_data:list):
    """
    Parameters
    ----------
    ignition_data: list
        List of dicts {min, max, immed, delay, pooling}. All values are floats but min/max may be None.
    """
    flow_thresholds = []
    immeds = []
    delays = []
    poolings = []
    for elem in ignition_data:
        if elem['max'] is not None:
            uq_input = ConstantInput(name=len(flow_thresholds)+1, value=elem['max'])
            flow_thresholds.append(uq_input)

        immeds.append(ConstantInput(name=len(immeds)+1, value=elem['immed']))
        delays.append(ConstantInput(name=len(delays)+1, value=elem['delay']))
        poolings.append(ConstantInput(name=len(poolings)+1, value=elem['pooling']))

    flow_uq = UQMultiInput(name='flow_thresholds', inputs=flow_thresholds)
    immed_uq = UQMultiInput(name='immed_ign_probs', inputs=immeds)
    delay_uq = UQMultiInput(name='delayed_ign_probs', inputs=delays)
    pooling_uq = UQMultiInput(name='pooling_ign_probs', inputs=poolings)
    return flow_uq, immed_uq, delay_uq, pooling_uq
