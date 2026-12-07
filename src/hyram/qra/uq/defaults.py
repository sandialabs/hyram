#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

from typing import Union, Optional

from .distributions import ConstantInput, UncertainInput, UQMultiInput
from ..defaults.component_counts import get_component_counts_for_species

default_dispenser_failure_parameters = UQMultiInput(
    name='failure_set',
    inputs=[
        UncertainInput(
            name='Nozzle, pop-off',
            distribution_type='beta',
            parameters={'a': 0.5, 'b': 610415.5}),
        ConstantInput(
            name='Nozzle, failure to close',
            value=0.002),
        ConstantInput(
            name='Manual valve, failure to close',
            value=0.001),
        ConstantInput(
            name='Solenoid valves, failure to close',
            value=0.002),
        ConstantInput(
            name='Solenoid valves, common-cause failure',
            value=0.000127659574468085),
        UncertainInput(
            name='Pressure-relief valve, failure to open',
            distribution_type='lognormal',
            parameters= {'mu': -11.7359368859313, 'sigma': 0.667849415603714}),
        UncertainInput(
            name='Breakaway coupling, failure to close',
            distribution_type='beta',
            parameters={'a': 0.5, 'b': 5031.}),
        UncertainInput(
            name='Accident, overpressure during fueling',
            distribution_type='beta',
            parameters={'a': 3.5, 'b': 310289.5}),
        UncertainInput(
            name='Accident, driveoff',
            distribution_type='beta',
            parameters={'a': 31.5, 'b': 610384.5}),
        ConstantInput(
            name='num_vehicles',
            value=20),
        ConstantInput(
            name='daily_fuelings',
            value=2),
        ConstantInput(
            name='vehicle_days',
            value=250)
    ]
)

default_dispenser_failure_names = [
    param.name for param in default_dispenser_failure_parameters.inputs]


def get_default_leak_freq_dists(
        species:Union[str, dict],
        saturated_phase:Optional[Union[str, None]]=None):
    """
    Get default leak frequency distributions for fuel/phase
    """
    species = species.lower()
    if species in ['h2', 'hydrogen']:
        if saturated_phase in ['gas', 'liquid']:
            default_dists = h2_liq_leak_freq_dists
        else:
            default_dists = h2_gas_leak_freq_dists
    elif species in ['ch4', 'methane']:
        if saturated_phase in ['gas', 'liquid']:
            default_dists = ch4_liq_leak_freq_dists
        else:
            default_dists = ch4_gas_leak_freq_dists
    elif species in ['c3h8', 'propane']:
        if saturated_phase in ['gas', 'liquid']:
            default_dists = c3h8_liq_leak_freq_dists
        else:
            default_dists = c3h8_gas_leak_freq_dists
    else:
        raise ValueError('Species not recognized. Valid entires are ' +
                         "'hydrogen', 'h2', 'methane', 'ch4, 'propane', or 'c3h8.")
    return default_dists


def create_default_component_parameters(
        species:Union[str, dict],
        saturated_phase:Optional[Union[str, None]]=None):
    """
    Generates the default `component_parameters` inputs to
    `qra.uq.evaluate_qra_uq` using the default leak frequency
    values and component counts.

    Parameters
    ----------
    species : str or dict
        Species in question, which is a string for a pure fuel
        (e.g., 'hydrogen' or 'h2') or a dictionary for a mixture
        (e.g., {'h2': 0.1, 'ch4': 0.9})

    saturated_phase : str or None, optional
        State of the fuel. If `None`, gaseous fuel is assumed.
        Default is `None`.

    Returns
    -------
    all_component_details : dict
        All the uncertain parameter details for the default component
        list, ready for input to `qra.uq.evaluate_qra_uq`
    """
    counts = get_component_counts_for_species(species, saturated_phase)
    leak_freqs = get_default_leak_freq_dists(species, saturated_phase)
    default_components = []
    for (name, count) in counts.items():
        default_components.append(
            UQMultiInput(name=name, inputs=leak_freqs[name], quantity=count))
    return default_components


