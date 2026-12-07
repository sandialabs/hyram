#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

"""Describe the inputs used by a UQ QRA for display in its result page."""

import numpy as np

from hyram.qra.fault_tree.component import valid_component_categories
from hyram.qra.uq.distributions import ConstantInput, UQMultiInput

from ..hygu.utils.helpers import num_text
from . import utils as model_utils
from .enums import (FuelMixType, LeakSizeType, NozzleType, OverpressureProbitModel,
                    OverpressureType, PhaseType, ThermalProbitModel, UqStudyType)
from .units import ThermalConductivity, ThermalDiffusivity


def trunc_lognormal_inputs(uncertain_parameters: list[object]) -> list[str]:
    """Return truncated-lognormal inputs, using their user-facing labels."""
    found = []
    group_counts = {}
    for parameter in uncertain_parameters:
        for label, _unit, _group, uq_input in _labeled_inputs(parameter, group_counts):
            if getattr(uq_input, 'distribution_type', None) == 'trunc_lognormal':
                if label not in found:
                    found.append(label)
    return found


# Shared labels keep the varied and fixed input summaries consistent. Their order
# follows the form.
_INPUT_LABELS = {
    'rel_species': 'Fuel',
    'rel_phase': 'Fluid phase',
    'amb_temp': 'Ambient temperature',
    'amb_pres': 'Ambient pressure',
    'rel_temp': 'Tank fluid temperature',
    'rel_pres': 'Tank fluid pressure',
    'rel_angle': 'Release angle',
    'pipe_inner_diam': 'Pipe inner diameter',
    'nozzle_model': 'Notional nozzle model',
    'discharge_coeff': 'Discharge coefficient',
    'rel_humid': 'Relative humidity',
    'detection_credit': 'Gas detection credit',
    'exposure_time': 'Exposure time',
    'overp_method': 'Overpressure method',
    'bst_flame_speed': 'BST Mach flame speed',
    'tnt_factor': 'TNT equivalence factor',
    'thermal_probit_id': 'Thermal probit model',
    'overp_probit_id': 'Overpressure probit model',
}

# Standard backend units; dimensionless inputs have no entry.
_INPUT_UNITS = {
    'amb_temp': 'K', 'rel_temp': 'K',
    'amb_pres': 'Pa', 'rel_pres': 'Pa',
    'rel_angle': 'rad',
    'pipe_inner_diam': 'm',
    'exposure_time': 's',
}

_IGNITION_LABELS = {
    'flow_thresholds': 'Ignition flow threshold',
    'immed_ign_probs': 'Immediate ignition probability',
    'delayed_ign_probs': 'Delayed ignition probability',
    'pooling_ign_probs': 'Pooling ignition probability',
}

# The backend's distribution keys, spelled as the form spells them.
_DISTR_LABELS = {
    'normal': 'Normal', 'trunc_normal': 'Normal (Trunc)',
    'lognormal': 'Lognormal', 'trunc_lognormal': 'Lognormal (Trunc)',
    'uniform': 'Uniform', 'beta': 'Beta',
}

_PARAM_LABELS = {
    'value': 'value', 'mean': 'mean', 'std_deviation': 'std. dev.',
    'mu': 'mu', 'sigma': 'sigma', 'a': 'alpha', 'b': 'beta',
    'lower_bound': 'lower', 'upper_bound': 'upper',
}

# How a study's sampling method is named where it appears mid-sentence, so the acronym
# keeps its capitals wherever the phrase is used.
STUDY_TYPE_LABELS = {UqStudyType.random: 'random sampling',
                     UqStudyType.lhs: 'Latin hypercube (LHS)'}


def _format_param(value: object) -> str:
    """A distribution parameter as the input echo should show it.

    Parameters range from leak diameters in millimeters to lognormal mu values around
    -14, so neither fixed-point nor exponential reads well for all of them; %g switches
    at the point where one stops being legible.
    """
    if value is None:
        return 'none'
    try:
        return num_text(float(value), '.6g')
    except (TypeError, ValueError):
        return str(value)


# Match the deterministic result page's headings and order.
GROUP_SYSTEM = 'System Description'
GROUP_OCCUPANTS = 'Occupants'
GROUP_LEAK_FREQS = 'Annual Leak Frequencies'
GROUP_OVERRIDES = 'Release Frequency Overrides'
GROUP_DISPENSER = 'Dispenser Failure Probabilities'
GROUP_CONSEQUENCE = 'Consequence Models'
GROUP_POOL = 'Pool Surface'
GROUP_IGNITION = 'Ignition Probabilities'

