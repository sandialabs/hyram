#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import logging
import warnings
from copy import deepcopy
import numpy as np

from hyram.qra.defaults import get_default_leak_frequencies
from hyram.qra.fault_tree.component import valid_component_categories
from hyram.qra.uq.defaults import get_default_leak_freq_dists
from ..hygu.models.fields import ChoiceField, BoolField, IntField, StringField, NumField, NumListField, FieldBase

from .. import app_settings
from ..hygu.models.models import ModelBase
from ..hygu.utils.helpers import hround, InputStatus, ValidationResponse
from ..hygu.utils.units_of_measurement import (Distance, SmallDistance, Temperature, Fractional, MassFlow, Angle,
                                                 UNIT_TYPES_DICT, UNIT_TYPES_LIST)
from . import phys_api
from . import utils
from hyram.phys._utils import PhysicsWarning

from .enums import (FuelMixType, NozzleType, PhaseType, LeakSizeType, OverpressureType, MachSpeed,
                    ThermalProbitModel, OverpressureProbitModel, FailureDistribution, PoolModel,
                    UqStudyType)
from .fields import DistributionField, HyUncertainField
from .units import Pressure, Time, Area, Volume, Density, Mass, ThermalConductivity, ThermalDiffusivity
from .species import species_dict, hydrogen, methane, propane, nitrogen, co2, ethane, nbutane, isobutane, npentane, isopentane, nhexane, blend
from ..hygu.utils.distributions import Distributions

log = logging.getLogger(app_settings.APPNAME)

# Field-name suffixes for the five leak sizes, in the order the backend expects them
# (0.01%, 0.1%, 1%, 10%, 100%).
LEAK_SIZE_SLUGS = ['d01', 'd1', '1', '10', '100']

# The same five leak sizes as a reader sees them. Component fields all carry their
# component's name as their label ("Compressor" five times over), so anything listing
# them needs the leak size to tell one from the next.
LEAK_SIZE_LABELS = dict(zip(LEAK_SIZE_SLUGS, ['0.01%', '0.1%', '1%', '10%', '100%']))

# Add custom unit options before defaults
global UNIT_TYPES_DICT
global UNIT_TYPES_LIST
for elem in [Pressure, Time, Area, Volume, Density, Mass, ThermalConductivity, ThermalDiffusivity]:
    UNIT_TYPES_DICT[elem.label] = elem
    UNIT_TYPES_LIST.insert(0, elem)