h2_gas_leak_freq_dists = {
    'compressor': [
        UncertainInput(0.01, 'lognormal', {'mu': -2.3053, 'sigma': 0.3018}),
        UncertainInput(0.1, 'lognormal', {'mu': -4.0761, 'sigma': 0.5249}),
        UncertainInput(1, 'lognormal', {'mu': -5.3881, 'sigma': 0.8212}),
        UncertainInput(10, 'lognormal', {'mu': -8.7929, 'sigma': 0.7263}),
        UncertainInput(100, 'lognormal', {'mu': -11.1359, 'sigma': 1.2067}),
    ],
    'vessel': [
        UncertainInput(0.01, 'lognormal', {'mu': -13.4770, 'sigma': 0.7347}),
        UncertainInput(0.1, 'lognormal', {'mu': -13.6410, 'sigma': 0.6387}),
        UncertainInput(1, 'lognormal', {'mu': -14.0512, 'sigma': 0.6203}),
        UncertainInput(10, 'lognormal', {'mu': -14.6144, 'sigma': 0.6041}),
        UncertainInput(100, 'lognormal', {'mu': -15.2732, 'sigma': 0.6156}),
    ],
    'filter': [
        UncertainInput(0.01, 'lognormal', {'mu': -5.9900, 'sigma': 0.6060}),
        UncertainInput(0.1, 'lognormal', {'mu': -6.9800, 'sigma': 0.5850}),
        UncertainInput(1, 'lognormal', {'mu': -7.9600, 'sigma': 0.6260}),
        UncertainInput(10, 'lognormal', {'mu': -8.9500, 'sigma': 0.7180}),
        UncertainInput(100, 'lognormal', {'mu': -9.9400, 'sigma': 0.6740}),
    ],
    'flange': [
        UncertainInput(0.01, 'lognormal', {'mu': -3.9125, 'sigma': 1.4920}),
        UncertainInput(0.1, 'lognormal', {'mu': -6.1191, 'sigma': 1.1345}),
        UncertainInput(1, 'lognormal', {'mu': -8.3252, 'sigma': 2.0541}),
        UncertainInput(10, 'lognormal', {'mu': -10.5327, 'sigma': 0.7208}),
        UncertainInput(100, 'lognormal', {'mu': -12.7385, 'sigma': 1.6925}),
    ],
    'hose': [
        UncertainInput(0.01, 'lognormal', {'mu': -7.4534, 'sigma': 0.3863}),
        UncertainInput(0.1, 'lognormal', {'mu': -8.5011, 'sigma': 0.6050}),
        UncertainInput(1, 'lognormal', {'mu': -8.7103, 'sigma': 0.6106}),
        UncertainInput(10, 'lognormal', {'mu': -8.8001, 'sigma': 0.5901}),
        UncertainInput(100, 'lognormal', {'mu': -9.6934, 'sigma': 0.9836}),
    ],
    'joint': [
        UncertainInput(0.01, 'lognormal', {'mu': -10.2591, 'sigma': 0.2423}),
        UncertainInput(0.1, 'lognormal', {'mu': -12.2703, 'sigma': 0.8727}),
        UncertainInput(1, 'lognormal', {'mu': -11.7538, 'sigma': 0.5333}),
        UncertainInput(10, 'lognormal', {'mu': -11.7961, 'sigma': 0.6073}),
        UncertainInput(100, 'lognormal', {'mu': -11.9590, 'sigma': 0.6600}),
    ],
    'pipe': [
        UncertainInput(0.01, 'lognormal', {'mu': -11.7331, 'sigma': 0.7162}),
        UncertainInput(0.1, 'lognormal', {'mu': -12.5079, 'sigma': 0.7070}),
        UncertainInput(1, 'lognormal', {'mu': -13.8601, 'sigma': 1.2515}),
        UncertainInput(10, 'lognormal', {'mu': -14.5893, 'sigma': 1.1933}),
        UncertainInput(100, 'lognormal', {'mu': -15.7354, 'sigma': 1.8486}),
    ],
    'valve': [
        UncertainInput(0.01, 'lognormal', {'mu': -5.8546, 'sigma': 0.2500}),
        UncertainInput(0.1, 'lognormal', {'mu': -7.4425, 'sigma': 0.4344}),
        UncertainInput(1, 'lognormal', {'mu': -9.8190, 'sigma': 1.1434}),
        UncertainInput(10, 'lognormal', {'mu': -10.6079, 'sigma': 0.6270}),
        UncertainInput(100, 'lognormal', {'mu': -12.2436, 'sigma': 1.3690}),
    ],
    'instrument': [
        UncertainInput(0.01, 'lognormal', {'mu': -7.3800, 'sigma': 0.7100}),
        UncertainInput(0.1, 'lognormal', {'mu': -8.5400, 'sigma': 0.8500}),
        UncertainInput(1, 'lognormal', {'mu': -9.1000, 'sigma': 0.9200}),
        UncertainInput(10, 'lognormal', {'mu': -9.2100, 'sigma': 1.0900}),
        UncertainInput(100, 'lognormal', {'mu': -10.2100, 'sigma': 1.4900}),
    ]
}