STATIC_INPUT_GROUP_ORDER = (
    GROUP_SYSTEM, GROUP_OCCUPANTS, GROUP_LEAK_FREQS, GROUP_OVERRIDES,
    GROUP_DISPENSER, GROUP_CONSEQUENCE, GROUP_POOL, GROUP_IGNITION,
)

# The failure set includes throughput values as well as failure probabilities.
_DISPENSER_COUNT_LABELS = {
    'num_vehicles': 'Number of vehicles',
    'daily_fuelings': 'Number of fuelings / vehicle / day',
    'vehicle_days': 'Number of vehicle operating days',
}

_INPUT_GROUPS = {
    'exposure_time': GROUP_CONSEQUENCE,
    'overp_method': GROUP_CONSEQUENCE,
    'bst_flame_speed': GROUP_CONSEQUENCE,
    'tnt_factor': GROUP_CONSEQUENCE,
    'thermal_probit_id': GROUP_CONSEQUENCE,
    'overp_probit_id': GROUP_CONSEQUENCE,
}


def _describe_input(label: str, unit: str, uq_input: object,
                    group: str = GROUP_SYSTEM) -> dict[str, object]:
    """Describe one sampled or constant study input."""
    constant = isinstance(uq_input, ConstantInput)
    if constant:
        distribution = 'Deterministic'
        params = {'value': uq_input.value}
    else:
        distribution = _DISTR_LABELS.get(uq_input.distribution_type,
                                         uq_input.distribution_type)
        # loc/scale are scipy's own defaults for a beta, not something the form asked
        # for; showing them reads as input the user supplied.
        params = {name: value for name, value in uq_input.parameters.items()
                  if name not in ('loc', 'scale')}
    return {
        'label': label,
        'distribution': distribution,
        'parameters': ', '.join(f"{_PARAM_LABELS.get(name, name)} = {_format_param(value)}"
                                for name, value in params.items()),
        'unit': unit,
        'constant': constant,
        # What a fixed-input row shows in place of a distribution and its parameters.
        'value': _format_param(uq_input.value) if constant else '',
        # Which heading the fixed-input echo files this under. Carried on every row,
        # constant or not, so the two echoes agree on where an input belongs.
        'group': group,
    }


def _labeled_inputs(variable: object,
                    group_counts: dict[str, int]) -> list[tuple[str, str, str, object]]:
    """Expand a study variable into labeled inputs, updating occupant numbering."""
    name = variable.name
    if not isinstance(variable, UQMultiInput):
        return [(_INPUT_LABELS.get(name, name), _INPUT_UNITS.get(name, ''),
                 _INPUT_GROUPS.get(name, GROUP_SYSTEM), variable)]

    if name in valid_component_categories:
        return [(f"{name.capitalize()} ({_format_param(sub.name)}% leak)", '',
                 GROUP_LEAK_FREQS, sub) for sub in variable.inputs]

    if name.startswith('locations'):
        index = group_counts.get('locations', 0)
        group_counts['locations'] = index + 1
        return [(f"Occupant group {index + 1} position ({sub.name})", 'm',
                 GROUP_OCCUPANTS, sub) for sub in variable.inputs]

    if name == 'failure_set':
        # The set carries the dispenser's throughput alongside its failure probabilities.
        # Those three are neither failures nor probabilities, and the backend's own names
        # for them are not what the form calls them.
        return [(_DISPENSER_COUNT_LABELS[sub.name], '', GROUP_SYSTEM, sub)
                if sub.name in _DISPENSER_COUNT_LABELS
                else (f"Dispenser: {sub.name}", '', GROUP_DISPENSER, sub)
                for sub in variable.inputs]

    if name in _IGNITION_LABELS:
        unit = 'kg/s' if name == 'flow_thresholds' else ''
        return [(f"{_IGNITION_LABELS[name]} (band {position + 1})", unit,
                 GROUP_IGNITION, sub)
                for position, sub in enumerate(variable.inputs)]

    return [(f"{name} ({sub.name})", '', GROUP_SYSTEM, sub) for sub in variable.inputs]


