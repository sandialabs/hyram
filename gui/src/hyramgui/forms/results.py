#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import csv
import json
import logging
from pathlib import Path

import numpy as np
from PySide6.QtCore import Property, Slot
from PySide6.QtGui import QClipboard, QGuiApplication
from PySide6.QtQml import QmlElement

from ..hygu.forms.fields_probabilistic import UncertainFormField
from ..hygu.forms.results import ResultsForm
from ..hygu.utils.helpers import localize_num, num_text
from ..hygu.forms.fields import ChoiceFormField, IntFormField, StringFormField, NumFormField, BoolFormField, NumListFormField
from ..hygu.models.fields import ChoiceField, IntField, StringField, NumField, NumListField, BoolField

from ..models.fields import DistributionField, HyUncertainField
from ..forms.fields import DistributionFormField

from ..models import utils as model_utils
from ..models.models import State, LEAK_SIZE_LABELS, LEAK_SIZE_SLUGS
from ..models import uq_result_data, uq_result_inputs
from .. import app_settings
from ..utils import round_to_sig_figs

QML_IMPORT_NAME = f"{ app_settings.APPNAME_LOWER}.classes"
QML_IMPORT_MAJOR_VERSION = 1
log = logging.getLogger(app_settings.APPNAME)


def _localize_rows(rows):
    """Localize preformatted numeric text in table rows."""
    return [{key: localize_num(value) for key, value in row.items()} for row in rows]


def _quantity_unit_suffix(field: NumField) -> str:
    """Return the field's currently selected display unit."""
    if field.unit is None:
        return ''
    return f" {field.unit_choices_display[field.get_unit_index()]}"