h2_liq_leak_freq_dists = {
    'vessel': [
        UncertainInput(0.01, 'lognormal', {'mu': -7.3426, 'sigma': 1.7799}),
        UncertainInput(0.1, 'lognormal', {'mu': -8.8915, 'sigma': 2.5535}),
        UncertainInput(1, 'lognormal', {'mu': -10.4746, 'sigma': 2.0526}),
        UncertainInput(10, 'lognormal', {'mu': -12.0829, 'sigma': 2.7255}),
        UncertainInput(100, 'lognormal', {'mu': -13.6552, 'sigma': 3.1272}),
    ],
    'flange': [
        UncertainInput(0.01, 'lognormal', {'mu': -3.9125, 'sigma': 1.4920}),
        UncertainInput(0.1, 'lognormal', {'mu': -6.1191, 'sigma': 1.1345}),
        UncertainInput(1, 'lognormal', {'mu': -8.3252, 'sigma': 2.0541}),
        UncertainInput(10, 'lognormal', {'mu': -10.5327, 'sigma': 0.7208}),
        UncertainInput(100, 'lognormal', {'mu': -12.7385, 'sigma': 1.6925}),
    ],
    'hose': [
        UncertainInput(0.01, 'lognormal', {'mu': -7.4534, 'sigma': 0.3863}),
        UncertainInput(0.1, 'lognormal', {'mu': -8.5011, 'sigma': 0.6050}),
        UncertainInput(1, 'lognormal', {'mu': -8.7103, 'sigma': 0.6106}),
        UncertainInput(10, 'lognormal', {'mu': -8.8001, 'sigma': 0.5901}),
        UncertainInput(100, 'lognormal', {'mu': -9.6934, 'sigma': 0.9836}),
    ],
    'joint': [
        UncertainInput(0.01, 'lognormal', {'mu': -10.2591, 'sigma': 0.2423}),
        UncertainInput(0.1, 'lognormal', {'mu': -12.2703, 'sigma': 0.8727}),
        UncertainInput(1, 'lognormal', {'mu': -11.7538, 'sigma': 0.5333}),
        UncertainInput(10, 'lognormal', {'mu': -11.7961, 'sigma': 0.6073}),
        UncertainInput(100, 'lognormal', {'mu': -11.9590, 'sigma': 0.6600}),
    ],
    'pipe': [
        UncertainInput(0.01, 'lognormal', {'mu': -11.7331, 'sigma': 0.7162}),
        UncertainInput(0.1, 'lognormal', {'mu': -12.5079, 'sigma': 0.7070}),
        UncertainInput(1, 'lognormal', {'mu': -13.8601, 'sigma': 1.2515}),
        UncertainInput(10, 'lognormal', {'mu': -14.5893, 'sigma': 1.1933}),
        UncertainInput(100, 'lognormal', {'mu': -15.7354, 'sigma': 1.8486}),
    ],
    'valve': [
        UncertainInput(0.01, 'lognormal', {'mu': -5.8546, 'sigma': 0.2500}),
        UncertainInput(0.1, 'lognormal', {'mu': -7.4425, 'sigma': 0.4344}),
        UncertainInput(1, 'lognormal', {'mu': -9.8190, 'sigma': 1.1434}),
        UncertainInput(10, 'lognormal', {'mu': -10.6079, 'sigma': 0.6270}),
        UncertainInput(100, 'lognormal', {'mu': -12.2436, 'sigma': 1.3690}),
    ],
}