class State(ModelBase):
    """Representation of analysis parameter data.

    Attributes
    ----------
    pipe_diam : IntField
        Pipe outer diameter.
    seed : IntField
        Random seed.

    Notes
    -----
    Same state object can back multiple analysis form types.

    """
    pipe_diam: IntField
    seed: IntField

    # intermediate calculations
    _intermed_in_progress: bool = False

    # signal controller for conc_change update -> leak freq updates on field change
    _sync_conc_and_freqs: bool = True

    # automatically update fuel-specific parameters when relevant fields change
    _sync_fuel_params: bool = True

    etk_blowdown_plot: str = ""

    # plume results
    plume_plot: str
    plume_out_flow: float
    plume_contour_dicts: list

    # jet flame data/results
    jet_flame_points: list
    jet_flux_plot: str
    jet_temp_plot: str
    jet_mass_flow: float = None
    jet_srad: float = None
    jet_visible_len: float = None
    jet_radiant_frac: float = None
    jet_flux_data: [dict] = []

    # UO data/results
    uo_points: list
    uo_results: dict

    # Accumulation results
    acc_pressure_plot: str = ""
    acc_flam_plot: str = ""
    acc_layer_plot: str = ""
    acc_traj_plot: str = ""
    acc_flow_plot: str = ""
    acc_data_dicts: list = []
    # None rather than -1, like every other result here: -1 was a stand-in for "not
    # computed" that nothing tested for, so it reached the page as a literal -1.00 Pa.
    acc_max_overp: float | None = None
    acc_overp_t: float | None = None

    pooling_results: dict = {}

    # Two descriptions of the same people, one per QRA form, and deliberately not the
    # same shape. The UQ analysis places groups of occupants by distribution
    # (occupant_data); the deterministic one stands each occupant somewhere
    # (occupant_positions).
    occupant_data: list
    occupant_positions: list
    ignition_data: list

    # QRA results
    qra_results: dict = {}

    # _is_silent = False  # whether to trigger change events

    def __init__(self):
        """Initializes parameter values and history tracking. """
        super().__init__()
        self._history_reference = None
        self._history_transition = False

        rint = np.random.randint(10**(7-1), 10**7-1 + 1)
        self.seed = IntField('Random seed', slug='seed', value=rint)

        # Neither concentrations nor fuel_mix take precedence. e.g. user might select fuel mix directly, or might adjust conc in table.
        # Their values should correspond to one another and only be set by shared_state interaction or save/load.
        self.fuel_mix = ChoiceField('Fuel', choices=FuelMixType, value=FuelMixType.h2)
        self.conc_h2 = NumField(hydrogen.name, slug=hydrogen.key, unit=Fractional.p, value=100, min_value=0, max_value=100)
        self.conc_ch4 = NumField(methane.name, slug=methane.key, unit=Fractional.p, value=0, min_value=0, max_value=100)
        self.conc_pro = NumField(propane.name, slug=propane.key, unit=Fractional.p, value=0, min_value=0, max_value=100)
        self.conc_n2 = NumField(nitrogen.name, slug=nitrogen.key, unit=Fractional.p, value=0, min_value=0, max_value=100)
        self.conc_co2 = NumField(co2.name,slug=co2.key, unit=Fractional.p, value=0, min_value=0, max_value=100)
        self.conc_eth = NumField(ethane.name, slug=ethane.key, unit=Fractional.p, value=0, min_value=0, max_value=100)
        self.conc_nbu = NumField(nbutane.name, slug=nbutane.key, unit=Fractional.p, value=0, min_value=0, max_value=100)
        self.conc_isb = NumField(isobutane.name, slug=isobutane.key, unit=Fractional.p, value=0, min_value=0, max_value=100)
        self.conc_npe = NumField(npentane.name, slug=npentane.key, unit=Fractional.p, value=0, min_value=0, max_value=100)
        self.conc_isp = NumField(isopentane.name, slug=isopentane.key, unit=Fractional.p, value=0, min_value=0, max_value=100)
        self.conc_nhx = NumField(nhexane.name, slug=nhexane.key, unit=Fractional.p, value=0, min_value=0, max_value=100)

        self.fuels = [self.conc_h2, self.conc_ch4, self.conc_pro, self.conc_n2, self.conc_co2, self.conc_eth,
                      self.conc_nbu, self.conc_isb, self.conc_npe, self.conc_isp, self.conc_nhx]

        self.nozzle = ChoiceField('Notional nozzle model', slug='nozzle', choices=NozzleType, value=NozzleType.yuc)
        self.rel_phase = ChoiceField('Fluid phase', choices=PhaseType, value=PhaseType.fluid)
        self.rel_p_abs = BoolField('Fluid pressure is absolute', value=True)
        self.rel_t = NumField('Tank fluid temperature', slug='rel_t', unit=Temperature.k, value=288, min_value=-np.inf)
        self.rel_p = NumField('Tank fluid pressure', slug='rel_p', unit=Pressure.mpa, value=35)

        self.amb_p = NumField('Ambient pressure', slug='amb_p', unit=Pressure.mpa, value=0.101325)
        self.amb_t = NumField('Ambient temperature', slug='amb_t', unit=Temperature.k, value=288, min_value=-np.inf)
        self.discharge = NumField('Discharge coefficient', slug='discharge', value=1, min_value=0, max_value=1)

        self.leak_d = NumField('Leak diameter', slug='leak_d', unit=SmallDistance.mm, value=3.56)
        # A full turn is the limit. Limits are given in the field's own unit (degrees here)
        # and converted to standard units on the way in, as the value is.
        self.rel_angle = NumField('Release angle', slug='rel_angle', unit=Angle.deg, value=0,
                                  min_value=0, max_value=360)

        self.plume_plot_title = StringField('Plot title', slug='plume_plot_title', value="Mole Fraction of Leak")
        self.mole_contours = NumListField('Mole fraction contours', slug='mole_contours', value=[0.04])
        self.plume_mass_flow = NumField('Fluid mass flow rate (unchoked)', slug='plume_mass_flow', unit=MassFlow.kgs,
                                        value=None)
        self.plume_auto_limits = BoolField('Automatically set plot limits', slug='plume_auto_limits', value=True)
        self.plume_xmin = NumField('Minimum X value', slug='plume_xmin', unit=Distance.m, value=-2.5, min_value=-np.inf)
        self.plume_xmax = NumField('Maximum X value', slug='plume_xmax', unit=Distance.m, value=2.5, min_value=-np.inf)
        self.plume_ymin = NumField('Minimum Y value', slug='plume_ymin', unit=Distance.m, value=0, min_value=-np.inf)
        self.plume_ymax = NumField('Maximum Y value', slug='plume_ymax', unit=Distance.m, value=10, min_value=-np.inf)
        self.plume_mole_min = NumField('Mole fraction minimum', slug='plume_mole_min', value=0, unit=Fractional.fr)
        self.plume_mole_max = NumField('Mole fraction maximum', slug='plume_mole_max', value=0.1, unit=Fractional.fr)

        # Accumulation
        self.is_blowdown = BoolField('Release type', slug='is_blowdown', value=True)
        self.rel_h = NumField('Release height', slug='rel_h', unit=Distance.m, value=0)
        self.enclosure_h = NumField('Enclosure height', slug='enclosure_h', unit=Distance.m, value=2.72)
        self.floor_ceil_a = NumField('Floor/ceiling area', slug='floor_ceil_a', unit=Area.m2, value=16.72216)
        self.rel_wall_dist = NumField('Distance from release to wall', slug='rel_wall_dist', unit=Distance.m, value=2.1255)
        self.ceil_xarea = NumField('Vent 1 (ceiling ) cross-sectional area', slug='ceil_xarea', unit=Area.m2, value=0.090792)
        self.ceil_h = NumField('Vent 1 (ceiling) height from floor', slug='ceil_h', unit=Distance.m, value=2.42)
        self.floor_xarea = NumField('Vent 2 (floor) cross-sectional area', slug='floor_xarea', unit=Area.m2, value=0.00762)
        self.floor_h = NumField('Vent 2 (floor) height from floor', slug='floor_h', unit=Distance.m, value=0.044)
        self.tank_v = NumField('Tank volume', slug='tank_v', unit=Volume.m3, value=0.00363)
        self.vent_flow = NumField('Vent volumetric flow rate', slug='vent_flow', value=0)
        self.out_ts = NumListField('Output pressures at these times', slug='out_ts', unit=Time.sec,
                                   value=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26,
                                          27, 28, 29, 29.5])
        self.t_max = NumField('Maximum time', slug='t_max', unit=Time.sec, value=30.0)
        self.do_p_lines = BoolField('Draw horizontal lines at specified pressures', slug='do_p_lines', value=False)
        self.line_ps = NumListField('Pressures to mark', slug='line_ps', unit=Pressure.kpa, value=[13.8, 15, 55.2])

        self.do_p_ts = BoolField('Mark specified pressure/time intersections', slug='do_p_ts', value=False)
        self.pair_ts = NumListField('Times', slug='pair_ts', unit=Time.sec, value=[1, 15, 20])
        self.pair_ps = NumListField('Pressures', slug='pair_ps', unit=Pressure.kpa, value=[13.8, 15, 55.2])

        # === FLAME Inputs ===
        self.flame_contours = NumListField('Contour levels (kW/m<sup>2</sup>)', slug='flame_contours', value=[1.577, 4.732, 25.237])
        self.flame_auto_limits = BoolField('Automatically set plot limits', slug='flame_auto_limits', value=True)
        self.heat_xmin = NumField('Heat flux X min', slug='heat_xmin', unit=Distance.m, value=-5, min_value=-np.inf)
        self.heat_xmax = NumField('Heat flux X max', slug='heat_xmax', unit=Distance.m, value=15, min_value=-np.inf)
        self.heat_ymin = NumField('Heat flux Y min', slug='heat_ymin', unit=Distance.m, value=-10, min_value=-np.inf)
        self.heat_ymax = NumField('Heat flux Y max', slug='heat_ymax', unit=Distance.m, value=10, min_value=-np.inf)
        self.heat_zmin = NumField('Heat flux Z min', slug='heat_zmin', unit=Distance.m, value=-10, min_value=-np.inf)
        self.heat_zmax = NumField('Heat flux Z max', slug='heat_zmax', unit=Distance.m, value=10, min_value=-np.inf)
        self.temp_xmin = NumField('Temperature X min', slug='temp_xmin', unit=Distance.m, value=-5, min_value=-np.inf)
        self.temp_xmax = NumField('Temperature X max', slug='temp_xmax', unit=Distance.m, value=15, min_value=-np.inf)
        self.temp_ymin = NumField('Temperature Y min', slug='temp_ymin', unit=Distance.m, value=-10, min_value=-np.inf)
        self.temp_ymax = NumField('Temperature Y max', slug='temp_ymax', unit=Distance.m, value=10, min_value=-np.inf)

        self.jet_flame_points_units = 0
        self.uo_points_units = 0
        self.jet_flame_points = [
            (0.01, 1, 0.01),
            (0.5, 1, 0.5),
            (1, 1, 0.5),
            (2, 2, 1),
            (2.5, 1, 1),
            (5, 2, 1),
            (10, 2, 0.5),
            (15, 2, 0.5),
            (25, 2, 1),
            (40, 2, 2),
        ]

        # === Unconfined Overpressure Inputs ===
        self.uo_overp_contours = NumListField('Overpressure contours', slug='uo_overp_contours', value=[7, 13.7, 20.7])
        self.uo_impulse_contours = NumListField('Impulse contours', slug='uo_impulse_contours', value=[0.13, 0.18, 0.27])
        self.uo_auto_limits = BoolField('Automatically set plot limits', slug='uo_auto_limits', value=True)
        self.uo_overp_xmin = NumField('Overpressure X min', slug='uo_overp_xmin', unit=Distance.m, value=-35, min_value=-np.inf)
        self.uo_overp_xmax = NumField('Overpressure X max', slug='uo_overp_xmax', unit=Distance.m, value=35, min_value=-np.inf)
        self.uo_overp_ymin = NumField('Overpressure Y min', slug='uo_overp_ymin', unit=Distance.m, value=0, min_value=-np.inf)
        self.uo_overp_ymax = NumField('Overpressure Y max', slug='uo_overp_ymax', unit=Distance.m, value=35, min_value=-np.inf)
        self.uo_overp_zmin = NumField('Overpressure Z min', slug='uo_overp_zmin', unit=Distance.m, value=-35, min_value=-np.inf)
        self.uo_overp_zmax = NumField('Overpressure Z max', slug='uo_overp_zmax', unit=Distance.m, value=35, min_value=-np.inf)
        self.uo_impulse_xmin = NumField('Impulse X min', slug='uo_impulse_xmin', unit=Distance.m, value=-2, min_value=-np.inf)
        self.uo_impulse_xmax = NumField('Impulse X max', slug='uo_impulse_xmax', unit=Distance.m, value=4.5, min_value=-np.inf)
        self.uo_impulse_ymin = NumField('Impulse Y min', slug='uo_impulse_ymin', unit=Distance.m, value=0, min_value=-np.inf)
        self.uo_impulse_ymax = NumField('Impulse Y max', slug='uo_impulse_ymax', unit=Distance.m, value=3, min_value=-np.inf)
        self.uo_impulse_zmin = NumField('Impulse Z min', slug='uo_impulse_zmin', unit=Distance.m, value=-3, min_value=-np.inf)
        self.uo_impulse_zmax = NumField('Impulse Z max', slug='uo_impulse_zmax', unit=Distance.m, value=3, min_value=-np.inf)

        self.uo_points = [
            (1, 0, 1),
            (2, 0, 2),
        ]

        # === Physics Pooling ===
        self.pool_conductivity = NumField('Surface thermal conductivity', slug='pool_conductivity',
                                          unit=ThermalConductivity.w_mk, value=1.4)
        self.pool_diffusivity = NumField('Surface thermal diffusivity', slug='pool_diffusivity',
                                         unit=ThermalDiffusivity.m2_s, value=2.2e-5)
        self.pool_t_init = NumField('Surface initial temperature', slug='pool_t_init',
                                    unit=Temperature.k, value=273)
        self.pool_flow = NumField('Cryogen mass flow rate', slug='pool_mass_flow',
                                  unit=MassFlow.kgs, value=0.69)
        self.pool_r_inflow = NumField('Inflow radius', slug='pool_r_inflow', unit=SmallDistance.m, value=0.01, min_value=1e-8)
        self.pool_t_sim = NumField('Simulation time', slug='pool_t_sim', unit=Time.sec, value=2, min_value=1e-8)
        self.pool_model = ChoiceField('Model', choices=PoolModel, value=PoolModel.engineering)


        # === ETK Inputs ===
        self.etk_t = NumField('Temperature', slug='etk_t', unit=Temperature.k, value=298)
        self.etk_p = NumField('Pressure (absolute)', slug='etk_p', unit=Pressure.pa, value=110_000)
        self.etk_d = NumField('Density', slug='etk_d', unit=Density.kgpm3, value=None)
        self.etk_v = NumField('Volume', slug='etk_v', unit=Volume.l, value=None)
        self.etk_m = NumField('Mass', slug='etk_m', unit=Mass.kg, value=None)
        self.etk_p_amb = NumField('Ambient pressure', slug='etk_p_amb', unit=Pressure.pa, value=101_325)
        self.etk_orif_d = NumField('Orifice diameter', slug='etk_orif_d', unit=Distance.mm, value=10)
        # Same quantity as `discharge` above, so the same limits: a discharge coefficient
        # is a fraction of the ideal flow and cannot exceed 1.
        self.etk_discharge = NumField('Discharge coefficient', slug='etk_discharge', value=1,
                                      min_value=0, max_value=1)
        self.etk_is_blowdown = BoolField('Release type', slug='etk_is_blowdown', value=True)
        self.etk_flow = NumField('Mass flow rate (kg/s)', slug='etk_flow', unit=MassFlow.kgs, value=None)  # returned if flow calc is steady
        self.etk_t_empty = NumField('Time to empty (s)', slug='etk_t_empty', unit=Time.sec, value=None)  # if flow calc is blowdown
        self.etk_blowdown_plot = ""


        # === QRA parameters ===
        self.n_compressors = IntField('# Compressors', slug='n_compressor', value=1)
        self.n_vessels = IntField('# Vessels', slug='n_vessel', value=2)
        self.n_valves = IntField('# Valves', slug='n_valve', value=7)
        self.n_instruments = IntField('# Instruments', slug='n_instrument', value=5)
        self.n_joints = IntField('# Joints', slug='n_joint', value=43)
        self.n_hoses = IntField('# Hoses', slug='n_hose', value=1)
        self.n_filters = IntField('# Filters', slug='n_filter', value=3)
        self.n_flanges = IntField('# Flanges', slug='n_flange', value=0)
        self.n_exchangers = IntField('# Heat exchangers', slug='n_exchanger', value=0)
        self.n_vaporizers = IntField('# Vaporizers', slug='n_vaporizer', value=0)
        self.n_arms = IntField('# Loading arms', slug='n_arm', value=0)
        self.n_extra1 = IntField('# Extra component 1', slug='n_extra1', value=0)
        self.n_extra2 = IntField('# Extra component 2', slug='n_extra2', value=0)

        self.pipe_l = NumField('Pipes (length)', slug='n_pipe', unit=Distance.m, value=30)
        self.pipe_d = NumField('Pipe inner diameter', slug='pipe_d', unit=SmallDistance.inch, value=0.245)
        self.pipe_od = NumField('Pipe outer diameter', slug='pipe_od', unit=SmallDistance.inch, value=None)   # value=0.375)
        self.pipe_thick = NumField('Pipe wall thickness', slug='pipe_thick', unit=SmallDistance.inch, value=None)  # value=0.065)
        self.pipe_d.changed += self.refresh_pipe_diams

        self.humidity = NumField('Relative humidity', slug='humid', value=0.89, min_value=0, max_value=1.0)

        self.n_vehicles = IntField('Number of vehicles', slug='n_vehicles', value=20)
        self.n_fuelings = NumField('Number of fuelings / vehicle / day', slug='n_fuelings', value=2)
        self.n_vehicle_days = NumField('Number of vehicle operating days', slug='n_vehicle_days', value=250)

        self.mass_flow_leak = ChoiceField('Leak size', slug='mass_flow_leak', choices=LeakSizeType, value=LeakSizeType.ld01)
        self.mass_flow = NumField('Release mass flow rate', slug='mass_flow', unit=MassFlow.kgs, value=None)  # if unchoked

        self.facility_l = NumField('Facility length (x)', slug='facility_l', unit=Distance.m, value=20)
        self.facility_w = NumField('Facility width (z)', slug='facility_w', unit=Distance.m, value=12)
        self.exclusion = NumField('Exclusion radius', slug='exclusion', unit=Distance.m, value=0.01)

        self.override_d01 = NumField('0.01% release annual frequency', slug='override_d01', value=None)
        self.override_d1 = NumField('0.10% release annual frequency', slug='override_d1', value=None)
        self.override_1 = NumField('1% release annual frequency', slug='override_1', value=None)
        self.override_10 = NumField('10% release annual frequency', slug='override_10', value=None)
        self.override_100 = NumField('100% release annual frequency', slug='override_100', value=None)
        self.override_fail = NumField('100% release annual frequency (accidents and shutdown failures)',
                                      slug='override_fail', value=None)
        self.detection = NumField('Gas detection credit', slug='detection', value=0.9,
                                  min_value = 0, max_value = 1)

        # 0.01% Leak Size Parameters
        self.compressor_d01 = NumField(label="Compressor", slug='compressor_d01', value=None)
        self.vessel_d01 = NumField(label="Vessel", slug='vessel_d01', value=None)
        self.filter_d01 = NumField(label="Filter", slug='filter_d01', value=None)
        self.flange_d01 = NumField(label="Flange", slug='flange_d01', value=None)
        self.hose_d01 = NumField(label="Hose", slug='hose_d01', value=None)
        self.joint_d01 = NumField(label="Joint", slug='joint_d01', value=None)
        self.pipe_d01 = NumField(label="Pipe", slug='pipe_d01', value=None)
        self.valve_d01 = NumField(label="Valve", slug='valve_d01', value=None)
        self.instrument_d01 = NumField(label="Instrument", slug='instrument_d01', value=None)
        self.exchanger_d01 = NumField(label="Heat Exchanger", slug='exchanger_d01', value=None)
        self.vaporizer_d01 = NumField(label="Vaporizer", slug='vaporizer_d01', value=None)
        self.arm_d01 = NumField(label="Loading Arm", slug='arm_d01', value=None)
        self.extra1_d01 = NumField(label="Extra Component #1", slug='extra1_d01', value=None)
        self.extra2_d01 = NumField(label="Extra Component #2", slug='extra2_d01', value=None)

        # 0.1% Leak Size Parameters
        self.compressor_d1 = NumField(label="Compressor", slug='compressor_d1', value=None)
        self.vessel_d1 = NumField(label="Vessel", slug='vessel_d1', value=None)
        self.filter_d1 = NumField(label="Filter", slug='filter_d1', value=None)
        self.flange_d1 = NumField(label="Flange", slug='flange_d1', value=None)
        self.hose_d1 = NumField(label="Hose", slug='hose_d1', value=None)
        self.joint_d1 = NumField(label="Joint", slug='joint_d1', value=None)
        self.pipe_d1 = NumField(label="Pipe", slug='pipe_d1', value=None)
        self.valve_d1 = NumField(label="Valve", slug='valve_d1', value=None)
        self.instrument_d1 = NumField(label="Instrument", slug='instrument_d1', value=None)
        self.exchanger_d1 = NumField(label="Heat Exchanger", slug='exchanger_d1', value=None)
        self.vaporizer_d1 = NumField(label="Vaporizer", slug='vaporizer_d1', value=None)
        self.arm_d1 = NumField(label="Loading Arm", slug='arm_d1', value=None)
        self.extra1_d1 = NumField(label="Extra Component #1", slug='extra1_d1', value=None)
        self.extra2_d1 = NumField(label="Extra Component #2", slug='extra2_d1', value=None)

        # 1% Leak Size Parameters
        self.compressor_1 = NumField(label="Compressor", slug='compressor_1', value=None)
        self.vessel_1 = NumField(label="Vessel", slug='vessel_1', value=None)
        self.filter_1 = NumField(label="Filter", slug='filter_1', value=None)
        self.flange_1 = NumField(label="Flange", slug='flange_1', value=None)
        self.hose_1 = NumField(label="Hose", slug='hose_1', value=None)
        self.joint_1 = NumField(label="Joint", slug='joint_1', value=None)
        self.pipe_1 = NumField(label="Pipe", slug='pipe_1', value=None)
        self.valve_1 = NumField(label="Valve", slug='valve_1', value=None)
        self.instrument_1 = NumField(label="Instrument", slug='instrument_1', value=None)
        self.exchanger_1 = NumField(label="Heat Exchanger", slug='exchanger_1', value=None)
        self.vaporizer_1 = NumField(label="Vaporizer", slug='vaporizer_1', value=None)
        self.arm_1 = NumField(label="Loading Arm", slug='arm_1', value=None)
        self.extra1_1 = NumField(label="Extra Component #1", slug='extra1_1', value=None)
        self.extra2_1 = NumField(label="Extra Component #2", slug='extra2_1', value=None)

        # 10% Leak Size Parameters
        self.compressor_10 = NumField(label="Compressor", slug='compressor_10', value=None)
        self.vessel_10 = NumField(label="Vessel", slug='vessel_10', value=None)
        self.filter_10 = NumField(label="Filter", slug='filter_10', value=None)
        self.flange_10 = NumField(label="Flange", slug='flange_10', value=None)
        self.hose_10 = NumField(label="Hose", slug='hose_10', value=None)
        self.joint_10 = NumField(label="Joint", slug='joint_10', value=None)
        self.pipe_10 = NumField(label="Pipe", slug='pipe_10', value=None)
        self.valve_10 = NumField(label="Valve", slug='valve_10', value=None)
        self.instrument_10 = NumField(label="Instrument", slug='instrument_10', value=None)
        self.exchanger_10 = NumField(label="Heat Exchanger", slug='exchanger_10', value=None)
        self.vaporizer_10 = NumField(label="Vaporizer", slug='vaporizer_10', value=None)
        self.arm_10 = NumField(label="Loading Arm", slug='arm_10', value=None)
        self.extra1_10 = NumField(label="Extra Component #1", slug='extra1_10', value=None)
        self.extra2_10 = NumField(label="Extra Component #2", slug='extra2_10', value=None)

        # 100% Leak Size Parameters
        self.compressor_100 = NumField(label="Compressor", slug='compressor_100', value=None)
        self.vessel_100 = NumField(label="Vessel", slug='vessel_100', value=None)
        self.filter_100 = NumField(label="Filter", slug='filter_100', value=None)
        self.flange_100 = NumField(label="Flange", slug='flange_100', value=None)
        self.hose_100 = NumField(label="Hose", slug='hose_100', value=None)
        self.joint_100 = NumField(label="Joint", slug='joint_100', value=None)
        self.pipe_100 = NumField(label="Pipe", slug='pipe_100', value=None)
        self.valve_100 = NumField(label="Valve", slug='valve_100', value=None)
        self.instrument_100 = NumField(label="Instrument", slug='instrument_100', value=None)
        self.exchanger_100 = NumField(label="Heat Exchanger", slug='exchanger_100', value=None)
        self.vaporizer_100 = NumField(label="Vaporizer", slug='vaporizer_100', value=None)
        self.arm_100 = NumField(label="Loading Arm", slug='arm_100', value=None)
        self.extra1_100 = NumField(label="Extra Component #1", slug='extra1_100', value=None)
        self.extra2_100 = NumField(label="Extra Component #2", slug='extra2_100', value=None)

        # Keyed by the backend's component names so a fuel that supplies data for only
        # some components can never shift another component's data into the wrong row.
        self.component_leak_freqs = {
            key: [getattr(self, f'{key}_{size}') for size in LEAK_SIZE_SLUGS]
            for key in valid_component_categories
        }
        self.component_counts = {
            'compressor': self.n_compressors, 'vessel': self.n_vessels, 'filter': self.n_filters,
            'flange': self.n_flanges, 'hose': self.n_hoses, 'joint': self.n_joints,
            'pipe': self.pipe_l, 'valve': self.n_valves, 'instrument': self.n_instruments,
            'exchanger': self.n_exchangers, 'vaporizer': self.n_vaporizers, 'arm': self.n_arms,
            'extra1': self.n_extra1, 'extra2': self.n_extra2,
        }

        self.fail_nozzle_po = DistributionField("Nozzle (pop-off)", "Pop-off", slug="nozzle_po",
                                                distr=FailureDistribution.beta, pa=0.5, pb=610415.5)
        self.fail_nozzle_ftc = DistributionField("Nozzle (failure to close)", "Failure to close", slug="nozzle_ftc",
                                                 distr=FailureDistribution.ev, pa=0.002, pb=0)
        self.fail_mvalve_ftc = DistributionField("Manual valve (failure to close)", "Failure to close", slug="mvalve_ftc",
                                                 distr=FailureDistribution.ev, pa=0.001, pb=0)
        self.fail_svalve_ftc = DistributionField("Solenoid valve (failure to close)", "Failure to close", slug="svalve_ftc",
                                                 distr=FailureDistribution.ev, pa=0.002, pb=0)
        self.fail_svalve_ccf = DistributionField("Solenoid valve (common-cause failure)", "Common-cause failure", slug="svalve_ccf",
                                                 distr=FailureDistribution.ev, pa=0.000128, pb=0)
        self.fail_pvalve_fto = DistributionField("Pressure relief valve (failure to open)", "Failure to open", slug="pvalve_fto",
                                                 distr=FailureDistribution.ln, pa=-11.74, pb=0.67)
        self.fail_coupling_ftc = DistributionField("Breakaway coupling (failure to close)", "Failure to close", slug="coupling_ftc",
                                                   distr=FailureDistribution.beta, pa=0.5, pb=5031)
        self.acc_fuel_overp = DistributionField("Overpressure during fueling", "", slug="acc_fuel_overp",
                                                distr=FailureDistribution.beta, pa=3.5, pb=310289.5)
        self.acc_driveoff = DistributionField("Driveoff", "", slug="acc_driveoff",
                                              distr=FailureDistribution.beta, pa=31.5, pb=610384.5)

        # Deterministic QRA uses the central probability encoded by each UQ distribution.
        self.p_nozzle_po = NumField("Nozzle (pop-off)", slug='p_nozzle_po',
                                    value=utils.failure_probability(
                                        self.fail_nozzle_po.slug, self.fail_nozzle_po.to_dict()),
                                    min_value=0, max_value=1)
        self.p_nozzle_ftc = NumField("Nozzle (failure to close)", slug='p_nozzle_ftc',
                                     value=utils.failure_probability(
                                         self.fail_nozzle_ftc.slug, self.fail_nozzle_ftc.to_dict()),
                                     min_value=0, max_value=1)
        self.p_mvalve_ftc = NumField("Manual valve (failure to close)", slug='p_mvalve_ftc',
                                     value=utils.failure_probability(
                                         self.fail_mvalve_ftc.slug, self.fail_mvalve_ftc.to_dict()),
                                     min_value=0, max_value=1)
        self.p_svalve_ftc = NumField("Solenoid valve (failure to close)", slug='p_svalve_ftc',
                                     value=utils.failure_probability(
                                         self.fail_svalve_ftc.slug, self.fail_svalve_ftc.to_dict()),
                                     min_value=0, max_value=1)
        self.p_svalve_ccf = NumField("Solenoid valve (common-cause failure)", slug='p_svalve_ccf',
                                     value=utils.failure_probability(
                                         self.fail_svalve_ccf.slug, self.fail_svalve_ccf.to_dict()),
                                     min_value=0, max_value=1)
        self.p_pvalve_fto = NumField("Pressure relief valve (failure to open)", slug='p_pvalve_fto',
                                     value=utils.failure_probability(
                                         self.fail_pvalve_fto.slug, self.fail_pvalve_fto.to_dict()),
                                     min_value=0, max_value=1)
        self.p_coupling_ftc = NumField("Breakaway coupling (failure to close)", slug='p_coupling_ftc',
                                       value=utils.failure_probability(
                                           self.fail_coupling_ftc.slug,
                                           self.fail_coupling_ftc.to_dict()),
                                       min_value=0, max_value=1)
        self.p_acc_fuel_overp = NumField("Overpressure during fueling", slug='p_acc_fuel_overp',
                                         value=utils.failure_probability(
                                             self.acc_fuel_overp.slug,
                                             self.acc_fuel_overp.to_dict()),
                                         min_value=0, max_value=1)
        self.p_acc_driveoff = NumField("Driveoff", slug='p_acc_driveoff',
                                       value=utils.failure_probability(
                                           self.acc_driveoff.slug, self.acc_driveoff.to_dict()),
                                       min_value=0, max_value=1)

        # The nine, in the order the form asks for them and the results page reports them.
        self.dispenser_failures = [
            self.p_nozzle_po, self.p_nozzle_ftc, self.p_mvalve_ftc, self.p_svalve_ftc,
            self.p_svalve_ccf, self.p_pvalve_fto, self.p_coupling_ftc,
            self.p_acc_fuel_overp, self.p_acc_driveoff,
        ]
        # Which distribution each probability pairs with, for a save file that carries
        # only the distribution.
        self.failure_probability_sources = list(zip(self.dispenser_failures, [
            self.fail_nozzle_po, self.fail_nozzle_ftc, self.fail_mvalve_ftc,
            self.fail_svalve_ftc, self.fail_svalve_ccf, self.fail_pvalve_fto,
            self.fail_coupling_ftc, self.acc_fuel_overp, self.acc_driveoff,
        ]))

        self.overp_method = ChoiceField('Overpressure method', slug='overp_method', choices=OverpressureType,
                                               value=OverpressureType.bst)
        self.mach_speed = ChoiceField('Mach flame speed', slug='mach_speed', choices=MachSpeed, value=MachSpeed.s0d35)
        self.tnt_factor = NumField('TNT equivalence factor', slug='tnt_factor', value=0.03)
        self.thermal_probit = ChoiceField('Thermal probit model', slug='thermal_probit', choices=ThermalProbitModel,
                                          value=ThermalProbitModel.eis)
        self.exposure_time = NumField('Thermal exposure time', slug='exposure_t', unit=Time.sec, value=30)
        self.overp_probit = ChoiceField('Overpressure probit model', slug='overp_probit', choices=OverpressureProbitModel,
                                        value=OverpressureProbitModel.hea)

        # Occupant groups placed by distribution, for the UQ QRA.
        # Keys must match UI (see OccupantRow.qml).
        self.occupant_data = [
            {
                'occupants': 9,
                'descrip': 'Station workers',
                'hours': 2000,
                'units': 0,  # index corresponding to [meter, inch, ft, yard]. Convert to meters in analysis.
                'xd': 1,
                'xa': 1,
                'xb': 20,
                'yd': 2,
                'ya': 0,
                'yb': 0,
                'zd': 1,
                'za': 1,
                'zb': 12,
            }
        ]

        # Where each occupant stands, for the deterministic QRA (keys must match UI, see
        # OccupantPositionRow.qml). One row per occupant rather than a group and a
        # distribution to draw it from: the same inputs have to give the same answer.
        # These nine are one draw from the group above.
        self.occupant_positions = [
            {'descrip': 'Station worker', 'hours': 2000, 'units': 0, 'x': x, 'y': 0.0, 'z': z}
            for x, z in [(8.9, 5.6), (14.7, 8.9), (1.0, 1.0), (6.7, 4.3), (3.8, 2.6),
                         (2.8, 2.0), (4.5, 3.0), (7.6, 4.8), (8.5, 5.4)]
        ]

        self.ignition_data = [
            {
                'min': None,
                'max': 0.125,
                'immed': 0.008,
                'delay': 0.004,
                'pooling': 0.0,
            },
            {
                'min': 0.125,
                'max': 6.25,
                'immed': 0.053,
                'delay': 0.027,
                'pooling': 0.0,
            },
            {
                'min': 6.25,
                'max': None,
                'immed': 0.23,
                'delay': 0.12,
                'pooling': 0.0,
            },
        ]

        # Liquid pool surface for the QRA pooling consequence. Only used when a pooling
        # ignition probability above is nonzero (a delayed ignition over a cryogenic
        # pool); the backend ignores the surface otherwise. Defaults mirror the
        # standalone pooling analysis's concrete surface.
        self.qra_pool_conductivity = NumField('Pool surface thermal conductivity', slug='qra_pool_conductivity',
                                              unit=ThermalConductivity.w_mk, value=1.4)
        self.qra_pool_diffusivity = NumField('Pool surface thermal diffusivity', slug='qra_pool_diffusivity',
                                             unit=ThermalDiffusivity.m2_s, value=2.2e-5)
        self.qra_pool_t_init = NumField('Pool surface initial temperature', slug='qra_pool_t_init',
                                        unit=Temperature.k, value=273)

        #
        # --- UQ QRA PARAMETERS
        #
        # Use placeholder nominal values
        self.uq_amb_p = HyUncertainField('Ambient pressure', slug='uq_amb_p',
                                         unit=Pressure.mpa, distr=Distributions.nor,
                                         value=0.101325, mean=0.101325, std=0.005)
        self.uq_rel_p = HyUncertainField('Tank fluid pressure', slug='uq_rel_p',
                                         unit=Pressure.mpa, distr=Distributions.nor,
                                         value=35, mean=35, std=10)

        # Limits mirror each field's deterministic twin above: the temperatures accept a
        # negative value because they are entered in C or F as readily as K; everything
        # else is a quantity that cannot be negative.
        self.uq_amb_t = HyUncertainField('Ambient temperature', slug='uq_amb_t', unit=Temperature.k, value=288,
                                         min_value=-np.inf)
        self.uq_rel_t = HyUncertainField('Tank fluid temperature', slug='uq_rel_t', unit=Temperature.k, value=300,
                                         min_value=-np.inf)
        # Retained so a session file written before it left the form still loads. The QRA
        # derives every leak diameter from the pipe inner diameter.
        self.uq_leak_d = HyUncertainField('Leak diameter', slug='uq_leak_d', unit=SmallDistance.mm, value=3.56)
        self.uq_rel_angle = HyUncertainField('Release angle', slug='uq_rel_angle', unit=Angle.deg, value=0,
                                             min_value=0, max_value=360)

        # The cap guards against an hours-long typo.
        self.num_samples = IntField('Number of samples', slug='num_samples', value=50,
                                    min_value=1, max_value=10000,
                                    tooltip="Number of uncertainty samples to evaluate. Each sample runs a full QRA; "
                                            "higher values better characterize the output distribution but take longer.")
        # LHS covers each input distribution more evenly at modest sample counts.
        self.uq_study_type = ChoiceField('Sampling method', slug='uq_study_type',
                                         choices=UqStudyType, value=UqStudyType.lhs)

        # 0.01% Leak Size Parameters
        self.uq_compressor_d01 = HyUncertainField(label="Compressor", slug='uq_compressor_d01', distr=Distributions.log)
        self.uq_vessel_d01 = HyUncertainField(label="Vessel", slug='uq_vessel_d01', distr=Distributions.log)
        self.uq_filter_d01 = HyUncertainField(label="Filter", slug='uq_filter_d01', distr=Distributions.log)
        self.uq_flange_d01 = HyUncertainField(label="Flange", slug='uq_flange_d01', distr=Distributions.log)
        self.uq_hose_d01 = HyUncertainField(label="Hose", slug='uq_hose_d01', distr=Distributions.log)
        self.uq_joint_d01 = HyUncertainField(label="Joint", slug='uq_joint_d01', distr=Distributions.log)
        self.uq_pipe_d01 = HyUncertainField(label="Pipe", slug='uq_pipe_d01', distr=Distributions.log)
        self.uq_valve_d01 = HyUncertainField(label="Valve", slug='uq_valve_d01', distr=Distributions.log)
        self.uq_instrument_d01 = HyUncertainField(label="Instrument", slug='uq_instrument_d01', distr=Distributions.log)
        self.uq_exchanger_d01 = HyUncertainField(label="Heat Exchanger", slug='uq_exchanger_d01', distr=Distributions.log)
        self.uq_vaporizer_d01 = HyUncertainField(label="Vaporizer", slug='uq_vaporizer_d01', distr=Distributions.log)
        self.uq_arm_d01 = HyUncertainField(label="Loading Arm", slug='uq_arm_d01', distr=Distributions.log)
        self.uq_extra1_d01 = HyUncertainField(label="Extra Component #1", slug='uq_extra1_d01', distr=Distributions.log)
        self.uq_extra2_d01 = HyUncertainField(label="Extra Component #2", slug='uq_extra2_d01', distr=Distributions.log)

        # 0.1% Leak Size Parameters
        self.uq_compressor_d1 = HyUncertainField(label="Compressor", slug='uq_compressor_d1', distr=Distributions.log)
        self.uq_vessel_d1 = HyUncertainField(label="Vessel", slug='uq_vessel_d1', distr=Distributions.log)
        self.uq_filter_d1 = HyUncertainField(label="Filter", slug='uq_filter_d1', distr=Distributions.log)
        self.uq_flange_d1 = HyUncertainField(label="Flange", slug='uq_flange_d1', distr=Distributions.log)
        self.uq_hose_d1 = HyUncertainField(label="Hose", slug='uq_hose_d1', distr=Distributions.log)
        self.uq_joint_d1 = HyUncertainField(label="Joint", slug='uq_joint_d1', distr=Distributions.log)
        self.uq_pipe_d1 = HyUncertainField(label="Pipe", slug='uq_pipe_d1', distr=Distributions.log)
        self.uq_valve_d1 = HyUncertainField(label="Valve", slug='uq_valve_d1', distr=Distributions.log)
        self.uq_instrument_d1 = HyUncertainField(label="Instrument", slug='uq_instrument_d1', distr=Distributions.log)
        self.uq_exchanger_d1 = HyUncertainField(label="Heat Exchanger", slug='uq_exchanger_d1', distr=Distributions.log)
        self.uq_vaporizer_d1 = HyUncertainField(label="Vaporizer", slug='uq_vaporizer_d1', distr=Distributions.log)
        self.uq_arm_d1 = HyUncertainField(label="Loading Arm", slug='uq_arm_d1', distr=Distributions.log)
        self.uq_extra1_d1 = HyUncertainField(label="Extra Component #1", slug='uq_extra1_d1', distr=Distributions.log)
        self.uq_extra2_d1 = HyUncertainField(label="Extra Component #2", slug='uq_extra2_d1', distr=Distributions.log)

        # 1% Leak Size Parameters
        self.uq_compressor_1 = HyUncertainField(label="Compressor", slug='uq_compressor_1', distr=Distributions.log)
        self.uq_vessel_1 = HyUncertainField(label="Vessel", slug='uq_vessel_1', distr=Distributions.log)
        self.uq_filter_1 = HyUncertainField(label="Filter", slug='uq_filter_1', distr=Distributions.log)
        self.uq_flange_1 = HyUncertainField(label="Flange", slug='uq_flange_1', distr=Distributions.log)
        self.uq_hose_1 = HyUncertainField(label="Hose", slug='uq_hose_1', distr=Distributions.log)
        self.uq_joint_1 = HyUncertainField(label="Joint", slug='uq_joint_1', distr=Distributions.log)
        self.uq_pipe_1 = HyUncertainField(label="Pipe", slug='uq_pipe_1', distr=Distributions.log)
        self.uq_valve_1 = HyUncertainField(label="Valve", slug='uq_valve_1', distr=Distributions.log)
        self.uq_instrument_1 = HyUncertainField(label="Instrument", slug='uq_instrument_1', distr=Distributions.log)
        self.uq_exchanger_1 = HyUncertainField(label="Heat Exchanger", slug='uq_exchanger_1', distr=Distributions.log)
        self.uq_vaporizer_1 = HyUncertainField(label="Vaporizer", slug='uq_vaporizer_1', distr=Distributions.log)
        self.uq_arm_1 = HyUncertainField(label="Loading Arm", slug='uq_arm_1', distr=Distributions.log)
        self.uq_extra1_1 = HyUncertainField(label="Extra Component #1", slug='uq_extra1_1', distr=Distributions.log)
        self.uq_extra2_1 = HyUncertainField(label="Extra Component #2", slug='uq_extra2_1', distr=Distributions.log)

        # 10% Leak Size Parameters
        self.uq_compressor_10 = HyUncertainField(label="Compressor", slug='uq_compressor_10', distr=Distributions.log)
        self.uq_vessel_10 = HyUncertainField(label="Vessel", slug='uq_vessel_10', distr=Distributions.log)
        self.uq_filter_10 = HyUncertainField(label="Filter", slug='uq_filter_10', distr=Distributions.log)
        self.uq_flange_10 = HyUncertainField(label="Flange", slug='uq_flange_10', distr=Distributions.log)
        self.uq_hose_10 = HyUncertainField(label="Hose", slug='uq_hose_10', distr=Distributions.log)
        self.uq_joint_10 = HyUncertainField(label="Joint", slug='uq_joint_10', distr=Distributions.log)
        self.uq_pipe_10 = HyUncertainField(label="Pipe", slug='uq_pipe_10', distr=Distributions.log)
        self.uq_valve_10 = HyUncertainField(label="Valve", slug='uq_valve_10', distr=Distributions.log)
        self.uq_instrument_10 = HyUncertainField(label="Instrument", slug='uq_instrument_10', distr=Distributions.log)
        self.uq_exchanger_10 = HyUncertainField(label="Heat Exchanger", slug='uq_exchanger_10', distr=Distributions.log)
        self.uq_vaporizer_10 = HyUncertainField(label="Vaporizer", slug='uq_vaporizer_10', distr=Distributions.log)
        self.uq_arm_10 = HyUncertainField(label="Loading Arm", slug='uq_arm_10', distr=Distributions.log)
        self.uq_extra1_10 = HyUncertainField(label="Extra Component #1", slug='uq_extra1_10', distr=Distributions.log)
        self.uq_extra2_10 = HyUncertainField(label="Extra Component #2", slug='uq_extra2_10', distr=Distributions.log)

        # 100% Leak Size Parameters
        self.uq_compressor_100 = HyUncertainField(label="Compressor", slug='uq_compressor_100', distr=Distributions.log)
        self.uq_vessel_100 = HyUncertainField(label="Vessel", slug='uq_vessel_100', distr=Distributions.log)
        self.uq_filter_100 = HyUncertainField(label="Filter", slug='uq_filter_100', distr=Distributions.log)
        self.uq_flange_100 = HyUncertainField(label="Flange", slug='uq_flange_100', distr=Distributions.log)
        self.uq_hose_100 = HyUncertainField(label="Hose", slug='uq_hose_100', distr=Distributions.log)
        self.uq_joint_100 = HyUncertainField(label="Joint", slug='uq_joint_100', distr=Distributions.log)
        self.uq_pipe_100 = HyUncertainField(label="Pipe", slug='uq_pipe_100', distr=Distributions.log)
        self.uq_valve_100 = HyUncertainField(label="Valve", slug='uq_valve_100', distr=Distributions.log)
        self.uq_instrument_100 = HyUncertainField(label="Instrument", slug='uq_instrument_100', distr=Distributions.log)
        self.uq_exchanger_100 = HyUncertainField(label="Heat Exchanger", slug='uq_exchanger_100', distr=Distributions.log)
        self.uq_vaporizer_100 = HyUncertainField(label="Vaporizer", slug='uq_vaporizer_100', distr=Distributions.log)
        self.uq_arm_100 = HyUncertainField(label="Loading Arm", slug='uq_arm_100', distr=Distributions.log)
        self.uq_extra1_100 = HyUncertainField(label="Extra Component #1", slug='uq_extra1_100', distr=Distributions.log)
        self.uq_extra2_100 = HyUncertainField(label="Extra Component #2", slug='uq_extra2_100', distr=Distributions.log)

        self.uq_component_leak_freqs = {
            key: [getattr(self, f'uq_{key}_{size}') for size in LEAK_SIZE_SLUGS]
            for key in valid_component_categories
        }

        #
        # --- Field handling and Events ---
        #
        # store list of parameters for easy iteration; manually skip excluded params
        self.fields = []
        for attr, value in self.__dict__.items():
            if issubclass(type(value), FieldBase):
                if value.slug == "output_directory":
                    continue
                self.fields.append(value)

        # Update fuel mix when user changes a concentration
        for field in self.fuels:
            field.changed += lambda fld: self.handle_conc_change(fld)

        # Update component data when phase changed (fuel changes handle this elsewhere)
        self.rel_phase.changed += lambda x: self.set_fuel_specific_parameters()

        self.set_fuel_specific_parameters()
        super().post_init()

    def _get_rel_pressure(self):
        """ Get actual release pressure depending on whether gauge or absolute. """
        rel_p = self.rel_p.value
        rel_is_abs = self.rel_p_abs.value
        if not rel_is_abs:
            rel_p += self.amb_p.value
        return rel_p

    def _get_rel_pressure_raw(self):
        """ Get actual raw release pressure depending on whether gauge or absolute. """
        rel_p = self.rel_p.value_raw
        rel_is_abs = self.rel_p_abs.value
        if not rel_is_abs:
            rel_p += self.amb_p.value_raw
        return rel_p


    # ==============================
    # ==== PARAMETER VALIDATION ====
    def check_valid(self) -> ValidationResponse:
        """Validates parameter values in form-wide manner. For example, validation of a parameter which depends on another parameter
        is done here.

        Notes
        -----
        QRA validity is checked by QRA form and not here.
        Checks for errors first, then warnings, so most serious is shown first.

        Returns : ValidationResponse
        """
        shared_state_resp = self.check_valid_shared_state()
        if shared_state_resp.status != InputStatus.GOOD:
            return shared_state_resp

        return ValidationResponse(InputStatus.GOOD, '')

    def check_valid_shared_state(self) -> ValidationResponse:
        """Checks validity of state parameters.

        Notes
        -----
        Use HTML-style or markdown for text formatting and not RichText, as it will break dynamic width calculation in QML.

        """
        conc_sum = self._get_species_conc_sum()
        if conc_sum < 100 or conc_sum > 100:
            return ValidationResponse(InputStatus.WARN, 'Fuel concentrations must sum to 100%')

        # verify release pressure is valid
        if self.is_saturated:
            rel_p = self.rel_p.value_raw / 1e6
            amb_p = self.amb_p.value_raw / 1e6

            rel_is_abs = self.rel_p_abs.value
            if not rel_is_abs:
                rel_p += amb_p

            if self.fuel_mix.value in [FuelMixType.h2, FuelMixType.c3h8, FuelMixType.ch4]:
                p_crit = species_dict[self.fuel_mix.value].p_crit
            else:
                p_crit = 0

            if rel_p <= amb_p or rel_p > p_crit:
                return ValidationResponse(InputStatus.ERROR, f'Saturated release pressure must be between ambient pressure '
                                                             f'and critical pressure ({p_crit} MPa)')

        return ValidationResponse(InputStatus.GOOD, '')

    def check_valid_qra(self) -> ValidationResponse:
        """Checks validity of QRA parameters in deterministic mode. """
        return self._first_issue(self._check_qra_common(),
                                 self._check_leak_freqs_provided(uq=False),
                                 self._qra_fuel_warning())

    def check_valid_qra_uq(self) -> ValidationResponse:
        """Checks validity of QRA parameters in uncertainty-quantification mode. """
        return self._first_issue(self._check_qra_common(),
                                 self._check_leak_freqs_provided(uq=True),
                                 self._check_uncertain_params_provided(),
                                 self._check_uncertain_params_valid(),
                                 self._qra_fuel_warning())

    @staticmethod
    def _first_issue(*responses: ValidationResponse) -> ValidationResponse:
        """Returns the most serious response, so an error is never hidden behind a
        warning raised earlier in the sequence. Note InputStatus is not ordered by
        severity, so rank explicitly."""
        severity = [InputStatus.GOOD, InputStatus.INFO, InputStatus.WARN, InputStatus.ERROR]
        return max(responses, key=lambda resp: severity.index(resp.status))

    def _check_qra_common(self) -> ValidationResponse:
        """QRA checks that apply in both deterministic and UQ mode. """
        # can't use bauwens overpressure method with head impact or structural collapse
        if (self.overp_method.value == OverpressureType.bau and self.overp_probit.value in [OverpressureProbitModel.hea,
                                                                                            OverpressureProbitModel.col]):
            return ValidationResponse(InputStatus.ERROR,
                                      'Bauwens overpressure method does not produce impulse values and cannot be used '
                                      'with head impact or structural collapse overpressure probit models')

        if self.pipe_d.is_null and (self.pipe_od.is_null or self.pipe_thick.is_null):
            return ValidationResponse(InputStatus.ERROR,
                                      'Enter pipe inner diameter or outer diameter and thickness')

        return ValidationResponse(InputStatus.GOOD, '')

    def _qra_fuel_warning(self) -> ValidationResponse:
        if self.fuel_mix.value != FuelMixType.h2:
            return ValidationResponse(InputStatus.WARN,
                                      'Default data for dispenser failures were generated for high-pressure gaseous hydrogen '
                                      'systems and may not be appropriate for the selected fuel')
        return ValidationResponse(InputStatus.GOOD, '')

    def _check_leak_freqs_provided(self, uq: bool) -> ValidationResponse:
        """A fuel does not have leak frequency data for every component, so those
        components are left empty. That is only a problem once the user asks for some
        of them.
        """
        field_sets = self.uq_component_leak_freqs if uq else self.component_leak_freqs
        missing = []

        for key, fields in field_sets.items():
            count = self.component_counts[key].value
            if count is None or count <= 0:
                continue
            if any(field.is_incomplete if uq else field.is_null for field in fields):
                missing.append(fields[0].label)

        if missing:
            return ValidationResponse(InputStatus.ERROR,
                                      'No leak frequency data are available for the following components with the '
                                      f'selected fuel and phase: {", ".join(missing)}. Enter leak frequencies for them, '
                                      'or set their quantity to zero.')

        return ValidationResponse(InputStatus.GOOD, '')

    @property
    def _uq_fields(self) -> list:
        """Every uncertain input the UQ analysis reads, leak frequencies included. """
        leak_freqs = [field for fields in self.uq_component_leak_freqs.values() for field in fields]
        return [self.uq_amb_p, self.uq_rel_p, self.uq_amb_t, self.uq_rel_t,
                self.uq_rel_angle] + leak_freqs

    def _check_uncertain_params_provided(self) -> ValidationResponse:
        """UQ inputs other than leak frequencies are always required. """
        fields = [self.uq_amb_p, self.uq_rel_p, self.uq_amb_t, self.uq_rel_t,
                  self.uq_rel_angle]
        missing = [field.label for field in fields if field.is_incomplete]

        if missing:
            return ValidationResponse(InputStatus.ERROR,
                                      f'Enter all distribution parameters for: {", ".join(missing)}')

        return ValidationResponse(InputStatus.GOOD, '')

    def _check_uncertain_params_valid(self) -> ValidationResponse:
        """A distribution parameter can be filled in and still be impossible -- a truncated
        lognormal's bounds are logged, so a bound of zero has no meaning. The backend
        refuses those, but it does so in its own terms, naming the parameter by its
        internal slug. Catch them on the form instead, where the field has a label the
        user recognizes.
        """
        for field in self._uq_fields:
            resp = field.check_valid()
            if resp.status == InputStatus.ERROR:
                return ValidationResponse(InputStatus.ERROR, f'{field.label}: {resp.message}')

        return ValidationResponse(InputStatus.GOOD, '')

    def check_valid_accum(self) -> ValidationResponse:
        if not self.out_ts.value:
            return ValidationResponse(InputStatus.ERROR,
                                      'Enter at least one output pressure time')
        if self.t_max.value < max(float(value) for value in self.out_ts.value):
            return ValidationResponse(InputStatus.ERROR,
                                      'Enter maximum time greater than output times')
        if self.do_p_ts.value and len(self.pair_ts.value) != len(self.pair_ps.value):
            return ValidationResponse(InputStatus.ERROR,
                                      'Enter one pressure for each intersection time')
        return ValidationResponse(InputStatus.GOOD, '')

    def refresh_pipe_diams(self, _):
        if not self.pipe_d.is_null:
            self.pipe_od.value = None
            self.pipe_thick.value = None

    def get_diff(self) -> list:
        """Returns fields which changed in last history tracking. """
        curr = self.to_dict()
        if self._history_reference is not None:
            prev = self._history_reference
        elif self._redo_history:
            # was an undo
            prev = self._redo_history[-1]
        elif len(self._history) > 1:
            prev = self._history[-2]
        else:
            return []

        diff_keys = []
        for key in curr.keys():
            c1 = curr.get(key)
            p1 = prev.get(key)
            if c1 != p1:
                diff_keys.append(key)
        return diff_keys

    def undo_state_change(self):
        """Restores the previous state and retains the state replaced for UI refresh."""
        previous = self.to_dict()
        changed = self.can_undo()
        self._history_reference = previous if changed else None
        self._history_transition = True
        try:
            super().undo_state_change()
        finally:
            self._history_transition = False

    def redo_state_change(self):
        """Restores the next state and retains the state replaced for UI refresh."""
        previous = self.to_dict()
        changed = self.can_redo()
        self._history_reference = previous if changed else None
        self._history_transition = True
        try:
            super().redo_state_change()
        finally:
            self._history_transition = False

    def _handle_full_refresh(self, study_type: ChoiceField):
        """Refresh form and available parameters when analysis sample type changes. """
        self._refresh_intermediate_params()
        self._record_state_change()

    def _refresh_intermediate_params(self) -> None:
        """ Updates intermediate parameters via pool. """
        if self._intermed_in_progress:
            return
        self._intermed_in_progress = True

        # Consumer (_calc_intermediate_params) isn't implemented. Don't call
        # get_prepped_param_dict() until it is: builds a scipy distribution per UQ field on
        # every field change → ~12 s UI freeze on snapshot restore (730 changes x ~70 dists).
        # params = self.get_prepped_param_dict()
        # results = _calc_intermediate_params(params, study_type)
        # fill in values

        self._intermed_in_progress = False

    def set_physics_position_units(self, key: str, units: int) -> None:
        """Reinterpret all entered coordinates in one undoable table-unit change."""
        if key not in ('jet_flame_points', 'uo_points'):
            raise ValueError(f'Unknown physics position table: {key}')
        if not 0 <= units < len(utils.OCCUPANT_UNITS):
            return
        unit_key = key + '_units'
        previous = getattr(self, unit_key)
        if units == previous:
            return
        old_factor = utils.OCCUPANT_UNITS[previous][2]
        new_factor = utils.OCCUPANT_UNITS[units][2]
        points = [[value / old_factor * new_factor for value in point]
                  for point in getattr(self, key)]
        setattr(self, key, points)
        setattr(self, unit_key, units)
        self._handle_param_change()

    # ===================
    # ==== JET FLAME ====
    def set_jet_flame_point_data(self, idx: int, data: list) -> None:
        self.jet_flame_points[idx] = deepcopy(data)
        self._handle_param_change()

    def add_jet_flame_point(self):
        self.jet_flame_points.append((0,0,0))
        self._handle_param_change()

    def remove_jet_flame_point(self, index: int):
        """Removes jet_flame flow rate threshold specified by index into jet_flame list.
        """
        removed_data = self.jet_flame_points.pop(index)
        self._handle_param_change()

    # =======================
    # ==== UNCONF. OVERP ====
    def set_uo_point_data(self, idx: int, data: list) -> None:
        self.uo_points[idx] = deepcopy(data)
        self._handle_param_change()

    def add_uo_point(self):
        self.uo_points.append((0, 0, 0))
        self._handle_param_change()

    def remove_uo_point(self, index: int):
        """Removes uo flow rate threshold specified by index into uo list.
        """
        removed_data = self.uo_points.pop(index)
        self._handle_param_change()

    # =======================
    # ==== QRA FUNCTIONS ====
    def set_occupant_data(self, data: dict):
        self.occupant_data = data
        self._handle_param_change()

    def set_occupant_positions(self, data: list):
        self.occupant_positions = data
        self._handle_param_change()

    def add_occupant_group(self):
        """Appends a group at the form's starting values.

        The model owns what "Add group" means: rows are a view of this list, so a new
        row has to exist here before there is anything to draw.
        """
        self.occupant_data = deepcopy(self.occupant_data) + [{
            'occupants': 1, 'descrip': 'Station workers', 'hours': 2000, 'units': 0,
            'xd': 1, 'xa': 1, 'xb': 20,   # uniform along the length
            'yd': 2, 'ya': 0, 'yb': 0,    # constant at ground level
            'zd': 1, 'za': 1, 'zb': 12,   # uniform across the width
        }]
        self._handle_param_change()

    def remove_occupant_group(self, index: int):
        """Removes one group. The last group stays: an analysis needs occupants."""
        if len(self.occupant_data) <= 1 or not 0 <= index < len(self.occupant_data):
            return
        data = deepcopy(self.occupant_data)
        del data[index]
        self.set_occupant_data(data)

    def add_occupant_position(self, units: int):
        """Appends an occupant at the default position, in the table's current units."""
        self.occupant_positions = deepcopy(self.occupant_positions) + [{
            'descrip': 'Station worker', 'hours': 2000, 'units': units,
            'x': 1, 'y': 0, 'z': 1,
        }]
        self._handle_param_change()

    def set_occupant_position_units(self, units: int):
        """Applies the table's unit selection to every occupant position."""
        data = deepcopy(self.occupant_positions)
        for row in data:
            row['units'] = units
        self.set_occupant_positions(data)

    def duplicate_occupant_position(self, index: int):
        """Copies one occupant into a new row directly beneath it, ready to edit."""
        if not 0 <= index < len(self.occupant_positions):
            return
        data = deepcopy(self.occupant_positions)
        data.insert(index + 1, deepcopy(data[index]))
        self.set_occupant_positions(data)

    def remove_occupant_position(self, index: int):
        """Removes one occupant. The last one stays: an analysis needs occupants."""
        if len(self.occupant_positions) <= 1 or not 0 <= index < len(self.occupant_positions):
            return
        data = deepcopy(self.occupant_positions)
        del data[index]
        self.set_occupant_positions(data)

    def set_ignition_data(self, idx: int, data: dict) -> None:
        self.ignition_data[idx] = deepcopy(data)
        self._handle_param_change()

    def get_ignition_thresholds(self):
        result = [elem['max'] for elem in self.ignition_data if elem['max'] is not None]
        return result

    def add_ignition(self, threshold: float):
        thresholds = self.get_ignition_thresholds()
        if threshold in thresholds:
            return
        first = self.ignition_data[0]
        last = self.ignition_data[-1]

        if threshold < first['max']:
            first['min'] = threshold
            self.ignition_data.insert(0, {'min': None, 'max': threshold, 'immed': 0, 'delay': 0, 'pooling': 0})

        elif threshold > last['min']:
            # insert at end of list
            last['max'] = threshold
            self.ignition_data.append({'min': threshold, 'max': None, 'immed': 0, 'delay': 0, 'pooling': 0})

        else:
            # creates new row and updates old one. New row inserted before modified one.
            idx = 1
            new_min = 0
            for i in range(1, len(self.ignition_data) - 1):  # skip first and last
                elem = self.ignition_data[i]
                if elem['min'] < threshold < elem['max']:
                    idx = i
                    new_min = elem['min']
                    elem['min'] = threshold
                    break
            self.ignition_data.insert(idx, {'min': new_min, 'max': threshold, 'immed': 0, 'delay': 0, 'pooling': 0})

        self._handle_param_change()

    def remove_ignition(self, index: int):
        """Removes ignition flow rate threshold specified by index into ignition list. Always refers to max rate of that entry.
        Last row is never removed.
        """
        removed_data = self.ignition_data.pop(index)
        # removed_rate = removed_data['max']
        next_row = self.ignition_data[index]
        if index > 0:
            # not the first row
            prev_row = self.ignition_data[index - 1]
            next_row['min'] = prev_row['max']
        else:
            next_row['min'] = None
        self._handle_param_change()

    # ==============
    # FUEL FUNCTIONS
    def is_unchoked(self):
        choked_flow_ratio = 0
        eps = 1e-5
        for fuel in self.fuels:
            if fuel.value > eps:
                species_data = species_dict[fuel.slug]
                choked_flow_ratio += (fuel.value / 100.) * species_data.choked_flow  # convert from percentage

        amb_p = self.amb_p.value_raw
        rel_p = self._get_rel_pressure_raw()

        return np.abs(choked_flow_ratio) > eps and rel_p < choked_flow_ratio * amb_p

    def handle_conc_change(self, _: NumField):
        """Adjusts concentration and changes fuel_mix param to match.

        Notes
        -----
        Expensive! Called on each field change.
        """
        if not self._sync_conc_and_freqs:
            return

        conc_dict = self.get_conc_dict()
        keys = list(conc_dict.keys())
        # changes still processing
        if len(keys) == 0:
            return

        key = keys[0]

        # TODO: add func to match named blends
        if len(conc_dict) > 1:
            self.fuel_mix.set_from_model(FuelMixType.man)
        elif key == self.conc_h2.label.lower():
            self.fuel_mix.set_from_model(FuelMixType.h2)
        elif key == self.conc_ch4.label.lower():
            self.fuel_mix.set_from_model(FuelMixType.ch4)
        elif key == self.conc_pro.label.lower():
            self.fuel_mix.set_from_model(FuelMixType.c3h8)
        else:
            self.fuel_mix.set_from_model(FuelMixType.man)

        # NOTE: we may not want to automatically reset component counts here if user set custom values?
        self.set_fuel_specific_parameters()

    def set_fuel_specific_parameters(self):
        """Resets component counts, leak frequencies, ignition data, probit to match selected fuel and phase.
        Refer to Component_Count_Defaults.pdf (from issue #209).
        Note that this also updated UQ parameters.

        """
        if not self._sync_fuel_params:
            return

        recording_state = self._record_changes
        # Do one state save at end, otherwise will fill up with leak freq calculation adjustments
        self._record_changes = False

        species = self.fuel_mix.value
        phase = self.rel_phase.value

        def _set_counts(n_compressors=0, n_vessels=0, n_valves=0, n_instruments=0, n_joints=0, n_hoses=0, n_filters=0,
                        pipe_l=0, n_flanges=0, n_exchangers=0, n_vaporizers=0, n_arms=0, n_extra1=0, n_extra2=0):
            self.pipe_l.value = pipe_l  # assume same unit
            self.n_compressors.value = n_compressors
            self.n_vessels.value = n_vessels
            self.n_valves.value = n_valves
            self.n_instruments.value = n_instruments
            self.n_joints.value = n_joints
            self.n_hoses.value = n_hoses
            self.n_filters.value = n_filters
            self.n_flanges.value = n_flanges
            self.n_exchangers.value = n_exchangers
            self.n_vaporizers.value = n_vaporizers
            self.n_arms.value = n_arms
            self.n_extra1.value = n_extra1
            self.n_extra2.value = n_extra2

        if species == FuelMixType.h2 and phase in [PhaseType.sliq, PhaseType.svap]:
            _set_counts(n_compressors=0, n_vessels=1, n_valves=44, n_instruments=0, n_joints=0, n_hoses=1, n_filters=0,
                        pipe_l=30, n_flanges=8, n_exchangers=0, n_vaporizers=0, n_arms=0, n_extra1=0, n_extra2=0)

        elif species == FuelMixType.ch4:
            if phase == PhaseType.fluid:
                _set_counts(n_compressors=1, n_vessels=2, n_valves=7, n_instruments=5, n_joints=43, n_hoses=1, n_filters=3,
                            pipe_l=30, n_flanges=0, n_exchangers=1, n_vaporizers=0, n_arms=0, n_extra1=0, n_extra2=0)
            else:
                _set_counts(n_compressors=0, n_vessels=1, n_valves=44, n_instruments=0, n_joints=0, n_hoses=1, n_filters=0,
                            pipe_l=30, n_flanges=8, n_exchangers=1, n_vaporizers=0, n_arms=0, n_extra1=0, n_extra2=0)

        elif species == FuelMixType.c3h8:
            _set_counts(n_compressors=1, n_vessels=1, n_valves=44, n_instruments=0, n_joints=0, n_hoses=1, n_filters=2,
                        pipe_l=30, n_flanges=8, n_exchangers=0, n_vaporizers=0, n_arms=0, n_extra1=0, n_extra2=0)

        else:
            # GH2, blends
            _set_counts(n_compressors=1, n_vessels=2, n_valves=7, n_instruments=5, n_joints=43, n_hoses=1, n_filters=3,
                        pipe_l=30, n_flanges=0, n_exchangers=0, n_vaporizers=0, n_arms=0, n_extra1=0, n_extra2=0)

        # update thermal harm probit
        if species == FuelMixType.h2:
            self.thermal_probit.value = ThermalProbitModel.eis
        else:
            self.thermal_probit.value = ThermalProbitModel.tsa


        if species in [FuelMixType.ch4, FuelMixType.c3h8]:
            self.ignition_data = [{'min': None, 'max': 1, 'immed': 0.007, 'delay': 0.003, 'pooling': 0.0,},
                                  {'min': 1, 'max': 50, 'immed': 0.047, 'delay': 0.023, 'pooling': 0.0,},
                                  {'min': 50, 'max': None, 'immed': 0.20, 'delay': 0.10, 'pooling': 0.0,}]

        else:
            self.ignition_data = [{'min': None, 'max': 0.125, 'immed': 0.008, 'delay': 0.004, 'pooling': 0.0,},
                                  {'min': 0.125, 'max': 6.25, 'immed': 0.053, 'delay': 0.027, 'pooling': 0.0,},
                                  {'min': 6.25, 'max': None, 'immed': 0.23, 'delay': 0.12, 'pooling': 0.0,}]
            
        # NOTE: how to handle blends?
        if species in [FuelMixType.h2, FuelMixType.ch4, FuelMixType.c3h8]:
            # A fuel carries data for only some of the components, so every component is
            # written on every change of fuel or phase: the ones it has no data for are
            # emptied, and check_valid_qra* refuses an empty component whose count is above
            # zero. Skipping them instead would leave one fuel's frequencies on screen under
            # the next fuel's label.
            #
            # Deterministic leak freqs are single point values; lognormal distributions
            # live in the UQ path (qra.uq.defaults) per 'leak-freq-dists-to-uq'.
            leak_data = get_default_leak_frequencies(species, phase)
            for key, field_list in self.component_leak_freqs.items():
                values = leak_data.get(key)
                for idx, field in enumerate(field_list):
                    field.value = None if values is None else values[idx]

            dist_data = get_default_leak_freq_dists(species, phase)
            for key, field_list in self.uq_component_leak_freqs.items():
                unc_inputs = dist_data.get(key)
                for idx, field in enumerate(field_list):
                    if unc_inputs is None:
                        field.mu = None
                        field.sigma = None
                    else:
                        field.set_values_from_uncertain_input(unc_inputs[idx])

        self._record_changes = recording_state
        self._handle_param_change()

    def get_fuel_param(self, label):
        for fuel in self.fuels:
            if fuel.label == label:
                return fuel

    def _clear_concs(self):
        for fuel in self.fuels:
            if fuel.value > 0:
                fuel.set_from_model(0)

    def allocate_remaining_conc(self, fuel_label):
        """Allocates remaining amount to specified fuel parameter, if total is below 100%. """
        conc_sum = self._get_species_conc_sum()
        rem = (100 - conc_sum) / 100.  # convert to raw [0,1]
        if rem > 0:
            fuel_param = self.get_fuel_param(fuel_label)
            rem += fuel_param.value_raw
            fuel_param.set_from_model(rem)
            fuel_param.changed.emit(fuel_param)

    def set_fuel_mix(self, mix: str):
        """Sets species concentrations according to user-selected mix option. Note that blend (manual) just clears all. """
        self._clear_concs()

        if mix == FuelMixType.h2:
            self.conc_h2.set_from_model(1)
        elif mix == FuelMixType.ch4:
            self.conc_ch4.set_from_model(1)
        elif mix == FuelMixType.c3h8:
            self.conc_pro.set_from_model(1)

        elif mix == FuelMixType.nist1:
            self.conc_ch4.set_from_model(0.96521)
            self.conc_pro.set_from_model(0.0046)
            self.conc_n2.set_from_model(0.0026)
            self.conc_co2.set_from_model(0.00596)
            self.conc_eth.set_from_model(0.01819)
            self.conc_nbu.set_from_model(0.00101)
            self.conc_isb.set_from_model(0.00098)
            self.conc_npe.set_from_model(0.00032)
            self.conc_isp.set_from_model(0.00047)
            self.conc_nhx.set_from_model(0.00066)

        elif mix == FuelMixType.nist2:
            self.conc_ch4.set_from_model(0.90673)
            self.conc_pro.set_from_model(0.00828)
            self.conc_n2.set_from_model(0.03128)
            self.conc_co2.set_from_model(0.00468)
            self.conc_eth.set_from_model(0.04528)
            self.conc_nbu.set_from_model(0.00156)
            self.conc_isb.set_from_model(0.00104)
            self.conc_npe.set_from_model(0.00044)
            self.conc_isp.set_from_model(0.00032)
            self.conc_nhx.set_from_model(0.00039)

        elif mix == FuelMixType.rg2:
            self.conc_ch4.set_from_model(0.85905)
            self.conc_pro.set_from_model(0.02302)
            self.conc_n2.set_from_model(0.01007)
            self.conc_co2.set_from_model(0.01495)
            self.conc_eth.set_from_model(0.08492)
            self.conc_nbu.set_from_model(0.00351)
            self.conc_isb.set_from_model(0.00349)
            self.conc_npe.set_from_model(0.00048)
            self.conc_isp.set_from_model(0.00051)

        elif mix == FuelMixType.gu1:
            self.conc_ch4.set_from_model(0.81441)
            self.conc_pro.set_from_model(0.00605)
            self.conc_n2.set_from_model(0.13465)
            self.conc_co2.set_from_model(0.00985)
            self.conc_eth.set_from_model(0.033)
            self.conc_nbu.set_from_model(0.00104)
            self.conc_isb.set_from_model(0.001)

        elif mix == FuelMixType.gu2:
            self.conc_ch4.set_from_model(0.81212)
            self.conc_pro.set_from_model(0.00895)
            self.conc_n2.set_from_model(0.05702)
            self.conc_co2.set_from_model(0.07585)
            self.conc_eth.set_from_model(0.04303)
            self.conc_nbu.set_from_model(0.00152)
            self.conc_isb.set_from_model(0.00151)

        self.set_fuel_specific_parameters()
        self.fuel_mix.changed.emit(self.conc_h2)

    # ================
    # Instant analyses
    def _get_backend_species(self):
        """Returns the species spec for backend calls: an uppercased CoolProp name for
        a pure fuel, or the composition for a mixture. See utils.release_species, which
        the QRA resolves through as well.
        """
        return utils.release_species(self.fuel_mix.value,
                                     self._get_prepped_conc_dict_for_backend())

    def compute_tpd(self):
        species = self._get_backend_species()
        phase = self.rel_phase.value
        temp = None if self.etk_t.is_null else self.etk_t.value_raw
        pres = None if self.etk_p.is_null else self.etk_p.value_raw
        dens = None if self.etk_d.is_null else self.etk_d.value_raw

        try:
            v1, v2 = phys_api.compute_thermo_param(species, phase, temp, pres, dens)
        except ValueError as err:
            results = dict(status=-1, error=err, message='Error during analysis - verify inputs are within acceptable range')
            return results
        except Exception as err:
            results = dict(status=-1, error=err, message="Error during analysis - check log for details")
            return results

        if self.is_saturated:
            if pres is None:
                self.etk_p.set_from_model(v1)
            else:
                self.etk_d.set_from_model(v1)
            self.etk_t.set_from_model(v2)

        else:
            if temp is None:
                self.etk_t.set_from_model(v1)
            elif pres is None:
                self.etk_p.set_from_model(v1)
            else:
                self.etk_d.set_from_model(v1)
        return {'status': 1}

    def compute_tank_mass(self):
        species = self._get_backend_species()
        phase = self.rel_phase.value
        temp = None if self.etk_t.is_null else self.etk_t.value_raw
        pres = None if self.etk_p.is_null else self.etk_p.value_raw
        vol = None if self.etk_v.is_null else self.etk_v.value_raw
        mass = None if self.etk_m.is_null else self.etk_m.value_raw

        try:
            v1, v2 = phys_api.compute_tank_mass_param(species, phase=phase, temp=temp, pres=pres, vol=vol, mass=mass)
        except ValueError as err:
            results = dict(status=-1, error=err, message='Error during analysis - verify inputs are within acceptable range')
            return results
        except Exception as err:
            results = dict(status=-1, error=err, message="Error during analysis - check log for details")
            return results

        if self.is_saturated:
            if pres is None:
                self.etk_p.set_from_model(v1)
            elif vol is None:
                self.etk_v.set_from_model(v1)
            else:
                self.etk_m.set_from_model(v1)
            self.etk_t.set_from_model(v2)

        else:
            if temp is None:
                self.etk_t.set_from_model(v1)
            elif pres is None:
                self.etk_p.set_from_model(v1)
            elif vol is None:
                self.etk_v.set_from_model(v1)
            else:
                self.etk_m.set_from_model(v1)
        return {'status': 1}

    def compute_mass_flow_blowdown(self):
        species = self._get_backend_species()
        phase = self.rel_phase.value
        rel_t = self.etk_t.value_raw
        rel_p = self.etk_p.value_raw
        amb_p = self.etk_p_amb.value_raw
        orif_d = self.etk_orif_d.value_raw
        discharge = self.etk_discharge.value_raw
        is_blowdown = self.etk_is_blowdown.value
        vol = self.etk_v.value_raw if is_blowdown else None
        output_dir = self.session_dir.value

        if phase == 'fluid':
            phase = None
        else:
            rel_t = None

        rel_fluid = phys_api.create_fluid(species, rel_t, rel_p, density=None, phase=phase)

        try:
            results = phys_api.compute_mass_flow(rel_fluid,
                                                 orif_diam=orif_d,
                                                 amb_pres=amb_p,
                                                 is_steady=not is_blowdown,
                                                 tank_vol=vol,
                                                 dis_coeff=discharge,
                                                 output_dir=output_dir,
                                                 create_plot=is_blowdown)
            results['status'] = 1
        except Exception as err:
            results = dict(status=-1, error=err, message="Error during analysis - check log for details")
            return results

        if not is_blowdown:
            flow = results['rates'][0]
            self.etk_flow.value = flow
        else:
            t_empty = results['time_to_empty']
            self.etk_blowdown_plot = results['plot']
            self.etk_t_empty.value = t_empty

        return results

    def get_prepped_param_dict(self):
        """Returns dict of parameters prepared for analysis submission.

        The backend validates as it builds its input objects and names the offending
        parameter by the slug it was handed ('uq_leak_d'), which means nothing to the
        person reading the message. The form catches what it can before submission; for
        anything it does not, swap the slug for the field's label on the way out.
        """
        try:
            dct = super().get_prepped_param_dict()
        except ValueError as err:
            raise ValueError(self._label_for_slugs(str(err))) from err

        dct |= {
            'jet_flame_points': deepcopy(self.jet_flame_points),
            'uo_points': deepcopy(self.uo_points),
            'occupant_data': deepcopy(self.occupant_data),
            'occupant_positions': deepcopy(self.occupant_positions),
            'ignition_data': deepcopy(self.ignition_data),
            'species_dict': self._get_prepped_conc_dict_for_backend(),
        }
        # Account for whether gauge or absolute input
        dct['rel_p'] = self._get_rel_pressure_raw()

        return dct

    def _label_for_slugs(self, message: str) -> str:
        """Rewrites a backend message so it names fields the way the form does. """
        for field in self.fields:
            message = message.replace(f"Input '{field.slug}'", f"'{field.label}'")
        return message

    def to_dict(self) -> dict:
        """Returns representation of this state as dict of parameter dicts. """
        result = super().to_dict()
        result |= {
            'jet_flame_points': deepcopy(self.jet_flame_points),
            'uo_points': deepcopy(self.uo_points),
            'jet_flame_points_units': self.jet_flame_points_units,
            'uo_points_units': self.uo_points_units,
            'occupant_data': deepcopy(self.occupant_data),
            'occupant_positions': deepcopy(self.occupant_positions),
            'ignition_data': deepcopy(self.ignition_data),
        }
        return result

    def _from_dict(self, data: dict):
        """Overwrites state analysis parameter data from dict containing all parameters.

        Parameters
        ----------
        data : dict
            Analysis parameter data with keys matching internal snake_case naming.

        """
        # Verify all parameters present. Must account for new/revised params.
        old_sync_conc_val = self._sync_conc_and_freqs
        self._sync_conc_and_freqs = False

        old_sync_fuel_val = self._sync_fuel_params
        self._sync_fuel_params = False

        if 'analysis_name' not in data:
            data['analysis_name'] = self.analysis_name.to_dict()

        # Files saved before the QRA pooling consequence lack the pool-surface fields.
        for field in (self.qra_pool_conductivity, self.qra_pool_diffusivity, self.qra_pool_t_init):
            if field.slug not in data:
                data[field.slug] = field.to_dict()

        # Older sessions store these SI values as unitless; only metadata changes.
        for field in (self.pool_conductivity, self.pool_diffusivity,
                      self.qra_pool_conductivity, self.qra_pool_diffusivity):
            saved = data[field.slug]
            if saved.get('unit_type') == 'unitless':
                data[field.slug] = saved | {'unit_type': field.unit_type.label,
                                          'unit': field.unit_type.std_unit}

        if self.uq_study_type.slug not in data:
            data[self.uq_study_type.slug] = self.uq_study_type.to_dict() | {
                'value': UqStudyType.random}

        # A file that carries a distribution per dispenser failure and no probabilities
        # migrates through the number its distribution amounts to, which is what the
        # analysis it describes runs on.
        for probability, source in self.failure_probability_sources:
            if probability.slug not in data and source.slug in data:
                data[probability.slug] = probability.to_dict() | {
                    'value': utils.failure_probability(source.slug, data[source.slug])}

        # Physics positions in files without a unit selection are in meters.
        self.jet_flame_points_units = data.setdefault('jet_flame_points_units', 0)
        self.uo_points_units = data.setdefault('uo_points_units', 0)
        self.jet_flame_points = deepcopy(data['jet_flame_points'])
        self.uo_points = deepcopy(data['uo_points'])
        self.occupant_data = deepcopy(data['occupant_data'])
        # A file that describes its occupants only as groups and distributions is drawn
        # from once, with the seed it carries, and the result kept: the analysis the file
        # describes then repeats from every run onward.
        if 'occupant_positions' not in data:
            data['occupant_positions'] = utils.freeze_occupant_positions(
                self.occupant_data, seed=data['seed']['value'])
        self.occupant_positions = deepcopy(data['occupant_positions'])
        self.ignition_data = deepcopy(data['ignition_data'])
        # Bands saved before the pooling consequence lack a 'pooling' entry; default it.
        for band in self.ignition_data:
            band.setdefault('pooling', 0.0)

        super()._from_dict(data)

        # do the update manually
        self._sync_conc_and_freqs = old_sync_conc_val
        self.handle_conc_change(self.override_d01)

        # Restore this AFTER the conc_change call, otherwise it will overwrite any custom component counts
        self._sync_fuel_params = old_sync_fuel_val

    def get_conc_dict(self) -> dict:
        """Dict of fluid full names with concentrations summing to 100."""
        eps = 0.00001
        result = {}  # only include species with >0 concentration

        for fuel in self.fuels:
            if fuel.value > eps:
                result[fuel.label.lower()] = fuel.value

        return result

    def _get_prepped_conc_dict_for_backend(self) -> dict:
        """Dict of fluid names the backend knows, with concentrations summing to 1.

        Keyed by each species' CoolProp name, not by the form's own slug: the slugs are
        chemical formulas, only some of which CoolProp accepts, and it rejects a mixture
        on the first name it does not know.
        """
        eps = 0.00001
        result = {}  # only include species with >0 concentration

        for fuel in self.fuels:
            if fuel.value > eps:
                result[species_dict[fuel.slug].coolprop] = fuel.value_raw  # as decimal
        return result

    def _get_species_conc_sum(self) -> float:
        eps = 0.00001
        sum = 0
        for fuel in self.fuels:
            if fuel.value > eps:
                sum += fuel.value
        return round(sum, 3)

    def _handle_param_change(self):
        if not self._history_transition:
            self._history_reference = None
        self._refresh_intermediate_params()
        super()._handle_param_change()

    def load_demo_file_data(self, label=''):
        """Loads sample data from specified demo file. """
        if label == '':
            demo_file = self._demo_dir.joinpath('h2_defaults.hrm')
        elif label == 'demo1':
            demo_file = self._demo_dir.joinpath('demo1.hrm')
        else:
            demo_file = self._demo_dir.joinpath('demo2.hrm')
        self.load_data_from_file(demo_file)

    @property
    def is_saturated(self):
        return self.rel_phase.value != 'fluid'