def _downsample_plot_rows(rows, value_keys, max_points=1000):
    """Reduce chart-only rows while retaining endpoints and extrema in each bin."""
    if len(rows) <= max_points:
        return rows

    # Each bin contributes at most a minimum and maximum for every plotted series.
    # Keeping their original order avoids drawing a line backwards in time.
    interior = rows[1:-1]
    bin_count = max(1, (max_points - 2) // (2 * len(value_keys)))
    sampled = [rows[0]]
    for bin_index in range(bin_count):
        start = len(interior) * bin_index // bin_count
        stop = len(interior) * (bin_index + 1) // bin_count
        chunk = interior[start:stop]
        selected = set()
        for key in value_keys:
            selected.add(min(range(len(chunk)), key=lambda index: chunk[index][key]))
            selected.add(max(range(len(chunk)), key=lambda index: chunk[index][key]))
        sampled.extend(chunk[index] for index in sorted(selected))
    sampled.append(rows[-1])
    return sampled

class_pairs = {ChoiceField: ChoiceFormField,
               NumField: NumFormField,
               DistributionField: DistributionFormField,
               StringField: StringFormField,
               NumListField: NumListFormField,
               IntField: IntFormField,
               BoolField: BoolFormField,
               HyUncertainField: UncertainFormField,
               }


@QmlElement
class AnalysisResultsForm(ResultsForm):
    """Expose one analysis's submitted inputs and completed results to QML.

    Field controllers are created from the submitted state. Result properties read
    from the completed state returned by the analysis worker.
    """
    _analysis_type = ""

    def __init__(self, analysis_id: int, analysis_type: str, prelim_state, *args, **kwargs):
        """Initialize a controller for a submitted analysis.

        Parameters
        ----------
        analysis_id : int
            Unique, increasing identifier for the analysis.

        """
        self._analysis_type = analysis_type
        super().__init__(analysis_id=analysis_id, prelim_state=prelim_state)

    def update_from_state_object(self, state: State):
        """Replace the submitted state with a completed analysis state.

        Parameters
        ----------
        state : State
            Input and result data returned by the analysis worker.

        """
        self._state = state

        # create internal attributes and corresponding property of all analysis parameters
        for attr, value in self._state.__dict__.items():
            form_class = class_pairs.get(type(value), None)
            if form_class is not None:
                setattr(self, "_" + attr, form_class(param=value))

        super().finish_state_update()

    @Slot()
    def copy_error_details(self):
        """Copy the analysis error details to the system clipboard."""
        clipboard = QGuiApplication.clipboard()
        if clipboard is None:
            log.warning("No clipboard available; error details not copied")
            return
        clipboard.setText(self.error_message, QClipboard.Mode.Clipboard)

    # Note: can't create these dynamically or by property or setattr bc not stored in QtMetaObject
    seed = Property(IntFormField, fget=lambda self: self._seed)
    fuel_mix = Property(ChoiceFormField, fget=lambda self: self._fuel_mix)

    nozzle = Property(ChoiceFormField, fget=lambda self: self._nozzle)
    rel_phase = Property(ChoiceFormField, fget=lambda self: self._rel_phase)
    rel_p = Property(NumFormField, fget=lambda self: self._rel_p)
    rel_p_abs = Property(BoolFormField, fget=lambda self: self._rel_p_abs)
    rel_t = Property(NumFormField, fget=lambda self: self._rel_t)
    amb_p = Property(NumFormField, fget=lambda self: self._amb_p)
    amb_t = Property(NumFormField, fget=lambda self: self._amb_t)
    discharge = Property(NumFormField, fget=lambda self: self._discharge)
    humid = Property(NumFormField, fget=lambda self: self._humidity)

    leak_d = Property(NumFormField, fget=lambda self: self._leak_d)
    rel_angle = Property(NumFormField, fget=lambda self: self._rel_angle)

    # Plume params
    mole_contours = Property(NumFormField, fget=lambda self: self._mole_contours)
    plume_mass_flow = Property(NumFormField, fget=lambda self: self._plume_mass_flow)

    # Accum params
    is_blowdown = Property(BoolFormField, fget=lambda self: self._is_blowdown)
    rel_h = Property(NumFormField, fget=lambda self: self._rel_h)
    enclosure_h = Property(NumFormField, fget=lambda self: self._enclosure_h)
    floor_ceil_a = Property(NumFormField, fget=lambda self: self._floor_ceil_a)
    rel_wall_dist = Property(NumFormField, fget=lambda self: self._rel_wall_dist)
    ceil_xarea = Property(NumFormField, fget=lambda self: self._ceil_xarea)
    ceil_h = Property(NumFormField, fget=lambda self: self._ceil_h)
    floor_xarea = Property(NumFormField, fget=lambda self: self._floor_xarea)
    floor_h = Property(NumFormField, fget=lambda self: self._floor_h)
    tank_v = Property(NumFormField, fget=lambda self: self._tank_v)
    vent_flow = Property(NumFormField, fget=lambda self: self._vent_flow)
    t_max = Property(NumFormField, fget=lambda self: self._t_max)
    do_p_lines = Property(BoolFormField, fget=lambda self: self._do_p_lines)
    do_p_ts = Property(BoolFormField, fget=lambda self: self._do_p_ts)
    out_ts = Property(NumListFormField, fget=lambda self: self._out_ts)
    pair_ts = Property(NumListFormField, fget=lambda self: self._pair_ts)
    pair_ps = Property(NumListFormField, fget=lambda self: self._pair_ps)

    # QRA Params
    override_d01 = Property(NumFormField, fget=lambda self: self._override_d01)
    override_d1 = Property(NumFormField, fget=lambda self: self._override_d1)
    override_1 = Property(NumFormField, fget=lambda self: self._override_1)
    override_10 = Property(NumFormField, fget=lambda self: self._override_10)
    override_100 = Property(NumFormField, fget=lambda self: self._override_100)
    override_fail = Property(NumFormField, fget=lambda self: self._override_fail)

    pipe_l = Property(NumFormField, fget=lambda self: self._pipe_l)
    pipe_d = Property(NumFormField, fget=lambda self: self._pipe_d)
    pipe_od = Property(NumFormField, fget=lambda self: self._pipe_od)
    pipe_thick = Property(NumFormField, fget=lambda self: self._pipe_thick)

    overp_method = Property(ChoiceFormField, fget=lambda self: self._overp_method)
    overp_probit = Property(ChoiceFormField, fget=lambda self: self._overp_probit)
    tnt_factor = Property(NumFormField, fget=lambda self: self._tnt_factor)
    mach_speed = Property(ChoiceFormField, fget=lambda self: self._mach_speed)
    thermal_probit = Property(ChoiceFormField, fget=lambda self: self._thermal_probit)
    exposure_t = Property(NumFormField, fget=lambda self: self._exposure_time)

    # The surface a cryogenic release pools on; reported only for a liquid release.
    qra_pool_conductivity = Property(NumFormField, fget=lambda self: self._qra_pool_conductivity)
    qra_pool_diffusivity = Property(NumFormField, fget=lambda self: self._qra_pool_diffusivity)
    qra_pool_t_init = Property(NumFormField, fget=lambda self: self._qra_pool_t_init)

    detection = Property(NumFormField, fget=lambda self: self._detection)
    exclusion = Property(NumFormField, fget=lambda self: self._exclusion)
    mass_flow_leak = Property(ChoiceFormField, fget=lambda self: self._mass_flow_leak)
    mass_flow = Property(NumFormField, fget=lambda self: self._mass_flow)

    n_vehicles = Property(IntFormField, fget=lambda self: self._n_vehicles)
    n_fuelings = Property(NumFormField, fget=lambda self: self._n_fuelings)
    n_vehicle_days = Property(NumFormField, fget=lambda self: self._n_vehicle_days)

    n_compressors = Property(IntFormField, fget=lambda self: self._n_compressors)
    n_vessels = Property(IntFormField, fget=lambda self: self._n_vessels)
    n_valves = Property(IntFormField, fget=lambda self: self._n_valves)
    n_instruments = Property(IntFormField, fget=lambda self: self._n_instruments)
    n_joints = Property(IntFormField, fget=lambda self: self._n_joints)
    n_hoses = Property(IntFormField, fget=lambda self: self._n_hoses)
    n_filters = Property(IntFormField, fget=lambda self: self._n_filters)
    n_flanges = Property(IntFormField, fget=lambda self: self._n_flanges)
    n_exchangers = Property(IntFormField, fget=lambda self: self._n_exchangers)
    n_vaporizers = Property(IntFormField, fget=lambda self: self._n_vaporizers)
    n_arms = Property(IntFormField, fget=lambda self: self._n_arms)
    n_extra1 = Property(IntFormField, fget=lambda self: self._n_extra1)
    n_extra2 = Property(IntFormField, fget=lambda self: self._n_extra2)

    #
    # --- UQ QRA Params ---
    #
    uq_rel_p = Property(UncertainFormField, fget=lambda self: self._uq_rel_p)
    uq_rel_t = Property(UncertainFormField, fget=lambda self: self._uq_rel_t)
    uq_amb_p = Property(UncertainFormField, fget=lambda self: self._uq_amb_p)
    uq_amb_t = Property(UncertainFormField, fget=lambda self: self._uq_amb_t)

    uq_leak_d = Property(UncertainFormField, fget=lambda self: self._uq_leak_d)
    uq_rel_angle = Property(UncertainFormField, fget=lambda self: self._uq_rel_angle)

    # Pooling params
    pool_conductivity = Property(NumFormField, fget=lambda self: self._pool_conductivity)
    pool_diffusivity = Property(NumFormField, fget=lambda self: self._pool_diffusivity)
    pool_t_init = Property(NumFormField, fget=lambda self: self._pool_t_init)
    pool_flow = Property(NumFormField, fget=lambda self: self._pool_flow)
    pool_r_inflow = Property(NumFormField, fget=lambda self: self._pool_r_inflow)
    pool_t_sim = Property(NumFormField, fget=lambda self: self._pool_t_sim)
    pool_model = Property(ChoiceFormField, fget=lambda self: self._pool_model)

    @Property(bool, constant=True)
    def is_unchoked(self):
        return self.state is not None and self.state.is_unchoked()

    # =================
    # ==== RESULTS ====
    @Property(str, constant=True)
    def analysis_type(self):
        """Return the analysis type used to select its result page."""
        return self._analysis_type

    def _result(self, name: str, default=None):
        """Return a state result, or ``default`` when it is absent."""
        value = getattr(self.state, name, None) if self.state is not None else None
        return value if value is not None else default

    @Property(str, constant=True)
    def plume_plot(self):
        """Return the plume plot path."""
        result = self._result('plume_plot', "")
        return result

    @Property(str, constant=True)
    def plume_out_flow(self):
        """Return the plume mass flow rate in kg/s."""
        result = self._result('plume_out_flow')
        return num_text(result, '.3e') if result is not None else ""

    @Property(str, constant=True)
    def plume_contour_dicts(self):
        """Return formatted plume contours as JSON."""
        lst = self._result('plume_contour_dicts', [])

        contour_dicts = []
        for elem in lst:
            contour_dicts.append({
                'contour': elem['contour'],
                'stream': round(elem['stream'], 2),
                'hmin': round(elem['hmin'], 2),
                'hmax': round(elem['hmax'], 2),
                'vmin': round(elem['vmin'], 2),
                'vmax': round(elem['vmax'], 2),
            })
        lst_str = json.dumps(contour_dicts)
        return lst_str

    # ACCUMULATION
    @Property(str, constant=True)
    def acc_pressure_plot(self):
        """Return the accumulation pressure plot path."""
        result = self._result('acc_pressure_plot', "")
        return result

    @Property(str, constant=True)
    def acc_flam_plot(self):
        """Return the accumulation flammability plot path."""
        result = self._result('acc_flam_plot', "")
        return result

    @Property(str, constant=True)
    def acc_layer_plot(self):
        """Return the accumulation layer plot path."""
        result = self._result('acc_layer_plot', "")
        return result

    @Property(str, constant=True)
    def acc_traj_plot(self):
        """Return the accumulation trajectory plot path."""
        result = self._result('acc_traj_plot', "")
        return result

    @Property(str, constant=True)
    def acc_flow_plot(self):
        """Return the accumulation flow plot path."""
        result = self._result('acc_flow_plot', "")
        return result

    @Property(str, constant=True)
    def acc_data_dicts(self):
        """Return formatted accumulation data in standard units as JSON."""
        lst = self._result('acc_data_dicts', [])
        for elem in lst:
            try:
                if 'conc' in elem:
                    conc = elem['conc']
                    elem['conc'] = "NaN" if np.isnan(conc) else localize_num(np.format_float_scientific(conc, 3))

                if 'depth' in elem:
                    depth = elem['depth']
                    elem['depth'] = "NaN" if np.isnan(depth) else localize_num(np.format_float_scientific(depth, 3))

                if 'pres' in elem:
                    pres = elem['pres']
                    elem['pres'] = "NaN" if np.isnan(pres) else localize_num(np.format_float_scientific(pres, 3))

                if 'flow' in elem:
                    flow = elem['flow']
                    elem['flow'] = "NaN" if np.isnan(flow) else localize_num(np.format_float_scientific(flow, 3))
            except Exception:
                pass

        lst_str = json.dumps(lst)
        return lst_str

    @Property(str, constant=True)
    def acc_max_overp(self):
        """Return the maximum accumulation overpressure in Pa."""
        result = self._result('acc_max_overp')
        return f"{num_text(result, ',.2f')} Pa" if result is not None else ""

    @Property(str, constant=True)
    def acc_overp_t(self):
        """Return the time of maximum accumulation overpressure in seconds."""
        result = self._result('acc_overp_t')
        return f"{num_text(result, ',.2f')} s" if result is not None else ""

    @Property(str, constant=True)
    def jet_flux_plot(self):
        """Return the jet-flame heat-flux plot path."""
        return self._result('jet_flux_plot', "")

    @Property(str, constant=True)
    def jet_temp_plot(self):
        """Return the jet-flame temperature plot path."""
        return self._result('jet_temp_plot', "")

    @Property(str, constant=True)
    def jet_mass_flow(self):
        """Return the jet-flame mass flow rate in kg/s."""
        value = self._result('jet_mass_flow')
        return num_text(value, '.3e') if value is not None else ""

    @Property(str, constant=True)
    def jet_srad(self):
        """Return the jet flame's total radiative power in W."""
        value = self._result('jet_srad')
        return num_text(value, '.3e') if value is not None else ""

    @Property(str, constant=True)
    def jet_visible_len(self):
        """Return the visible flame length in meters."""
        value = self._result('jet_visible_len')
        return num_text(value, '.3f') if value is not None else ""

    @Property(str, constant=True)
    def jet_radiant_frac(self):
        """Return the jet flame's radiant fraction."""
        value = self._result('jet_radiant_frac')
        return num_text(value, '.3f') if value is not None else ""

    @Property(str)
    def jet_flux_data(self) -> str:
        """Format the snapshot without mutation when the result table refreshes."""
        rows = []
        for point in self._result('jet_flux_data', []):
            rows.append(point | {'flux': num_text(point['flux'], '.3e')})
        return json.dumps(rows)

    # === UNCONF OVERP RESULTS
    def _uo_result(self):
        return self._result('uo_results', {})

    @Property(str, constant=True)
    def uo_overp_plot(self):
        """Return the unconfined-overpressure plot path."""
        res = self._uo_result()
        return res.get('overp_plot_filepath', '')

    @Property(str, constant=True)
    def uo_impulse_plot(self):
        """Return the unconfined-overpressure impulse plot path."""
        res = self._uo_result()
        return res.get('impulse_plot_filepath', '')

    @Property(str, constant=True)
    def uo_mass_flow(self):
        """Return the release mass flow rate in kg/s."""
        res = self._uo_result()
        val = res.get('mass_flow_rate', None)
        return num_text(val, '.3e') if val is not None else ""

    @Property(str, constant=True)
    def uo_flam_mass(self):
        """Return the flammable or detonable mass."""
        res = self._uo_result()
        val = res.get('flam_or_det_mass', None)
        return num_text(val, '.3e') if val is not None else ""

    @Property(str, constant=True)
    def uo_tnt_mass(self):
        """Return the TNT-equivalent mass."""
        res = self._uo_result()
        val = res.get('tnt_mass', None)
        return num_text(val, '.3e') if val is not None else ""

    @Property(str, constant=True)
    def uo_pos_data(self):
        """Return formatted effects at each evaluation position as JSON."""
        res = self._uo_result()
        impulses = res.get('impulses', [])
        overps = res.get('overpressures', [])
        pts = self._result('uo_points', [])
        data = []
        # The positions are an input and the effects at them are a result, so the two
        # only line up for an analysis that produced any. Walking the positions alone
        # would run off the end of the effects on every other analysis, whose form
        # still carries positions.
        for i in range(min(len(pts), len(impulses), len(overps))):
            pt = pts[i]
            row = {
                'x': pt[0],
                'y': pt[1],
                'z': pt[2],
                'impulse': localize_num(np.format_float_scientific(impulses[i], 3)),
                'overp': localize_num(np.format_float_scientific(overps[i], 3)),
            }
            data.append(row)
        return json.dumps(data)

    # === POOLING RESULTS ===
    def _pooling_result(self):
        return self._result('pooling_results', {})

    @Property(str, constant=True)
    def pooling_plot(self):
        """Return the pooling plot path."""
        res = self._pooling_result()
        return res.get('plot', '')

    @Property(str)
    def pooling_data(self):
        """Return display-formatted pooling table rows as JSON."""
        res = self._pooling_result()
        rows = res.get('table_data', [])
        return json.dumps([
            {'time': num_text(row['time'], '.5g'), 'radius': num_text(row['radius'], '.5g')}
            for row in rows
        ])

    @Property(str)
    def pooling_chart_data(self):
        """Return bounded, full-precision pooling rows for the interactive chart."""
        rows = self._pooling_result().get('table_data', [])
        return json.dumps(_downsample_plot_rows(rows, ('radius',)))

    @Property(str)
    def pooling_summary_data(self):
        """Return formatted common pooling summary values as JSON."""
        summary = self._pooling_result().get('summary', {})
        if not summary:
            return '[]'
        return json.dumps([
            {'label': 'Final radius', 'value': f"{num_text(summary['final_radius'], '.5g')} m"},
            {'label': 'Maximum radius', 'value': f"{num_text(summary['max_radius'], '.5g')} m"},
            {'label': 'Time at maximum radius',
             'value': f"{num_text(summary['time_at_max_radius'], '.5g')} s"},
        ])

    @Property(str)
    def pooling_gasp_chart_data(self):
        """Return bounded, full-precision GASP time-series rows as JSON."""
        rows = self._pooling_result().get('gasp_data', [])
        keys = ('height', 'velocity', 'mass', 'vaporization_flow')
        return json.dumps(_downsample_plot_rows(rows, keys))

    # ===================
    # === QRA RESULTS ===
    def _qra_result(self):
        return self._result('qra_results', {})

    @Property(str, constant=True)
    def qra_air(self):
        """Return the average individual risk."""
        res = self._qra_result()
        return num_text(res['air'], '.3e') if 'air' in res else ''

    @Property(str, constant=True)
    def qra_pll(self):
        """Return the potential loss of life."""
        res = self._qra_result()
        return num_text(res['total_pll'], '.3e') if 'total_pll' in res else ''

    @Property(str, constant=True)
    def qra_far(self):
        """Return the fatal accident rate."""
        res = self._qra_result()
        return num_text(res['far'], '.3e') if 'far' in res else ''

    # === QRA UQ RESULTS ===
    # A UQ run stores the same payload as a deterministic QRA (the one sample kept in
    # full), with a 'uq' block carrying every sample's risk metrics. The properties
    # above therefore describe the median sample; these describe the ensemble.
    def _qra_uq_result(self) -> dict:
        return self._qra_result().get('uq', {})

    @Property(bool, constant=True)
    def qra_is_uq(self):
        """Return whether the result contains an uncertainty study."""
        return bool(self._qra_uq_result())

    @Property(int, constant=True)
    def qra_uq_num_samples(self):
        """Return the number of evaluated samples."""
        return int(self._qra_uq_result().get('num_samples', 0))

    @Property(str, constant=True)
    def qra_uq_summary_data(self):
        """Return summary risk metrics as table-ready JSON."""
        summary = self._qra_uq_result().get('summary', {})
        return json.dumps(uq_result_data.summary_rows(summary))

    @Property(str, constant=True)
    def qra_uq_samples_data(self):
        """Return per-sample risk metrics as table-ready JSON."""
        samples = self._qra_uq_result().get('samples', [])
        return json.dumps(uq_result_data.sample_rows(samples))

    @Slot(result=str)
    def export_uq_samples(self) -> str:
        """Write full-precision samples to a CSV in the analysis output directory.

        Rows retain the study's sampling order.

        Returns
        -------
        str
            The written path, or ``''`` when no samples or output directory exist or
            the file cannot be written.
        """
        samples = self._qra_uq_result().get('samples', [])
        if not samples:
            return ''
        output_dir = self.state.get_output_dir()
        if output_dir is None:
            return ''

        name = (self.state.analysis_name.value or 'analysis').strip()
        # A name is free text and lands in a filename; keep it to something every
        # platform will accept.
        safe = ''.join(char if (char.isalnum() or char in '-_') else '_'
                       for char in name)[:40] or 'analysis'
        target = Path(output_dir) / f'{safe}_uq_samples.csv'

        try:
            with open(target, 'w', newline='', encoding='utf-8') as handle:
                writer = csv.writer(handle)
                writer.writerow(['sample', *uq_result_data.METRIC_LABELS.values()])
                for sample in samples:
                    writer.writerow([sample['idx'] + 1,
                                     *(repr(float(sample[metric]))
                                       for metric in uq_result_data.METRIC_LABELS)])
        except OSError as err:
            log.error("Could not write the UQ sample set to %s: %s", target, err)
            return ''
        log.info("Wrote %d UQ samples to %s", len(samples), target)
        return str(target)

    @Property('QStringList', constant=True)
    def qra_uq_sampled_input_choices(self):
        columns = self._qra_uq_result().get('sampled_inputs', [])
        return [column['label'] + (f" ({column['unit']})" if column['unit'] else '')
                for column in columns]

    @Slot(int, result=str)
    def qra_uq_sampled_values(self, index):
        columns = self._qra_uq_result().get('sampled_inputs', [])
        return json.dumps(uq_result_inputs.sampled_value_rows(columns, index))

    @Property(str, constant=True)
    def qra_uq_input_data(self):
        """Every input the run varied, as the study was built with it.

        Recorded by the analysis rather than reconstructed from the form.
        """
        rows = self._qra_uq_result().get('inputs', [])
        # '[]' rather than '': DataTable json-parses this unguarded when it populates
        # itself, and an empty string raises there.
        return json.dumps(rows) if rows else '[]'

    @Property(str, constant=True)
    def qra_uq_static_input_groups(self):
        """Return fixed inputs grouped for display, or an empty JSON array.

        Stored inputs describe the completed run and may be absent from older results.
        """
        rows = self._qra_uq_result().get('static_inputs', [])
        return json.dumps(uq_result_inputs.group_static_rows(rows)) if rows else '[]'

    @Property(str, constant=True)
    def qra_uq_ignition_data(self):
        """Return the run's ignition probabilities by release-rate band.

        A sampled band has no single probability; its distribution appears with the
        uncertain inputs.
        """
        rows = self._qra_uq_result().get('ignition_bands', [])
        return json.dumps(_localize_rows(rows)) if rows else '[]'

    @Property(bool, constant=True)
    def qra_uq_has_ignition_bands(self):
        """Return whether the result recorded ignition bands."""
        return bool(self._qra_uq_result().get('ignition_bands'))

    @Property(bool, constant=True)
    def qra_uq_has_static_inputs(self):
        """Return whether the result recorded fixed inputs."""
        return bool(self._qra_uq_result().get('static_inputs'))

    @Property(str, constant=True)
    def qra_uq_study_summary(self):
        """Return a summary of the study design and execution."""
        return uq_result_data.study_summary(self._qra_uq_result())

    @Property(str, constant=True)
    def qra_uq_detail_summary(self):
        """Return a summary of the selected representative sample."""
        return uq_result_data.detail_summary(self._qra_uq_result())

    @Property(str, constant=True)
    def qra_uq_distribution_chart_data(self):
        """Return risk-distribution series as chart-ready JSON."""
        series = uq_result_data.distribution_series(self._qra_uq_result())
        return json.dumps(series) if series else ''

    @Property(str)
    def qra_scenario_ranking_data(self):
        """Return scenario risk contributions as table-ready JSON."""
        res = self._qra_result()
        if 'leak_results' not in res:
            return ''
        leak_results = res['leak_results']

        data = []

        leak_result: dict
        for i, (leak_str, leak_result) in enumerate(leak_results.items()):
            for event_name, event_data in leak_result['outcomes'].items():
                pll = event_data['pll']
                if pll > 0.01:
                    pll = num_text(pll, '.0%')
                elif pll > 1e-4:
                    pll = num_text(pll, '.2%')
                elif pll > 1e-6:
                    pll = num_text(pll, '.4%')
                else:
                    pll = num_text(0, '.2%')

                n_events = event_data['freq']
                if n_events > 1:
                    n_events = num_text(n_events, '.0f')
                elif n_events > 0.01:
                    n_events = num_text(n_events, '.2f')
                else:
                    n_events = num_text(n_events, '.2e')

                dc = {
                    'scenario': f"{leak_str} release",
                    'outcome': event_name,
                    'events': n_events,
                    'pll': pll,
                }
                data.append(dc)
        result = json.dumps(data)
        return result

    @Property(str)
    def qra_scenario_ranking_chart_data(self):
        """Return PLL contributions by leak size and outcome as chart-ready JSON.

        Values are raw fractions of total risk. Outcomes with no contribution are
        omitted.
        """
        res = self._qra_result()
        if 'leak_results' not in res:
            return ''
        leak_items = list(res['leak_results'].items())
        n = len(leak_items)

        leak_labels = []
        outcomes = {}  # outcome name -> per-leak-size PLL fraction, index-aligned
        for i, (leak_str, leak_result) in enumerate(leak_items):
            leak_labels.append(f"{leak_str} release")
            for event_name, event_data in leak_result['outcomes'].items():
                outcomes.setdefault(event_name, [0.0] * n)
                outcomes[event_name][i] = event_data['pll']

        datasets = [{'outcome': name, 'pll': vals}
                    for name, vals in outcomes.items() if sum(vals) > 0]
        return json.dumps({'leak_labels': leak_labels, 'datasets': datasets})

    @Property(str)
    def qra_leak_frequency_chart_data(self):
        """Return annual leak frequency by leak size as chart-ready JSON."""
        res = self._qra_result()
        if 'leak_results' not in res:
            return ''
        leak_labels, frequencies = [], []
        for leak_str, leak_result in res['leak_results'].items():
            leak_labels.append(f"{leak_str} release")
            frequencies.append(leak_result['frequency'])
        return json.dumps({'leak_labels': leak_labels, 'frequencies': frequencies})

    @Property(str)
    def qra_scenario_outcome_chart_data(self):
        """Return event-tree outcome probabilities as chart-ready JSON.

        Values are raw fractions; outcomes for each leak size sum to one.
        """
        res = self._qra_result()
        if 'leak_results' not in res:
            return ''
        leak_items = list(res['leak_results'].items())
        n = len(leak_items)

        leak_labels = []
        outcomes = {}  # outcome name -> per-leak-size probability, index-aligned
        for i, (leak_str, leak_result) in enumerate(leak_items):
            leak_labels.append(f"{leak_str} release")
            for event_name, event_data in leak_result['outcomes'].items():
                outcomes.setdefault(event_name, [0.0] * n)
                outcomes[event_name][i] = event_data['prob']

        datasets = [{'outcome': name, 'probs': vals} for name, vals in outcomes.items()]
        return json.dumps({'leak_labels': leak_labels, 'datasets': datasets})

    @Property(str)
    def qra_scenario_details_data(self):
        """Return leak scenario details as table-ready JSON."""
        res = self._qra_result()
        if 'leak_results' not in res:
            return ''
        leak_results = res['leak_results']
        data = []

        leak_result: dict
        for i, (leak_str, leak_result) in enumerate(leak_results.items()):
            dc = {
                'leak': f"{leak_str} release",
                'flow': num_text(leak_result['discharge_rate'], '.3e'),
                'leak_d': num_text(leak_result['leak_diam'], '.3e'),
                'f_release': num_text(leak_result['frequency'], '.3e'),
            }
            data.append(dc)

        result = json.dumps(data)
        return result

    @Property(str)
    def qra_scenario_outcome_data(self):
        """Return event-tree outcomes as table-ready JSON."""
        res = self._qra_result()
        if 'leak_results' not in res:
            return ''

        # These labels match the backend event-tree end states in qra/analysis.py.
        event_keys = ['Shutdown', 'No Ignition', 'Jet Fire', 'Jet Explosion', 'Pool Explosion']
        leak_keys = ['r0d01', 'r0d1', 'r1', 'r10', 'r100']
        leak_results = res['leak_results']
        data = []
        # array of data per leak size but we need per event
        for evt in event_keys:
            dc = dict(outcome=evt, r0d01='', r0d1='', r1='', r10='', r100='')

            leak_result: dict
            for j, (_, leak_result) in enumerate(leak_results.items()):
            # for j, leak_size_str in enumerate(res['leak_results']):
                event_dict = leak_result['outcomes'][evt]
                p_evt = event_dict['prob']
                dc[leak_keys[j]] = num_text(p_evt, '.3%')
            data.append(dc)

        result = json.dumps(data)
        return result

    # The component cut sets, in report order. Shared by the cut set table and the
    # component leak chart so the two can never drift apart.
    _CUT_SET_COMPONENTS = [
        ('compressor', 'Compressor'), ('vessel', 'Vessel'), ('valve', 'Valve'),
        ('instrument', 'Instrument'), ('joint', 'Joint'), ('hose', 'Hose'),
        ('pipe', 'Pipe'), ('filter', 'Filter'), ('flange', 'Flange'),
        ('exchanger', 'Heat exchanger'), ('vaporizer', 'Vaporizer'), ('arm', 'Loading arm'),
        ('extra1', 'Extra component #1'), ('extra2', 'Extra component #2'),
    ]

    def _component_leak_matrix(self):
        """Return raw component leak frequencies by leak size.

        Each row contains a label and one value per leak size. A value is ``None``
        when a user override makes the component breakdown inapplicable.
        """
        res = self._qra_result()
        if 'leak_results' not in res:
            return [], []

        overrides = self._leak_overrides()
        leak_labels = [str(k) for k in res['leak_results'].keys()]
        rows = []
        for comp, label in self._CUT_SET_COMPONENTS:
            values = []
            for j, leak_size_str in enumerate(res['leak_results']):
                leak = res['leak_results'][leak_size_str]
                if overrides[j] and comp in leak['component_leaks']:
                    values.append(float(leak['component_leaks'][comp]))
                else:
                    values.append(None)
            rows.append((label, values))
        return leak_labels, rows

    @staticmethod
    def _contributes(values):
        """Return whether a component row should be displayed.

        Missing and all-zero rows have no component leak frequency to plot.
        """
        present = [v for v in values if v is not None]
        return any(v > 0 for v in present)

    def _leak_overrides(self):
        """Return whether each leak size uses its fault-tree frequency."""
        return [
            self.state.override_d01.is_null,
            self.state.override_d1.is_null,
            self.state.override_1.is_null,
            self.state.override_10.is_null,
            self.state.override_100.is_null,
        ]

    @Property(str)
    def qra_component_leak_chart_data(self):
        """Return component leak frequencies as chart-ready JSON.

        Components are ranked by total frequency. Dispenser failures are excluded
        because their larger scale would obscure component frequencies.
        """
        leak_labels, rows = self._component_leak_matrix()
        if not leak_labels:
            return ''

        shown = [(label, values) for label, values in rows if self._contributes(values)]
        shown.sort(key=lambda row: sum(v for v in row[1] if v), reverse=True)
        return json.dumps({
            'components': [label for label, _ in shown],
            'leak_labels': leak_labels,
            'values': [values for _, values in shown],
        })

    @Property(str)
    def qra_cut_set_data(self):
        """Return fault-tree cut sets as table-ready JSON."""
        res = self._qra_result()
        if 'leak_results' not in res:
            return ''

        def rdnum(num):
            sig_figs = 6
            return num_text(round_to_sig_figs(num, sig_figs), '.3e')

        def make_leak100_dict(label, val):
            return dict(cutSet=label, r0d01='', r0d1='', r1='', r10='', r100=rdnum(val))

        data = []

        overrides = self._leak_overrides()
        # TODO: this override happens in the back-end, so it shouldn't also happen here
        override_row = {
            'cutSet': 'Fluid release (override)',
            'r0d01': '-' if overrides[0] else rdnum(res['leak_results']['0.01%']['frequency']),
            'r0d1': '-' if overrides[1] else rdnum(res['leak_results']['0.1%']['frequency']),
            'r1': '-' if overrides[2] else rdnum(res['leak_results']['1%']['frequency']),
            'r10': '-' if overrides[3] else rdnum(res['leak_results']['10%']['frequency']),
            'r100': '-' if overrides[4] else rdnum(res['leak_results']['100%']['frequency']),
        }
        data.append(override_row)
        data.append(dict(cutSet='', r0d01='', r0d1='', r1='', r10='', r100=''))  # empty spacer row

        leak_keys = ['r0d01', 'r0d1', 'r1', 'r10', 'r100']

        # Components absent from the facility report zero at every leak size; listing
        # them cost a third of the table's height and said nothing. The count of what
        # was dropped is published separately so the GUI can say so rather than just
        # showing a shorter table.
        _, component_rows = self._component_leak_matrix()
        for label, values in component_rows:
            if not self._contributes(values):
                continue
            component_row = dict(cutSet=f"{label} leak", r0d01='', r0d1='', r1='', r10='', r100='')
            for j, value in enumerate(values):
                component_row[leak_keys[j]] = '' if value is None else rdnum(value)
            data.append(component_row)

        data.append(dict(cutSet='', r0d01='', r0d1='', r1='', r10='', r100=''))  # empty spacer row

        # TODO: this override happens in the back-end, so it shouldn't also happen here
        if overrides[4]:  # skip all these if 100% leak override provided
            leak100 = res['leak_results']['100%']
            disp_failures = leak100['dispenser_failures']
            use_fail_override = not self.state.override_fail.is_null
            if use_fail_override:
                dc = make_leak100_dict('100% fluid release from accidents and shutdown failures (set by user)',
                                       disp_failures['freq_failure'])
                data.append(dc)
            else:
                data.append(make_leak100_dict('100% fluid release from accidents and shutdown failures',disp_failures['freq_failure']))
                data.append(make_leak100_dict('Overpressure during fueling induces rupture', disp_failures['freq_overp_rupture']))
                data.append(make_leak100_dict('Release due to drive-offs', disp_failures['freq_driveoff']))
                data.append(make_leak100_dict('Nozzle release', disp_failures['freq_nozzle_release']))
                data.append(make_leak100_dict('Manual valve fails to close', disp_failures['freq_mvalve_ftc']))
                data.append(make_leak100_dict('Solenoid valves fail to close', disp_failures['freq_svalves_ftc']))

        result = json.dumps(data)
        return result

    @Property(str)
    def qra_thermal_plots(self):
        """Return thermal-radiation plot paths as JSON."""
        res = self._qra_result()
        result = res.get('qrad_plot_files', [])
        return json.dumps(result)

    @Property(str)
    def qra_overp_plots(self):
        """Return overpressure plot paths as JSON."""
        res = self._qra_result()
        result = res.get('overp_plot_files', [])
        return json.dumps(result)

    @Property(str)
    def qra_impulse_plots(self):
        """Return impulse plot paths as JSON."""
        res = self._qra_result()
        result = res.get('impulse_plot_files', [])
        return json.dumps(result)

    @Property(str)
    def qra_thermal_data(self):
        """Return thermal radiation by position as table-ready JSON."""
        res = self._qra_result()
        if 'positions' not in res:
            return ''

        data = []
        locs = res['positions']  # shape num_pos x 3
        all_qrads = res['position_qrads']  # shape 5 x num_pos
        for i in range(len(locs)):
            loc = locs[i]
            qrads = all_qrads[:, i]
            dc = {
                'idx': int(i+1),
                'x': num_text(loc[0], '.1f'),
                'y': num_text(loc[1], '.1f'),
                'z': num_text(loc[2], '.1f'),
                'r0d01': num_text(qrads[0], '.3e'),
                'r0d1': num_text(qrads[1], '.3e'),
                'r1': num_text(qrads[2], '.3e'),
                'r10': num_text(qrads[3], '.3e'),
                'r100': num_text(qrads[4], '.3e'),
            }
            data.append(dc)
        result = json.dumps(data)
        return result

    @Property(str)
    def qra_overp_data(self):
        """Return overpressure by position as table-ready JSON."""
        res = self._qra_result()
        if 'positions' not in res:
            return ''

        data = []
        locs = res['positions']
        all_overps = res['position_overps']
        for i in range(len(locs)):
            overps = all_overps[:, i]
            loc = locs[i]
            dc = {
                'idx': int(i+1),
                'x': num_text(loc[0], '.1f'),
                'y': num_text(loc[1], '.1f'),
                'z': num_text(loc[2], '.1f'),
                'r0d01': num_text(overps[0], '.3e'),
                'r0d1': num_text(overps[1], '.3e'),
                'r1': num_text(overps[2], '.3e'),
                'r10': num_text(overps[3], '.3e'),
                'r100': num_text(overps[4], '.3e'),
            }
            data.append(dc)
        result = json.dumps(data)
        return result

    @Property(str)
    def qra_impulse_data(self):
        """Return impulse by position as table-ready JSON."""
        res = self._qra_result()
        if 'positions' not in res:
            return ''

        data = []
        locs = res['positions']
        all_impulses = res['position_impulses']
        for i in range(len(locs)):
            impulses = all_impulses[:, i]
            loc = locs[i]
            dc = {
                'idx': int(i+1),
                'x': num_text(loc[0], '.1f'),
                'y': num_text(loc[1], '.1f'),
                'z': num_text(loc[2], '.1f'),
                'r0d01': num_text(impulses[0], '.3e'),
                'r0d1': num_text(impulses[1], '.3e'),
                'r1': num_text(impulses[2], '.3e'),
                'r10': num_text(impulses[3], '.3e'),
                'r100': num_text(impulses[4], '.3e'),
            }
            data.append(dc)
        result = json.dumps(data)
        return result

    def _qra_position_effect_data(self, res_key):
        """Return one position-effect matrix as table-ready JSON."""
        res = self._qra_result()
        if 'positions' not in res:
            return ''
        data = []
        locs = res['positions']
        vals = res[res_key]
        for i in range(len(locs)):
            col = vals[:, i]
            loc = locs[i]
            data.append({
                'idx': int(i + 1),
                'x': num_text(loc[0], '.1f'), 'y': num_text(loc[1], '.1f'),
                'z': num_text(loc[2], '.1f'),
                'r0d01': num_text(col[0], '.3e'), 'r0d1': num_text(col[1], '.3e'),
                'r1': num_text(col[2], '.3e'), 'r10': num_text(col[3], '.3e'),
                'r100': num_text(col[4], '.3e'),
            })
        return json.dumps(data)

    def _qra_position_chart_data(self, values_key):
        """Return raw position effects as chart-ready JSON.

        The payload contains occupant positions and each leak size's effect at every
        position. It is empty until the analysis produces position results.
        """
        res = self._qra_result()
        if 'positions' not in res or values_key not in res:
            return ''
        positions = np.asarray(res['positions'], dtype=float)   # n_pos x 3
        values = np.asarray(res[values_key], dtype=float)       # n_leak x n_pos
        if 'leak_results' in res:
            leak_labels = [str(k) for k in res['leak_results'].keys()]
        else:
            leak_labels = [f"Leak {i + 1}" for i in range(values.shape[0])]
        return json.dumps({
            'positions': positions.tolist(),
            'leak_labels': leak_labels,
            'values': values.tolist(),
            # Radians from horizontal, for the source's direction arrow. Absent from a
            # result stored before it was recorded, which reads as the horizontal
            # release those runs almost all were.
            'rel_angle': float(res.get('rel_angle', 0.0)),
        })

    @Property(str)
    def qra_thermal_chart_data(self):
        """Return heat flux by position as chart-ready JSON."""
        return self._qra_position_chart_data('position_qrads')

    @Property(str)
    def qra_overp_chart_data(self):
        """Return overpressure by position as chart-ready JSON."""
        return self._qra_position_chart_data('position_overps')

    @Property(str)
    def qra_impulse_chart_data(self):
        """Return impulse by position as chart-ready JSON."""
        return self._qra_position_chart_data('position_impulses')

    @Property(str)
    def qra_pool_overp_chart_data(self):
        """Return pool-explosion overpressure as chart-ready JSON."""
        return self._qra_position_chart_data('position_pool_overps')

    @Property(str)
    def qra_pool_impulse_chart_data(self):
        """Return pool-explosion impulse as chart-ready JSON."""
        return self._qra_position_chart_data('position_pool_impulses')

    @Property(bool, constant=True)
    def qra_has_pool_effects(self):
        """Return whether the analysis produced pool-explosion effects."""
        return bool(self._qra_result().get('has_pool_effects', False))

    @Property(str)
    def qra_pool_overp_plots(self):
        """Return pool-explosion overpressure plot paths as JSON."""
        return json.dumps(self._qra_result().get('pool_overp_plot_files', []))

    @Property(str)
    def qra_pool_impulse_plots(self):
        """Return pool-explosion impulse plot paths as JSON."""
        return json.dumps(self._qra_result().get('pool_impulse_plot_files', []))

    @Property(str)
    def qra_pool_overp_data(self):
        """Return pool-explosion overpressure as table-ready JSON."""
        return self._qra_position_effect_data('position_pool_overps')

    @Property(str)
    def qra_pool_impulse_data(self):
        """Return pool-explosion impulse as table-ready JSON."""
        return self._qra_position_effect_data('position_pool_impulses')

    @Property(str, constant=True)
    def occupant_data(self):
        """Return occupant groups as JSON."""
        data = self.state.occupant_data if self.state is not None else ''
        return json.dumps(data)

    @Property(str, constant=True)
    def ignition_data(self):
        """Return ignition-probability bands as JSON."""
        data = self.state.ignition_data if self.state is not None else ''
        return json.dumps(data)

    @Property(bool, constant=True)
    def qra_pooling_relevant(self):
        """Return whether the liquid release can produce pool ignition."""
        return self.state is not None and self.state.rel_phase.value == 'liquid'

    @Property(str, constant=True)
    def qra_occupant_data(self):
        """Return analyzed occupant positions in meters as table-ready JSON.

        Standard units make rows comparable even when their inputs used different
        display units.
        """
        rows = self.state.occupant_positions if self.state is not None else []
        return json.dumps([
            {
                'descrip': row['descrip'].strip() or '(unnamed)',
                'x': num_text(x, 'g'), 'y': num_text(y, 'g'), 'z': num_text(z, 'g'),
                'hours': num_text(row['hours'], 'g'),
            }
            for row, (x, y, z) in ((row, model_utils.occupant_location(row)) for row in rows)
        ])

    @Property(int, constant=True)
    def qra_occupant_count(self):
        """Return the number of analyzed occupants."""
        rows = self.state.occupant_positions if self.state is not None else []
        return len(rows)

    @Property(str, constant=True)
    def qra_failure_data(self):
        """Return analyzed dispenser failure probabilities as JSON."""
        failures = self.state.dispenser_failures if self.state is not None else []
        return json.dumps([
            {'name': field.label,
             'probability': '' if field.value_raw is None else num_text(field.value_raw, '.6g')}
            for field in failures
        ])

    @Property(str, constant=True)
    def qra_component_leak_data(self):
        """Return component quantities and leak frequencies as table-ready JSON.

        All components are included, even when their quantity is zero. Missing
        frequency data remains blank, and pipe length retains its display unit.
        """
        if self.state is None:
            return json.dumps([])

        rows = []
        for key, fields in self.state.component_leak_freqs.items():
            count_field = self.state.component_counts[key]
            quantity = count_field.value
            row = {'name': fields[0].label,
                   'quantity': '' if quantity is None
                   else f"{num_text(quantity, 'g')}{_quantity_unit_suffix(count_field)}"}
            for slug, field in zip(LEAK_SIZE_SLUGS, fields):
                row[slug] = '' if field.value_raw is None else num_text(field.value_raw, '.4g')
            rows.append(row)
        return json.dumps(rows)

    @Property(str, constant=True)
    def qra_leak_override_data(self):
        """Return user-supplied release-frequency overrides as JSON."""
        if self.state is None:
            return json.dumps([])
        overrides = [getattr(self.state, f'override_{slug}') for slug in LEAK_SIZE_SLUGS]
        if all(field.value_raw is None for field in overrides):
            return json.dumps([])
        return json.dumps([
            {'size': LEAK_SIZE_LABELS[slug],
             'frequency': 'from fault tree' if field.value_raw is None else num_text(field.value_raw, '.4g')}
            for slug, field in zip(LEAK_SIZE_SLUGS, overrides)
        ])

    @Property(str, constant=True)
    def qra_fuel_composition(self):
        """Return blend concentrations as JSON, or an empty array for pure fuel."""
        if self.state is None:
            return json.dumps([])
        concentrations = self.state.get_conc_dict()
        if len(concentrations) <= 1:
            return json.dumps([])
        return json.dumps([{'species': name.title(), 'percent': num_text(value, 'g')}
                           for name, value in concentrations.items()])

    @Property(str, constant=True)
    def qra_ignition_data(self):
        """Return analyzed ignition probabilities as table-ready JSON.

        Recorded values preserve the submitted analysis when the form changes. Older
        results without a snapshot fall back to the state's ignition bands.
        """
        recorded = self._qra_result().get('ignition_bands')
        if recorded:
            return json.dumps(_localize_rows(recorded))

        bands = self.state.ignition_data if self.state is not None else []
        rows = []
        for band in bands:
            lo, hi = band.get('min'), band.get('max')
            if lo is None:
                rate = f"< {num_text(hi, 'g')}"
            elif hi is None:
                rate = f"≥ {num_text(lo, 'g')}"
            else:
                rate = f"{num_text(lo, 'g')} - {num_text(hi, 'g')}"
            rows.append({
                'rate': rate,
                'immed': num_text(band['immed'], 'g'),
                'delay': num_text(band['delay'], 'g'),
                'pooling': num_text(band.get('pooling', 0), 'g'),
            })
        return json.dumps(rows)