ch4_gas_leak_freq_dists = {
    'compressor': [
        UncertainInput(0.01, 'lognormal', {'mu': -1.66, 'sigma': 1.01}),
        UncertainInput(0.1, 'lognormal', {'mu': -3.58, 'sigma': 0.781}),
        UncertainInput(1, 'lognormal', {'mu': -5.50, 'sigma': 0.630}),
        UncertainInput(10, 'lognormal', {'mu': -7.42, 'sigma': 0.588}),
        UncertainInput(100, 'lognormal', {'mu': -9.34, 'sigma': 0.707}),
    ],
    'vessel': [
        UncertainInput(0.01, 'lognormal', {'mu': -3.64, 'sigma': 1.22}),
        UncertainInput(0.1, 'lognormal', {'mu': -4.85, 'sigma': 0.914}),
        UncertainInput(1, 'lognormal', {'mu': -6.07, 'sigma': 0.668}),
        UncertainInput(10, 'lognormal', {'mu': -7.29, 'sigma': 0.568}),
        UncertainInput(100, 'lognormal', {'mu': -8.51, 'sigma': 0.926}),
    ],
    'filter': [
        UncertainInput(0.01, 'lognormal', {'mu': -5.99, 'sigma': 0.606}),
        UncertainInput(0.1, 'lognormal', {'mu': -6.98, 'sigma': 0.585}),
        UncertainInput(1, 'lognormal', {'mu': -7.96, 'sigma': 0.626}),
        UncertainInput(10, 'lognormal', {'mu': -8.95, 'sigma': 0.718}),
        UncertainInput(100, 'lognormal', {'mu': -9.94, 'sigma': 0.674}),
    ],
    'flange': [
        UncertainInput(0.01, 'lognormal', {'mu': -2.44, 'sigma': 1.23}),
        UncertainInput(0.1, 'lognormal', {'mu': -4.74, 'sigma': 0.936}),
        UncertainInput(1, 'lognormal', {'mu': -7.04, 'sigma': 0.708}),
        UncertainInput(10, 'lognormal', {'mu': -9.34, 'sigma': 0.613}),
        UncertainInput(100, 'lognormal', {'mu': -11.6, 'sigma': 0.706}),
    ],
    'hose': [
        UncertainInput(0.01, 'lognormal', {'mu': -10.5, 'sigma': 1.22}),
        UncertainInput(0.1, 'lognormal', {'mu': -9.30, 'sigma': 0.935}),
        UncertainInput(1, 'lognormal', {'mu': -8.15, 'sigma': 0.708}),
        UncertainInput(10, 'lognormal', {'mu': -7.00, 'sigma': 0.612}),
        UncertainInput(100, 'lognormal', {'mu': -5.85, 'sigma': 0.707}),
    ],
    'joint': [
        UncertainInput(0.01, 'lognormal', {'mu': 0.456, 'sigma': 1.05}),
        UncertainInput(0.1, 'lognormal', {'mu': -1.49, 'sigma': 0.819}),
        UncertainInput(1, 'lognormal', {'mu': -3.44, 'sigma': 0.627}),
        UncertainInput(10, 'lognormal', {'mu': -5.39, 'sigma': 0.506}),
        UncertainInput(100, 'lognormal', {'mu': -7.33, 'sigma': 0.574}),
    ],
    'pipe': [
        UncertainInput(0.01, 'lognormal', {'mu': -2.51, 'sigma': 1.24}),
        UncertainInput(0.1, 'lognormal', {'mu': -4.20, 'sigma': 0.946}),
        UncertainInput(1, 'lognormal', {'mu': -5.90, 'sigma': 0.879}),
        UncertainInput(10, 'lognormal', {'mu': -7.60, 'sigma': 0.616}),
        UncertainInput(100, 'lognormal', {'mu': -9.30, 'sigma': 0.881}),
    ],
    'valve': [
        UncertainInput(0.01, 'lognormal', {'mu': -2.97, 'sigma': 1.05}),
        UncertainInput(0.1, 'lognormal', {'mu': -3.92, 'sigma': 0.823}),
        UncertainInput(1, 'lognormal', {'mu': -4.86, 'sigma': 1.44}),
        UncertainInput(10, 'lognormal', {'mu': -5.81, 'sigma': 0.576}),
        UncertainInput(100, 'lognormal', {'mu': -6.75, 'sigma': 1.24}),
    ],
    'instrument': [
        UncertainInput(0.01, 'lognormal', {'mu': -7.28, 'sigma': 0.715}),
        UncertainInput(0.1, 'lognormal', {'mu': -8.11, 'sigma': 0.605}),
        UncertainInput(1, 'lognormal', {'mu': -8.94, 'sigma': 0.551}),
        UncertainInput(10, 'lognormal', {'mu': -9.78, 'sigma': 0.534}),
        UncertainInput(100, 'lognormal', {'mu': -10.6, 'sigma': 0.653}),
    ],
    'exchanger': [
        UncertainInput(0.01, 'lognormal', {'mu': 0.601, 'sigma': 1.31}),
        UncertainInput(0.1, 'lognormal', {'mu': -1.05, 'sigma': 1.00}),
        UncertainInput(1, 'lognormal', {'mu': -2.71, 'sigma': 1.11}),
        UncertainInput(10, 'lognormal', {'mu': -4.36, 'sigma': 0.618}),
        UncertainInput(100, 'lognormal', {'mu': -6.02, 'sigma': 0.933}),
    ],
}

