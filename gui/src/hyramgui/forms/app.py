#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import copy
import json
import logging
import re
from importlib.metadata import metadata as pkg_metadata, PackageNotFoundError

from ..hygu.forms.row_list import RowListModel
from ..hygu.models.models import ModelBase
from ..hygu.forms import forms

from PySide6.QtCore import Slot, QObject, Property, Signal
from PySide6.QtQml import QmlElement

from .. import app_settings
from ..hygu.utils.helpers import InputStatus, ValidationResponse, num_text
from ..models.enums import FuelMixType
from ..models.models import State
from ..models.analyses import (do_plume_analysis, do_accum_analysis, do_jet_flame_analysis,
                                      do_unconf_overp_analysis, do_pooling_analysis)
from ..models.qra_analyses import do_qra_uq_analysis, do_qra_analysis
from ..models.uq_statistics import MIN_SAMPLES_FOR_PERCENTILES
from ..models import uq_runner
from ..models import utils as model_utils
from ..forms.results import AnalysisResultsForm
from .positions import PositionTableForm

QML_IMPORT_NAME = "hyram.classes"
QML_IMPORT_MAJOR_VERSION = 1

log = logging.getLogger(app_settings.APPNAME)


def _read_dist_file(filename: str) -> str:
    """Reads a project text file that ships alongside the app.

    In a frozen build these files are bundled at the app root (CWD_DIR); running
    from source they live at the repository root. Returns '' if not found.
    """
    candidates = (
        app_settings.CWD_DIR.joinpath(filename),         # frozen bundle
        app_settings.BASE_DIR.parents[2].joinpath(filename),  # source tree (repo root)
    )
    for path in candidates:
        try:
            if path.is_file():
                return path.read_text(encoding='utf-8').strip()
        except OSError:
            continue
    return ''


def _flow_paragraphs(text: str) -> str:
    """Collapses hard-wrapped lines into flowing paragraphs, keeping blank-line breaks.

    The About screen renders plain text, so a file wrapped at a fixed column would
    otherwise show its line breaks mid-sentence.
    """
    paragraphs = re.split(r'\n\s*\n', text.strip())
    flowed = [' '.join(line.strip() for line in para.splitlines() if line.strip())
              for para in paragraphs]
    return '\n\n'.join(para for para in flowed if para)