def _describe_study_inputs(variables: list[object]) -> list[dict[str, object]]:
    """Every input the study was built with, sampled or not, in study order."""
    rows = []
    group_counts = {}
    for variable in variables:
        for label, unit, group, uq_input in _labeled_inputs(variable, group_counts):
            rows.append(_describe_input(label, unit, uq_input, group))
    return rows


def describe_uncertain_parameters(variables: list[object]) -> list[dict[str, object]]:
    """Describe inputs the built study varies, excluding constant distributions."""
    return [{key: value for key, value in row.items()
             if key not in ('constant', 'value', 'group')}
            for row in _describe_study_inputs(variables) if not row['constant']]


def describe_constant_parameters(variables: list[object]) -> list[dict[str, object]]:
    """Describe study variables held constant, shaped like other fixed inputs."""
    return [{'label': row['label'], 'value': row['value'], 'unit': row['unit'],
             'group': row['group']}
            for row in _describe_study_inputs(variables) if row['constant']]


# Where a value is a key into one of the form's choice lists rather than a number.
_STATIC_CHOICES = {
    'nozzle_model': NozzleType,
    'overp_method': OverpressureType,
    'thermal_probit_id': ThermalProbitModel,
    'overp_probit_id': OverpressureProbitModel,
}


def _choice_label(choices: object, key: object) -> str:
    """A choice key as the form spells it, or the key itself if it is not one."""
    try:
        return choices.labels[choices.index(key)]
    except (AttributeError, ValueError):
        return str(key)


def _format_species(species: object) -> str:
    """Format a pure species or blend as the form names it."""
    if isinstance(species, dict):
        return ', '.join(f"{name} {_format_param(fraction)}"
                         for name, fraction in species.items())
    return _choice_label(FuelMixType, species)


def describe_static_parameters(static_parameters: dict) -> list[dict[str, object]]:
    """Describe fixed inputs used by every sample.

    Ignition probabilities are omitted because the study variables override every band.
    """
    params = static_parameters
    rows = []

    def add(label: str, value: object, unit: str = '',
            group: str = GROUP_SYSTEM) -> None:
        rows.append({'label': label, 'value': value, 'unit': unit, 'group': group})

    # A phase of None is the form's "Fluid" rather than a missing input, so it is
    # spelled out here instead of being skipped with the other empties below.
    if 'rel_phase' in params:
        add(_INPUT_LABELS['rel_phase'],
            _choice_label(PhaseType, params['rel_phase'] or PhaseType.fluid))

    for key, label in _INPUT_LABELS.items():
        if key == 'rel_phase' or key not in params or params[key] is None:
            continue
        # Only one of these two describes the run; the other is whatever the form was
        # left showing for a method it did not use.
        if key == 'bst_flame_speed' and params.get('overp_method') != OverpressureType.bst:
            continue
        if key == 'tnt_factor' and params.get('overp_method') != OverpressureType.tnt:
            continue

        value = params[key]
        if key == 'rel_species':
            text = _format_species(value)
        elif key in _STATIC_CHOICES:
            text = _choice_label(_STATIC_CHOICES[key], value)
        else:
            text = _format_param(value)
        add(label, text, _INPUT_UNITS.get(key, ''),
            _INPUT_GROUPS.get(key, GROUP_SYSTEM))

    # An unchoked run replaces the calculated flow for one leak size only.
    for index, rate in enumerate(params.get('mass_flow_rates') or []):
        if rate is not None:
            add(f"Mass flow rate ({LeakSizeType.labels[index]})", _format_param(rate),
                'kg/s')

    # A leak frequency the user gave outright, in place of the one the fault tree
    # would have computed. Absent unless it was overridden.
    for index, override in enumerate(params.get('ft_overrides') or []):
        if override is not None:
            add(f"Leak frequency override ({LeakSizeType.labels[index]})",
                _format_param(override), '/yr', GROUP_OVERRIDES)

    # Occupant positions are sampled but the hours they stand there are not, and the
    # hours are what turns a fatality count into the AIR metric. One row whatever the
    # group count, since the list is per occupant and repeats within a group.
    hours = params.get('occupant_hours') or []
    if hours:
        distinct = sorted(set(hours))
        text = (_format_param(distinct[0]) if len(distinct) == 1
                else ', '.join(_format_param(hour) for hour in distinct))
        add(f"Occupant exposure hours ({len(hours)} occupants)", text, 'h',
            GROUP_OCCUPANTS)

    surface = params.get('pool_surface_spec')
    if surface is not None:
        add('Thermal conductivity',
            _format_param(getattr(surface, 'thermal_conductivity', None)), ThermalConductivity.display_units[0],
            GROUP_POOL)
        add('Thermal diffusivity',
            _format_param(getattr(surface, 'thermal_diffusivity', None)), ThermalDiffusivity.display_units[0],
            GROUP_POOL)
        add('Temperature', _format_param(getattr(surface, 'temperature', None)), 'K',
            GROUP_POOL)

    return rows