ch4_liq_leak_freq_dists = {
    'vessel': [
        UncertainInput(0.01, 'lognormal', {'mu': -7.6443, 'sigma': 1.1463}),
        UncertainInput(0.1, 'lognormal', {'mu': -8.8817, 'sigma': 2.2191}),
        UncertainInput(1, 'lognormal', {'mu': -10.1486, 'sigma': 1.9222}),
        UncertainInput(10, 'lognormal', {'mu': -11.4202, 'sigma': 2.4219}),
        UncertainInput(100, 'lognormal', {'mu': -12.6988, 'sigma': 3.1816}),
    ],
    'flange': [
        UncertainInput(0.01, 'lognormal', {'mu': -10.0826, 'sigma': 0.7306}),
        UncertainInput(0.1, 'lognormal', {'mu': -10.6980, 'sigma': 1.2105}),
        UncertainInput(1, 'lognormal', {'mu': -11.1787, 'sigma': 2.3964}),
        UncertainInput(10, 'lognormal', {'mu': -11.6591, 'sigma': 2.7634}),
        UncertainInput(100, 'lognormal', {'mu': -12.1601, 'sigma': 2.9150}),
    ],
    'hose': [
        UncertainInput(0.01, 'lognormal', {'mu': -13.3971, 'sigma': 0.7419}),
        UncertainInput(0.1, 'lognormal', {'mu': -11.7497, 'sigma': 0.5645}),
        UncertainInput(1, 'lognormal', {'mu': -10.0943, 'sigma': 4.1882}),
        UncertainInput(10, 'lognormal', {'mu': -8.4524, 'sigma': 0.9343}),
        UncertainInput(100, 'lognormal', {'mu': -6.8075, 'sigma': 3.6381}),
    ],
    'joint': [
        UncertainInput(0.01, 'lognormal', {'mu': 10.4669, 'sigma': 2.1960}),
        UncertainInput(0.1, 'lognormal', {'mu': 6.1666, 'sigma': 1.6594}),
        UncertainInput(1, 'lognormal', {'mu': 1.8652, 'sigma': 1.1464}),
        UncertainInput(10, 'lognormal', {'mu': -2.4345, 'sigma': 0.7068}),
        UncertainInput(100, 'lognormal', {'mu': -6.7363, 'sigma': 0.6198}),
    ],
    'pipe': [
        UncertainInput(0.01, 'lognormal', {'mu': -12.8352, 'sigma': 1.3156}),
        UncertainInput(0.1, 'lognormal', {'mu': -13.4479, 'sigma': 1.4332}),
        UncertainInput(1, 'lognormal', {'mu': -14.0571, 'sigma': 1.1603}),
        UncertainInput(10, 'lognormal', {'mu': -14.6718, 'sigma': 1.3553}),
        UncertainInput(100, 'lognormal', {'mu': -15.2867, 'sigma': 1.8314}),
    ],
    'valve': [
        UncertainInput(0.01, 'lognormal', {'mu': -9.3821, 'sigma': 0.7206}),
        UncertainInput(0.1, 'lognormal', {'mu': -10.0776, 'sigma': 0.9821}),
        UncertainInput(1, 'lognormal', {'mu': -10.7378, 'sigma': 1.1534}),
        UncertainInput(10, 'lognormal', {'mu': -11.3422, 'sigma': 1.9367}),
        UncertainInput(100, 'lognormal', {'mu': -11.9495, 'sigma': 1.9345}),
    ],
    'exchanger': [
        UncertainInput(0.01, 'lognormal', {'mu': -6.0563, 'sigma': 0.9571}),
        UncertainInput(0.1, 'lognormal', {'mu': -7.0191, 'sigma': 1.3035}),
        UncertainInput(1, 'lognormal', {'mu': -8.0347, 'sigma': 1.4167}),
        UncertainInput(10, 'lognormal', {'mu': -9.0535, 'sigma': 2.3068}),
        UncertainInput(100, 'lognormal', {'mu': -10.0834, 'sigma': 1.6190}),
    ],
    'vaporizer': [
        UncertainInput(0.01, 'lognormal', {'mu': -4.8184, 'sigma': 2.5489}),
        UncertainInput(0.1, 'lognormal', {'mu': -3.6464, 'sigma': 1.8695}),
        UncertainInput(1, 'lognormal', {'mu': -2.4760, 'sigma': 1.2243}),
        UncertainInput(10, 'lognormal', {'mu': -1.3037, 'sigma': 0.7074}),
        UncertainInput(100, 'lognormal', {'mu': -0.1328, 'sigma': 0.7068}),
    ],
    'arm': [
        UncertainInput(0.01, 'lognormal', {'mu': -1.6169, 'sigma': 3.0126}),
        UncertainInput(0.1, 'lognormal', {'mu': -4.3987, 'sigma': 2.0841}),
        UncertainInput(1, 'lognormal', {'mu': -7.2019, 'sigma': 1.8945}),
        UncertainInput(10, 'lognormal', {'mu': -10.3173, 'sigma': 1.0339}),
        UncertainInput(100, 'lognormal', {'mu': -12.7037, 'sigma': 3.3875}),
    ],
}