@QmlElement
class HyramAppForm(forms.AppForm):
    """Top-level manager of GUI form, analysis thread, and analysis requests.

    Notes
    -----
    Qt signals use camelCase for consistency with QML coding style.

    """
    historyChanged = Signal()

    def __init__(self):
        """Initializes backend store and thread controller. """
        super().__init__(model_class=State)
        self.db.history_changed += lambda x: self.historyChanged.emit()

        self._occupant_rows = RowListModel(self.db.occupant_data, self)
        self._flame_positions = PositionTableForm(
            lambda: self.db.jet_flame_points, self.db.set_jet_flame_point_data,
            lambda: self.db.jet_flame_points_units,
            lambda units: self.db.set_physics_position_units('jet_flame_points', units), self)
        self._overpressure_positions = PositionTableForm(
            lambda: self.db.uo_points, self.db.set_uo_point_data,
            lambda: self.db.uo_points_units,
            lambda units: self.db.set_physics_position_units('uo_points', units), self)
        self.db.history_changed += self._refresh_editable_rows

        self._about_str = self._build_about_str()
        self._copyright_str = self._build_copyright_str()

    @Property(str, constant=True)
    def documentation_url(self) -> str:
        return app_settings.DOCUMENTATION_URL

    @Property(str, constant=True)
    def notional_nozzle_documentation_url(self) -> str:
        return app_settings.NOTIONAL_NOZZLE_DOCUMENTATION_URL

    @Property(str, constant=True)
    def accumulation_documentation_url(self) -> str:
        return app_settings.ACCUMULATION_DOCUMENTATION_URL

    def _refresh_editable_rows(self, _):
        self._occupant_rows.sync(self.db.occupant_data)
        self._flame_positions.refresh()
        self._overpressure_positions.refresh()

    @Property(QObject, constant=True)
    def occupant_rows(self):
        return self._occupant_rows

    @Property(QObject, constant=True)
    def flame_positions(self) -> QObject:
        return self._flame_positions

    @Property(QObject, constant=True)
    def overpressure_positions(self) -> QObject:
        return self._overpressure_positions

    @staticmethod
    def _build_about_str() -> str:
        """Assembles the About text from single sources of truth.

        Authors and maintainers come from the installed ``hyram`` package metadata,
        which setuptools derives from the project ``pyproject.toml`` at build time, so
        the GUI mirrors that list without duplicating it. The funding acknowledgement
        comes from the repository ``ACKNOWLEDGEMENTS.md``.
        """
        try:
            meta = pkg_metadata('hyram')
        except PackageNotFoundError:
            meta = None
        maintainers = (meta.get('Maintainer') if meta else '') or ''
        authors = (meta.get('Author') if meta else '') or ''

        # Drop Markdown headings so only the prose reaches the plain-text About box.
        ack_body = '\n'.join(line for line in _read_dist_file('ACKNOWLEDGEMENTS.md').splitlines()
                             if not re.match(r'\s*#{1,6}\s', line))
        acknowledgement = _flow_paragraphs(ack_body)

        sections = []
        if maintainers:
            sections.append(f"Maintainers (alphabetical): {maintainers}.")
        if authors:
            sections.append(f"Authors (alphabetical): {authors}.")
        if acknowledgement:
            sections.append(acknowledgement)
        return "\n\n".join(sections)

    @staticmethod
    def _build_copyright_str() -> str:
        """Reads the copyright statement from the project-level COPYRIGHT.txt."""
        body = _flow_paragraphs(_read_dist_file('COPYRIGHT.txt'))
        return f"Copyright {body}" if body else ''

    def check_form_valid(self, *args, **kwargs) -> bool:
        """Checks whether form state is valid. Triggers form alert display and continuous validation when invalid.

        Notes
        -----
        Default calls this on each history change.
        May receive misc. inputs from other events.

        Returns
        -------
        bool
            True if form state is valid.

        """
        valid_resp = self.db.check_valid()  # 3 is error, 2 is warning, 1 is info, 0 is no issues
        super()._toggle_form_alert(valid_resp)
        return valid_resp.status in [InputStatus.WARN, InputStatus.INFO, InputStatus.GOOD]

    @Slot(str)
    def do_log(self, msg):
        """Logs input message. Note: used by QML for logging. """
        self._log(msg)

    @Slot(result="QVariantList")
    def check_valid_shared_state(self):
        """Updates displayed state alert notifications based on stored status (i.e. after notification triggered). """
        resp = self.db.check_valid_shared_state()
        return [int(resp.status), resp.message]

    @Slot(result="QVariantList")
    def check_valid_qra(self):
        """Updates displayed QRA alert notifications based on stored status (i.e. after notification triggered). """
        resp = self.db.check_valid_qra()
        return [int(resp.status), resp.message]

    @Slot(result="QVariantList")
    def check_valid_qra_uq(self):
        """Updates displayed QRA (UQ) alert notifications based on stored status. """
        resp = self.db.check_valid_qra_uq()
        return [int(resp.status), resp.message]

    @Slot(result="QVariantList")
    def check_valid_accum(self):
        """Updates displayed QRA alert notifications based on stored status (i.e. after notification triggered). """
        resp = self.db.check_valid_accum()
        return [int(resp.status), resp.message]

    @Property(int, constant=True)
    def min_uq_samples_for_percentiles(self) -> int:
        """Minimum sample count used by the form and results page."""
        return MIN_SAMPLES_FOR_PERCENTILES

    @Slot(int, result=str)
    def estimate_uq_runtime(self, num_samples: int) -> str:
        """Return a coarse runtime estimate for the UQ form."""
        if num_samples < 1:
            return ''
        # The representative sample is evaluated once more for detailed results.
        seconds = ((num_samples + 1) * uq_runner.SECONDS_PER_SAMPLE
                   / uq_runner.worker_count(num_samples))
        if seconds < 90:
            return f"about {max(5, int(round(seconds / 5) * 5))} seconds"
        minutes = seconds / 60
        if minutes < 90:
            return f"about {int(round(minutes))} minutes"
        hours = minutes / 60
        return f"about {num_text(hours, '.1f')} hours".replace(',0 ', ' ').replace('.0 ', ' ')

    @Slot(result=str)
    def compute_tpd(self):
        result = self.db.compute_tpd()
        if result['status'] != 1:
            return result['message']
        else:
            return ''

    @Slot(result=str)
    def calc_tank_mass(self):
        result = self.db.compute_tank_mass()
        if result['status'] != 1:
            return result['message']
        else:
            return ''

    @Slot(result=str)
    def calc_mass_flow_blowdown(self):
        result = self.db.compute_mass_flow_blowdown()
        if result['status'] != 1:
            return result['message']
        else:
            return ''

    @Property(str)
    def etk_blowdown_plot(self):
        result = self.db.etk_blowdown_plot
        return result

    @Slot(int)
    def set_fuel_mix(self, mix_index):
        """Sets fuel mix from selected option. """
        mix_str = FuelMixType.keys[mix_index]
        self.db.set_fuel_mix(mix_str)

    @Slot(str)
    def allocate_remaining_conc(self, label):
        """Allocates remaining concentration to fuel specified by index. """
        self.db.allocate_remaining_conc(label)

    # Jet Flame funcs
    @Slot(int, str)
    def set_jet_flame_point_data(self, idx, json_str):
        """Sets data from JSON input. """
        try:
            lst = json.loads(json_str)
        except json.decoder.JSONDecodeError:
            resp = ValidationResponse(InputStatus.ERROR, 'Flame point invalid')
            self._toggle_form_alert(resp)
            return
        self.db.set_jet_flame_point_data(idx, lst)

    @Slot(int)
    def remove_jet_flame_point(self, index):
        self.db.remove_jet_flame_point(index)

    @Slot()
    def add_jet_flame_point(self):
        self.db.add_jet_flame_point()

    @Property(str, constant=True)
    def jet_flame_point_data(self):
        lst = self.db.jet_flame_points
        return json.dumps(lst)

    # Unconfined Overpressure funcs
    @Slot(int, str)
    def set_uo_point_data(self, idx, json_str):
        """Sets data from JSON input. """
        try:
            lst = json.loads(json_str)
        except json.decoder.JSONDecodeError:
            resp = ValidationResponse(InputStatus.ERROR, 'Overpressure point invalid')
            self._toggle_form_alert(resp)
            return
        self.db.set_uo_point_data(idx, lst)

    @Slot(int)
    def remove_uo_point(self, index):
        self.db.remove_uo_point(index)

    @Slot()
    def add_uo_point(self):
        self.db.add_uo_point()

    @Property(str, constant=True)
    def uo_point_data(self):
        lst = self.db.uo_points
        return json.dumps(lst)

    # =====================
    # === QRA FUNCTIONS ===
    @Slot(str)
    def set_occupant_data(self, json_str):
        """Sets occupant data from JSON input. """
        try:
            data = json.loads(json_str)
        except json.decoder.JSONDecodeError:
            resp = ValidationResponse(InputStatus.ERROR, 'Occupant group invalid')
            self._toggle_form_alert(resp)
            return
        self.db.set_occupant_data(data)

    # QML re-reads this when the state's diff keys change.
    @Property(str)
    def occupant_data(self):
        data = self.db.occupant_data
        return json.dumps(data)

    @Slot(str)
    def set_occupant_positions(self, json_str):
        """Sets deterministic occupant positions from JSON input. """
        try:
            data = json.loads(json_str)
        except json.decoder.JSONDecodeError:
            resp = ValidationResponse(InputStatus.ERROR, 'Occupant position invalid')
            self._toggle_form_alert(resp)
            return
        self.db.set_occupant_positions(data)

    @Property(str)
    def occupant_positions(self):
        data = self.db.occupant_positions
        return json.dumps(data)

    @Slot()
    def add_occupant_group(self):
        self.db.add_occupant_group()

    @Slot(int)
    def remove_occupant_group(self, index):
        self.db.remove_occupant_group(index)

    @Slot(int)
    def add_occupant_position(self, units):
        self.db.add_occupant_position(units)

    @Slot(int)
    def set_occupant_position_units(self, units):
        self.db.set_occupant_position_units(units)

    @Slot(int)
    def duplicate_occupant_position(self, index):
        self.db.duplicate_occupant_position(index)

    @Slot(int)
    def remove_occupant_position(self, index):
        self.db.remove_occupant_position(index)

    @Property(list, constant=True)
    def occupant_unit_names(self):
        """The position units, in the order the tables store them (see utils)."""
        return [name for name, _abbrev, _factor in model_utils.OCCUPANT_UNITS]

    @Property(list, constant=True)
    def occupant_unit_abbrevs(self):
        return [abbrev for _name, abbrev, _factor in model_utils.OCCUPANT_UNITS]

    @Property(list, constant=True)
    def occupant_distribution_names(self):
        """The position distributions, in the order the tables store them."""
        return [name for name, _key in model_utils.OCCUPANT_DISTRIBUTIONS]

    @Slot(int, str)
    def set_ignition_data(self, idx, json_str):
        """Sets ignition data from JSON input. """
        try:
            data = json.loads(json_str)
        except json.decoder.JSONDecodeError:
            resp = ValidationResponse(InputStatus.ERROR, 'Ignition data invalid')
            self._toggle_form_alert(resp)
            return
        self.db.set_ignition_data(idx, data)

    @Slot(int)
    def remove_ignition(self, index):
        self.db.remove_ignition(index)

    @Slot(float)
    def add_ignition(self, threshold):
        self.db.add_ignition(threshold)

    @Property(str, constant=True)
    def ignition_data(self):
        data = self.db.ignition_data
        return json.dumps(data)

    @Property(list, constant=True)
    def get_diff_keys(self):
        lst = self.db.get_diff()
        return lst

    @Property(bool, constant=True)
    def is_unchoked(self):
        return self.db.is_unchoked()

    @Slot(str)
    def request_analysis(self, analysis_type: str):
        """Handles analysis request by submitting valid data to thread and updating queue.

        Note: to accommodate additional forms, just pass an id that determines the form type and callbacks.

        """
        status = self.check_form_valid()
        if not status:
            return

        # check_form_valid only covers shared state; the QRA forms carry their own rules
        # (e.g. a component with no leak frequency data), and an error there must block
        # the run rather than only show a banner.
        qra_check = {'qra': self.db.check_valid_qra,
                     'uq_qra': self.db.check_valid_qra_uq}.get(analysis_type)
        if qra_check is not None:
            qra_resp = qra_check()
            if qra_resp.status == InputStatus.ERROR:
                self._toggle_form_alert(qra_resp)
                return

        if analysis_type == 'plume':
            analysis = do_plume_analysis
            tp_name = 'Plume'
        elif analysis_type == 'accum':
            analysis = do_accum_analysis
            tp_name = 'Accum.'
        elif analysis_type == 'flame':
            analysis = do_jet_flame_analysis
            tp_name = 'Flame'
        elif analysis_type == 'uo':
            analysis = do_unconf_overp_analysis
            tp_name = 'Overpressure'

        elif analysis_type == 'pooling':
            analysis = do_pooling_analysis
            tp_name = 'Pooling'

        elif analysis_type == 'qra':
            analysis = do_qra_analysis
            tp_name = 'QRA'

        elif analysis_type == 'uq_qra':
            analysis = do_qra_uq_analysis
            tp_name = 'QRA (UQ)'

        else:
            return

        # Snapshot the validated inputs so later edits cannot change this analysis.
        snapshot = self.db.get_state_snapshot()
        db_copy = type(self.db)()
        db_copy.restore_from_snapshot(snapshot)

        if db_copy.analysis_name.value in ["", None]:
            db_copy.analysis_name.value = f"Analysis {self.thread.get_curr_id() + 1} - {tp_name}"

        def register_result(analysis_id: int) -> None:
            ac = AnalysisResultsForm(analysis_id, analysis_type, db_copy)
            ac.request_overwrite_event += self.handle_child_requests_form_overwrite
            self.result_forms[analysis_id] = ac
            self.queue_controller.handle_new_analysis(ac)

        self.thread.request_new_analysis(
            state_data=db_copy,
            analysis_func=analysis,
            started_callback=self.analysis_started_callback,
            finished_callback=self.analysis_finished_callback,
            registered_callback=register_result,
        )

    def analysis_finished_callback(self, state_obj: type(ModelBase), results: dict):
        """Updates state of returned analysis with finalized data and sends it to its AnalysisController for final processing.
        Called via thread after processing pool finishes executing analysis.

        Parameters
        ----------
        state_obj : State
            state model object containing parameter and result data for specified analysis.

        results : dict
            analysis results including data and plots.

        """
        result_form = self.result_forms[state_obj.analysis_id]

        status = results['status']
        if status == -1:
            self._log('Skipping hydration - analysis encountered error.')
            state_obj.has_error = True
            state_obj.error = results.pop('error', None)
            state_obj.error_message = results.pop('message', '')

        elif status == 2:
            # Analysis canceled by user
            state_obj.has_error = False
            state_obj.was_canceled = True

        else:
            # Success so parse results
            state_obj.has_error = False
            state_obj.set_output_dir(results['output_dir'])

            analysis_type = results['analysis_type']
            if analysis_type == 'plume':
                state_obj.plume_plot = results.get('plot_fpath', None)
                state_obj.plume_out_flow = results.get('mass_flow', None)
                state_obj.plume_contour_dicts = results.get('contour_dicts', [])

            elif analysis_type == 'accum':
                state_obj.acc_pressure_plot = results.get('acc_pressure_plot', None)
                state_obj.acc_flam_plot = results.get('acc_flam_plot', None)
                state_obj.acc_layer_plot = results.get('acc_layer_plot', None)
                state_obj.acc_traj_plot = results.get('acc_traj_plot', None)
                state_obj.acc_flow_plot = results.get('acc_flow_plot', None)
                state_obj.acc_max_overp = results.get('max_overp', None)
                state_obj.acc_overp_t = results.get('overp_t', None)
                state_obj.acc_data_dicts = results.get('data_dicts', [])

            elif analysis_type == 'flame':
                state_obj.jet_flux_plot = results.get('flux_plot_fpath', None)
                state_obj.jet_temp_plot = results.get('temp_plot_fpath', None)
                state_obj.jet_mass_flow = results.get('mass_flow', None)
                state_obj.jet_srad = results.get('srad', None)
                state_obj.jet_visible_len = results.get('visible_len', None)
                state_obj.jet_radiant_frac = results.get('radiant_frac', None)
                state_obj.jet_flux_data = results.get('flux_data', [])

            elif analysis_type == 'pooling':
                state_obj.pooling_results = results['data']

            elif analysis_type == 'uo':
                state_obj.uo_results = results['data']

            # A UQ run's payload is the deterministic one for its representative
            # sample plus a 'uq' block, so both land in the same place and the
            # result form's QRA properties serve either.
            elif analysis_type in ('qra', 'uq_qra'):
                state_obj.qra_results = results['data']

        del results
        result_form.update_from_state_object(state_obj)

    @Slot()
    def load_new_form(self):
        """Clears form and loads deterministic demo as new data. """
        self.db.clear_save_file()
        self.db.load_demo_file_data()
        self.newMessageEvent.emit("Form reset to default values")

    @Slot()
    def load_demo1(self):
        """Loads deterministic analysis data from repo file. """
        self.db.load_demo_file_data('demo1')
        self.newMessageEvent.emit("Demo 1 loaded")

    @Slot()
    def load_demo2(self):
        """Loads Probabilistic analysis data from repo file. """
        self.db.load_demo_file_data('demo2')
        self.newMessageEvent.emit("Demo 2 loaded")