def describe_ignition_bands(variables: list[object]) -> list[dict[str, object]]:
    """Describe the study's ignition inputs by release-rate band."""
    by_name = {variable.name: variable for variable in variables
               if isinstance(variable, UQMultiInput) and variable.name in _IGNITION_LABELS}
    if not by_name:
        return []

    def cell(name: str, index: int) -> str:
        variable = by_name.get(name)
        if variable is None or index >= len(variable.inputs):
            return ''
        entry = variable.inputs[index]
        return (_format_param(entry.value) if isinstance(entry, ConstantInput)
                else 'varies')

    def column(name: str) -> list[str]:
        variable = by_name.get(name)
        return [cell(name, index)
                for index in range(len(variable.inputs) if variable is not None else 0)]

    return model_utils.ignition_band_rows(
        thresholds=column('flow_thresholds'),
        immed=column('immed_ign_probs'),
        delay=column('delayed_ign_probs'),
        pooling=column('pooling_ign_probs'))


def group_static_rows(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    """Group fixed inputs in page order, excluding the separate ignition table."""
    by_group = {}
    for row in rows:
        group = row.get('group') or GROUP_SYSTEM
        if group == GROUP_IGNITION:
            continue
        by_group.setdefault(group, []).append(
            {key: value for key, value in row.items() if key != 'group'})

    ordered = [{'group': group, 'rows': by_group.pop(group)}
               for group in STATIC_INPUT_GROUP_ORDER if group in by_group]
    # Anything filed under a heading this build does not know about still gets shown,
    # after the ones it does, rather than disappearing from the echo.
    ordered.extend({'group': group, 'rows': group_rows}
                   for group, group_rows in by_group.items())
    return ordered


def _sample_leaves(value, path=()):
    """Flatten evaluated scalar, component, ignition, and occupant coordinates."""
    if isinstance(value, dict):
        for key, item in value.items():
            yield from _sample_leaves(item, path + (str(key),))
    elif isinstance(value, (list, tuple, np.ndarray)):
        for index, item in enumerate(value):
            yield from _sample_leaves(item, path + (index,))
    else:
        yield path, None if value is None else float(value)


def _sample_label(path):
    name, *parts = path
    if name == 'locations' and len(parts) == 2:
        return f'Occupant {parts[1] + 1} {parts[0].upper()}', 'm'
    if name in valid_component_categories and parts:
        instance = f' {parts[1] + 1}' if len(parts) > 1 else ''
        return f'{name.capitalize()}{instance} ({parts[0]}% leak)', '/yr'
    label = _INPUT_LABELS.get(name, _IGNITION_LABELS.get(name, name.replace('_', ' ').capitalize()))
    suffix = ' / '.join(str(part + 1) if isinstance(part, int) else str(part).replace('_', ' ')
                        for part in parts)
    unit = 'kg/s' if name == 'flow_thresholds' else _INPUT_UNITS.get(name, '')
    return label + (' / ' + suffix if suffix else ''), unit


def sampled_columns(inputs_per_sample):
    """Retain the actual draws in compact columns without evaluating more results."""
    flattened = [dict(_sample_leaves(sample)) for sample in inputs_per_sample]
    paths = dict.fromkeys(path for sample in flattened for path in sample)
    columns = []
    for path in paths:
        label, unit = _sample_label(path)
        columns.append({'label': label, 'unit': unit,
                        'values': [sample.get(path) for sample in flattened]})
    return columns


def sampled_value_rows(columns, index):
    """Format one input's draws with one-based sample numbers for display."""
    if not 0 <= index < len(columns):
        return []
    column = columns[index]
    return [{'sample': number, 'value': '-' if value is None else num_text(value, '.12g'),
             'unit': column['unit']}
            for number, value in enumerate(column['values'], start=1)]