c3h8_gas_leak_freq_dists = {
    'compressor': [
        UncertainInput(0.01, 'lognormal', {'mu': -5.72E+00, 'sigma': 7.44E-01}),
        UncertainInput(0.1, 'lognormal', {'mu': -6.74E+00, 'sigma': 7.14E-01}),
        UncertainInput(1, 'lognormal', {'mu': -7.75E+00, 'sigma': 1.57E+00}),
        UncertainInput(10, 'lognormal', {'mu': -8.77E+00, 'sigma': 7.37E-01}),
        UncertainInput(100, 'lognormal', {'mu': -9.78E+00, 'sigma': 1.87E+00}),
    ],
    'vessel': [
        UncertainInput(0.01, 'lognormal', {'mu': -8.74E+00, 'sigma': 1.02E+00}),
        UncertainInput(0.1, 'lognormal', {'mu': -9.39E+00, 'sigma': 1.77E+00}),
        UncertainInput(1, 'lognormal', {'mu': -1.00E+01, 'sigma': 2.63E+00}),
        UncertainInput(10, 'lognormal', {'mu': -1.07E+01, 'sigma': 2.03E+00}),
        UncertainInput(100, 'lognormal', {'mu': -1.13E+01, 'sigma': 4.19E+00}),
    ],
    'filter': [
        UncertainInput(0.01, 'lognormal', {'mu': -5.99E+00, 'sigma': 6.06E-01}),
        UncertainInput(0.1, 'lognormal', {'mu': -6.98E+00, 'sigma': 5.85E-01}),
        UncertainInput(1, 'lognormal', {'mu': -7.96E+00, 'sigma': 6.26E-01}),
        UncertainInput(10, 'lognormal', {'mu': -8.95E+00, 'sigma': 7.18E-01}),
        UncertainInput(100, 'lognormal', {'mu': -9.94E+00, 'sigma': 6.74E-01}),
    ],
    'flange': [
        UncertainInput(0.01, 'lognormal', {'mu': -1.01E+01, 'sigma': 6.57E-01}),
        UncertainInput(0.1, 'lognormal', {'mu': -1.08E+01, 'sigma': 1.09E+00}),
        UncertainInput(1, 'lognormal', {'mu': -1.16E+01, 'sigma': 2.16E+00}),
        UncertainInput(10, 'lognormal', {'mu': -1.24E+01, 'sigma': 6.45E-01}),
        UncertainInput(100, 'lognormal', {'mu': -1.32E+01, 'sigma': 1.65E+00}),
    ],
    'hose': [
        UncertainInput(0.01, 'lognormal', {'mu': -1.05E+01, 'sigma': 8.37E-01}),
        UncertainInput(0.1, 'lognormal', {'mu': -1.02E+01, 'sigma': 1.42E+00}),
        UncertainInput(1, 'lognormal', {'mu': -9.77E+00, 'sigma': 2.93E+00}),
        UncertainInput(10, 'lognormal', {'mu': -9.39E+00, 'sigma': 1.11E+00}),
        UncertainInput(100, 'lognormal', {'mu': -9.01E+00, 'sigma': 2.20E+00}),
    ],
    'joint': [
        UncertainInput(0.01, 'lognormal', {'mu': -8.86E-02, 'sigma': 2.55E+00}),
        UncertainInput(0.1, 'lognormal', {'mu': -1.83E+00, 'sigma': 1.87E+00}),
        UncertainInput(1, 'lognormal', {'mu': -3.56E+00, 'sigma': 1.22E+00}),
        UncertainInput(10, 'lognormal', {'mu': -5.30E+00, 'sigma': 7.07E-01}),
        UncertainInput(100, 'lognormal', {'mu': -7.04E+00, 'sigma': 7.07E-01}),
    ],
    'pipe': [
        UncertainInput(0.01, 'lognormal', {'mu': -1.20E+01, 'sigma': 1.11E+00}),
        UncertainInput(0.1, 'lognormal', {'mu': -1.25E+01, 'sigma': 1.04E+00}),
        UncertainInput(1, 'lognormal', {'mu': -1.31E+01, 'sigma': 1.79E+00}),
        UncertainInput(10, 'lognormal', {'mu': -1.36E+01, 'sigma': 1.30E+00}),
        UncertainInput(100, 'lognormal', {'mu': -1.41E+01, 'sigma': 1.74E+00}),
    ],
    'valve': [
        UncertainInput(0.01, 'lognormal', {'mu': -9.26E+00, 'sigma': 6.35E-01}),
        UncertainInput(0.1, 'lognormal', {'mu': -9.87E+00, 'sigma': 1.06E+00}),
        UncertainInput(1, 'lognormal', {'mu': -1.05E+01, 'sigma': 2.73E+00}),
        UncertainInput(10, 'lognormal', {'mu': -1.11E+01, 'sigma': 1.16E+00}),
        UncertainInput(100, 'lognormal', {'mu': -1.17E+01, 'sigma': 2.20E+00}),
    ],
    'instrument': [
        UncertainInput(0.01, 'lognormal', {'mu': -7.28E+00, 'sigma': 7.14E-01}),
        UncertainInput(0.1, 'lognormal', {'mu': -8.11E+00, 'sigma': 6.05E-01}),
        UncertainInput(1, 'lognormal', {'mu': -8.94E+00, 'sigma': 5.51E-01}),
        UncertainInput(10, 'lognormal', {'mu': -9.78E+00, 'sigma': 5.35E-01}),
        UncertainInput(100, 'lognormal', {'mu': -1.06E+01, 'sigma': 6.53E-01}),
    ],
    'arm': [
        UncertainInput(0.01, 'lognormal', {'mu': -4.79E+00, 'sigma': 1.23E+00}),
        UncertainInput(0.1, 'lognormal', {'mu': -5.37E+00, 'sigma': 9.37E-01}),
        UncertainInput(1, 'lognormal', {'mu': -5.94E+00, 'sigma': 7.07E-01}),
        UncertainInput(10, 'lognormal', {'mu': -6.51E+00, 'sigma': 6.14E-01}),
        UncertainInput(100, 'lognormal', {'mu': -7.09E+00, 'sigma': 8.80E-01}),
    ],
}

c3h8_liq_leak_freq_dists = c3h8_gas_leak_freq_dists
