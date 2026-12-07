#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

"""Load the real QML scene and fail on component-creation diagnostics.

The test drives the lazy form loader through every form because invalid image paths and
null-property bindings surface only when their components are created.
"""
import os
import sys
import unittest
from pathlib import Path

from PySide6.QtCore import (Q_ARG, QCoreApplication, QMetaObject, QObject, Qt,
                            qInstallMessageHandler, QtMsgType, QUrl, Slot)
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine, QQmlExpression, qmlContext
from PySide6.QtQuick import QQuickItem

from hyramgui import app_settings
from hyramgui.hygu.forms.fields_probabilistic import UncertainFormField
from hyramgui.hygu.models.fields import ChoiceField, IntField, StringField, NumField, NumListField, BoolField
from hyramgui.hygu.forms.fields import (StringFormField, IntFormField, BoolFormField, NumFormField,
                                        NumListFormField, ChoiceFormField)
from hyramgui.models.fields import DistributionField, HyUncertainField
from hyramgui.forms.fields import DistributionFormField
from hyramgui.hygu.displays import QueueDisplay
from hyramgui.forms.app import HyramAppForm
from hyramgui.forms.results import AnalysisResultsForm
from hyramgui.models.models import State

UI_DIR = Path(__file__).resolve().parents[2] / 'gui' / 'src' / 'hyramgui' / 'ui'

# Every form id handled by main.qml's changeForm() (see its property declarations).
FORM_IDS = ['state', 'plume', 'flame', 'accum', 'uo', 'pooling',
            'density', 'tank', 'mass', 'qra', 'qraUq']

# Substrings that mark a captured Qt message as a real QML problem (vs offscreen-platform noise).
_ERROR_HINTS = ('.qml', 'cannot ', 'unable to', 'is not defined', 'non-existent',
                'referenceerror', 'typeerror', 'binding loop', 'isn\'t', 'no such')

# Each known issue is a tuple of substrings that must all match a captured message.
# The empty baseline allows no known QML problems.
_KNOWN_ISSUES = ()

# A PySide6 installation without a fonts directory can warn at startup, including
# on Windows CI. This matches the 'cannot ' hint but describes the environment.
_ENV_NOISE = ('QFontDatabase: Cannot find font directory',)

_app = None
_messages = []


def _handler(mode, ctx, message):
    if mode in (QtMsgType.QtWarningMsg, QtMsgType.QtCriticalMsg, QtMsgType.QtFatalMsg):
        _messages.append(message)


def _is_known(message):
    return any(all(s in message for s in issue) for issue in _KNOWN_ISSUES)


def _is_env_noise(message):
    return any(s in message for s in _ENV_NOISE)


def _qml_problems(messages):
    return [m for m in messages
            if any(h in m.lower() for h in _ERROR_HINTS)
            and not _is_env_noise(m) and not _is_known(m)]


def setUpModule():
    global _app
    app_settings.BASE_DIR = Path(os.path.dirname(os.path.abspath(__file__)))
    app_settings.SESSION_DIR = app_settings.BASE_DIR.joinpath('out')
    app_settings.init()
    _app = QCoreApplication.instance() or QGuiApplication([])
    qInstallMessageHandler(_handler)


def tearDownModule():
    qInstallMessageHandler(None)


def _set_context_properties(engine, app_form, refs):
    """Mirror main.py: expose each db field as `<attr>_c` plus app_form/queue/session_dir_c."""
    ctx = engine.rootContext()
    class_pairs = {ChoiceField: ChoiceFormField, NumField: NumFormField,
                   DistributionField: DistributionFormField, StringField: StringFormField,
                   NumListField: NumListFormField, IntField: IntFormField, BoolField: BoolFormField,
                   HyUncertainField: UncertainFormField}
    for attr, value in app_form.db.__dict__.items():
        fc = class_pairs.get(type(value), None)
        if fc is not None:
            form_param = fc(param=value)
            refs[attr] = form_param
            ctx.setContextProperty(attr + '_c', form_param)
    refs['session_dir'] = StringFormField(param=app_form.db.session_dir)
    ctx.setContextProperty('app_form', app_form)
    ctx.setContextProperty('session_dir_c', refs['session_dir'])


class UrlReceiver(QObject):
    def __init__(self) -> None:
        super().__init__()
        self.urls = []

    @Slot(QUrl)
    def receive(self, url: QUrl) -> None:
        self.urls.append(url.toString())


class QmlLoadTestCase(unittest.TestCase):
    """Loads main.qml once, then exercises each form, asserting no QML warnings."""

    @classmethod
    def setUpClass(cls):
        cls.app_form = HyramAppForm()
        cls.queue = QueueDisplay()
        cls.app_form.set_queue(cls.queue)
        cls.app_form.set_app(_app)

        cls.engine = QQmlApplicationEngine()
        # Match main.py: register the app dir so hygu module imports (hygu.ui.*) resolve.
        cls.engine.addImportPath(str(UI_DIR.parent))
        cls._refs = {}
        _set_context_properties(cls.engine, cls.app_form, cls._refs)
        cls.queue_ref = cls.queue  # keep alive
        cls.engine.rootContext().setContextProperty('queue', cls.queue)

        _messages.clear()
        cls.engine.load(UI_DIR / 'main.qml')
        cls.load_messages = list(_messages)
        roots = cls.engine.rootObjects()
        cls.root = roots[0] if roots else None

    @classmethod
    def tearDownClass(cls):
        # Destroy the QML engine deterministically while the QApplication is still alive.
        # Leaving it for Python GC at interpreter exit destroys it after Qt teardown has begun,
        # which segfaults (pytest exit 139 -> macOS "Python quit unexpectedly" dialog).
        import gc
        from shiboken6 import Shiboken
        cls.root = None
        if cls.engine is not None and Shiboken.isValid(cls.engine):
            cls.engine.clearComponentCache()
            Shiboken.delete(cls.engine)
        cls.engine = None
        # The Qt application belongs to the test process, not this scene.
        cls.app_form.set_app(None)
        cls.app_form.shutdown()
        cls._refs.clear()
        cls.app_form = None
        gc.collect()

    def test_main_qml_produces_a_root_object(self):
        self.assertIsNotNone(self.root, 'main.qml failed to load a root object')

    def test_main_qml_loads_without_qml_warnings(self):
        problems = _qml_problems(self.load_messages)
        self.assertEqual(problems, [], 'QML warnings while loading main.qml:\n  ' + '\n  '.join(problems))

    def test_application_menus(self):
        if sys.platform == 'darwin':
            menu_bar = self.root.findChild(QObject, 'macMenuBar')
            file_menu = self.root.findChild(QObject, 'macFileMenu')
            about = self.root.findChild(QObject, 'aboutHyRAMAction')
            self.assertIsNotNone(menu_bar)
            self.assertIsNotNone(file_menu)
            self.assertIsNotNone(about)
            self.assertIsNone(self.root.findChild(QObject, 'mainMenu'))
            expr = QQmlExpression(
                qmlContext(about), about,
                'role === Platform.MenuItem.ApplicationSpecificRole')
            has_application_role, undefined = expr.evaluate()
            self.assertFalse(undefined)
            self.assertFalse(expr.hasError(), str(expr.error()))
            self.assertTrue(has_application_role)
            titles_expr = QQmlExpression(
                qmlContext(menu_bar), menu_bar,
                'menus.filter(function(m) { return m.visible }).map(function(m) { return m.title }).join(",")')
            titles, undefined = titles_expr.evaluate()
            self.assertFalse(undefined)
            self.assertFalse(titles_expr.hasError(), str(titles_expr.error()))
            self.assertEqual(titles, 'File')
            self.assertEqual(about.property('text'), 'About HyRAM+')
            items_expr = QQmlExpression(
                qmlContext(file_menu), file_menu,
                'items.filter(function(i) { return !i.separator }).map(function(i) { return i.text }).join("|")')
            labels, undefined = items_expr.evaluate()
            self.assertFalse(undefined)
            self.assertFalse(items_expr.hasError(), str(items_expr.error()))
            self.assertEqual(labels.split('|'), [
                'New...', 'Open...', 'Save', 'Save As...', 'Open Settings',
                'Open Data Directory', 'Documentation ↗', 'About HyRAM+', 'Quit'])
            popup = self.root.findChild(QObject, 'aboutHyRAMDialog')
            self.assertFalse(popup.property('visible'))
            self.assertTrue(QMetaObject.invokeMethod(about, 'triggered', Qt.DirectConnection))
            _app.processEvents()
            self.assertTrue(popup.property('visible'))
            self.assertTrue(QMetaObject.invokeMethod(popup, 'close', Qt.DirectConnection))
            _app.processEvents()
            return
        menu_bar = self.root.findChild(QObject, 'mainMenu')
        help_menu = self.root.findChild(QObject, 'helpMenu')
        about = self.root.findChild(QObject, 'aboutHyRAMAction')
        self.assertIsNotNone(menu_bar)
        self.assertIsNotNone(help_menu)
        self.assertIsNotNone(about)
        expr = QQmlExpression(qmlContext(menu_bar), menu_bar,
                              'mainMenu.menus.map(function(m) { return m.title }).join(",")')
        titles, undefined = expr.evaluate()
        self.assertFalse(undefined)
        self.assertFalse(expr.hasError(), str(expr.error()))
        self.assertEqual(about.property('text'), 'About HyRAM+')
        self.assertEqual(titles, 'File,Help')
        self.assertEqual(help_menu.property('count'), 2)
        action_expr = QQmlExpression(qmlContext(help_menu), help_menu,
                                    'helpMenu.actionAt(1).text')
        action_text, undefined = action_expr.evaluate()
        self.assertFalse(undefined)
        self.assertFalse(action_expr.hasError(), str(action_expr.error()))
        self.assertEqual(action_text, 'About HyRAM+')
        popup = self.root.findChild(QObject, 'aboutHyRAMDialog')
        self.assertFalse(popup.property('visible'))
        self.assertTrue(QMetaObject.invokeMethod(about, 'trigger', Qt.DirectConnection))
        _app.processEvents()
        self.assertTrue(popup.property('visible'))
        self.assertTrue(QMetaObject.invokeMethod(popup, 'close', Qt.DirectConnection))
        _app.processEvents()

    def test_documentation_menu_opens_the_public_documentation(self) -> None:
        action = self.root.findChild(QObject, 'documentationAction')
        self.assertIsNotNone(action)
        self.assertEqual(action.property('text'), 'Documentation ↗')
        receiver = UrlReceiver()
        QDesktopServices.setUrlHandler('https', receiver, 'receive')
        try:
            method = 'triggered' if sys.platform == 'darwin' else 'trigger'
            self.assertTrue(QMetaObject.invokeMethod(action, method, Qt.DirectConnection))
            _app.processEvents()
            self.assertEqual(receiver.urls, ['https://sandialabs.github.io/hyram'])
        finally:
            QDesktopServices.unsetUrlHandler('https')

    def test_uq_sampling_navigation_uses_the_sampling_section_icon(self):
        sampling_nav = self.root.findChild(QObject, 'uqSamplingNavigation')
        self.assertIsNotNone(sampling_nav)
        self.assertEqual(sampling_nav.property('img'), 'dice-solid')

    def test_pressure_reference_buttons_restore_selection_with_history(self) -> None:
        self._reload_form('state')
        state = self.app_form.db
        snapshot = state.get_state_snapshot()
        absolute = self._find_named(self.root, 'absolutePressureButton')
        gauge = self._find_named(self.root, 'gaugePressureButton')
        self.assertIsNotNone(absolute)
        self.assertIsNotNone(gauge)
        pressure = state.rel_p.value_raw
        try:
            for button, is_absolute in ((gauge, False), (absolute, True)):
                QMetaObject.invokeMethod(button, 'click', Qt.DirectConnection)
                _app.processEvents()
                self.assertEqual(state.rel_p_abs.value, is_absolute)
                self.assertEqual(absolute.property('checked'), is_absolute)
                self.assertEqual(gauge.property('checked'), not is_absolute)
                self.assertEqual(state.rel_p.value_raw, pressure)
                self.app_form.undo()
                _app.processEvents()
                self.assertEqual(absolute.property('checked'), not is_absolute)
                self.assertEqual(gauge.property('checked'), is_absolute)
                self.app_form.redo()
                _app.processEvents()
                self.assertEqual(absolute.property('checked'), is_absolute)
                self.assertEqual(gauge.property('checked'), not is_absolute)
        finally:
            state.restore_from_snapshot(snapshot)
            _app.processEvents()

    def test_running_queue_entry_opens_compact_status_popup(self):
        result_container = self.root.findChild(QObject, 'resultContainer')
        status_popup = self.root.findChild(QObject, 'analysisStatusPopup')
        form = AnalysisResultsForm(101, 'qra', State())

        QMetaObject.invokeMethod(result_container, 'show', Qt.DirectConnection,
                                 Q_ARG('QVariant', form), Q_ARG('QVariant', 0))
        _app.processEvents()

        self.assertTrue(status_popup.property('visible'))
        self.assertFalse(result_container.property('visible'))
        QMetaObject.invokeMethod(status_popup, 'close', Qt.DirectConnection)

    def test_failed_queue_entry_opens_compact_status_popup(self):
        result_container = self.root.findChild(QObject, 'resultContainer')
        status_popup = self.root.findChild(QObject, 'analysisStatusPopup')
        state = State()
        state.has_error = True
        state.error_message = 'solver detail'
        form = AnalysisResultsForm(102, 'qra', State())
        form.update_from_state_object(state)

        QMetaObject.invokeMethod(result_container, 'show', Qt.DirectConnection,
                                 Q_ARG('QVariant', form), Q_ARG('QVariant', 0))
        _app.processEvents()

        self.assertTrue(status_popup.property('visible'))
        self.assertTrue(status_popup.property('failed'))
        self.assertEqual(status_popup.property('technicalDetails'), 'solver detail')
        self.assertFalse(result_container.property('visible'))
        QMetaObject.invokeMethod(status_popup, 'close', Qt.DirectConnection)

    def test_pooling_result_page_and_charts_compile(self):
        """The lazy result page and its Chart.js components compile without warnings."""
        _messages.clear()
        from PySide6.QtCore import QUrl
        from PySide6.QtQml import QQmlComponent

        page = QQmlComponent(self.engine, QUrl.fromLocalFile(
            str(UI_DIR / 'physics' / 'PoolingResultPage.qml')))
        self.assertEqual(page.status(), QQmlComponent.Status.Ready,
                         '\n'.join(error.toString() for error in page.errors()))

        component = QQmlComponent(self.engine, QUrl.fromLocalFile(
            str(UI_DIR / 'charts' / 'PoolRadiusChart.qml')))
        self.assertEqual(component.status(), QQmlComponent.Status.Ready,
                         '\n'.join(error.toString() for error in component.errors()))
        chart = component.createWithInitialProperties({
            'plotData': [
                {'time': 0.0, 'radius': 0.01},
                {'time': 1.0, 'radius': 0.125678901234},
            ]
        })
        _app.processEvents()

        problems = _qml_problems(_messages)
        self.assertEqual(problems, [], 'QML warnings while creating pooling chart:\n  ' +
                         '\n  '.join(problems))
        self.assertIsNotNone(chart, 'interactive pool-radius chart did not instantiate')
        self.assertTrue(chart.property('enabled'))
        chart.deleteLater()

        gasp_component = QQmlComponent(self.engine, QUrl.fromLocalFile(
            str(UI_DIR / 'charts' / 'GaspPoolChart.qml')))
        self.assertEqual(gasp_component.status(), QQmlComponent.Status.Ready,
                         '\n'.join(error.toString() for error in gasp_component.errors()))
        gasp_chart = gasp_component.createWithInitialProperties({
            'plotData': [
                {'time': 0.0, 'height': 0.0, 'velocity': 0.0,
                 'mass': 0.0, 'vaporization_flow': 0.0},
                {'time': 1.0, 'height': 0.01, 'velocity': 0.1,
                 'mass': 0.5, 'vaporization_flow': 0.02},
            ]
        })
        _app.processEvents()
        self.assertIsNotNone(gasp_chart, 'GASP chart did not instantiate')
        self.assertTrue(gasp_chart.property('enabled'))
        gasp_chart.deleteLater()
        _app.processEvents()

    def test_qra_position_plot_pills_switch_chart_variants(self):
        """QRA effect sections switch complete static and interactive plot groups."""
        from PySide6.QtCore import QUrl
        from PySide6.QtQml import QQmlComponent

        _messages.clear()
        component = QQmlComponent(self.engine, QUrl.fromLocalFile(
            str(UI_DIR / 'components' / 'EffectResultSection.qml')))
        self.assertEqual(component.status(), QQmlComponent.Status.Ready,
                         '\n'.join(error.toString() for error in component.errors()))
        chart_data = {
            'positions': [[1.0, 0.0, 2.0]],
            'leak_labels': ['0.01%', '0.1%', '1%', '10%', '100%'],
            'values': [[float(index + 1)] for index in range(5)],
            'rel_angle': 0.0,
        }
        section = component.createWithInitialProperties({
            'chartData': chart_data,
            'hasStaticPlots': True,
            'unitLabel': 'Heat Flux (W/m²)',
        })
        _app.processEvents()

        self.assertIsNotNone(section)
        pills = self._find_named(section, 'chartModePills')
        interactive = self._find_named(section, 'interactivePositionPlots')
        static = self._find_named(section, 'staticPositionPlots')
        self.assertIsNotNone(pills)
        self.assertTrue(interactive.property('visible'))
        self.assertFalse(static.property('visible'))

        section.setProperty('showInteractivePlots', False)
        _app.processEvents()
        self.assertFalse(interactive.property('visible'))
        self.assertTrue(static.property('visible'))
        self.assertFalse(pills.property('interactive'))

        section.setProperty('allowStaticPlots', False)
        _app.processEvents()
        self.assertTrue(interactive.property('visible'))
        self.assertFalse(static.property('visible'))
        self.assertFalse(pills.property('visible'))
        scale = self._find_named(section, 'sharedEffectColorScale')
        self.assertTrue(scale.property('checked'))

        section.setProperty('showInteractivePlots', True)
        _app.processEvents()
        self.assertTrue(interactive.property('visible'))
        self.assertFalse(static.property('visible'))
        self.assertEqual(_qml_problems(_messages), [],
                         'QML warnings while switching QRA position plots:\n  ' +
                         '\n  '.join(_qml_problems(_messages)))
        section.deleteLater()
        _app.processEvents()

    def test_pooling_input_form_has_all_controls(self):
        """The pooling form keeps every required input and its submit action visible."""
        self._reload_form('pooling')
        for name in (
                'poolMassFlowField', 'poolInflowRadiusField', 'poolSimulationTimeField',
                'poolModelField', 'poolConductivityField', 'poolDiffusivityField',
                'poolSurfaceTemperatureField', 'poolAnalyzeButton'):
            control = self._find_named(self.root, name)
            self.assertIsNotNone(control, f'{name} missing from pooling form')
            self.assertTrue(control.property('visible'), f'{name} is not visible')

    def test_pooling_inputs_show_fixed_surface_units(self) -> None:
        self._reload_form('pooling')
        for slug, name, unit in (('pool_conductivity', 'poolConductivityField', 'W/(m-K)'),
                                 ('pool_diffusivity', 'poolDiffusivityField', 'm<sup>2</sup>/s')):
            with self.subTest(field=name):
                control = self._find_named(self.root, name)
                selectors = [child for child in control.findChildren(QObject)
                             if child.property('accessibleName') == self._refs[slug].label + ' units']
                self.assertEqual(len(selectors), 1)
                selector = selectors[0]
                self.assertTrue(selector.property('visible'))
                self.assertEqual(selector.property('count'), 1)
                self.assertEqual(selector.property('displayText'), unit)

    def test_changeform_sets_active_form_id(self):
        """Navigation round-trip: changeForm(id) updates activeFormId for every form.
        (That the form item actually loads is covered by the no-warnings test below.)"""
        self.assertIsNotNone(self.root)
        for form_id in FORM_IDS:
            self.root.changeForm(form_id, 1)
            _app.processEvents()
            self.assertEqual(self.root.property('activeFormId'), form_id,
                             f"changeForm('{form_id}') did not set activeFormId")

    def test_event_diagrams_open_from_help_in_both_qra_forms(self):
        for form_id in ('qra', 'qraUq'):
            with self.subTest(form=form_id):
                self._reload_form(form_id)
                self._open_tree_help('eventTreeHelp', 'EventSequenceDiagram.png')

    def test_fault_diagrams_open_from_help_for_every_leak_size(self):
        for form_id in ('qra', 'qraUq'):
            for tag, label, filename in (
                    ('001', '0.01%', 'FaultTree_0p01pct.png'),
                    ('01', '0.1%', 'FaultTree_0p1pct.png'),
                    ('1', '1%', 'FaultTree_1pct.png'),
                    ('10', '10%', 'FaultTree_10pct.png'),
                    ('100', '100%', 'FaultTree_100pct.png')):
                with self.subTest(form=form_id, size=label):
                    self._reload_form(form_id)
                    if form_id == 'qraUq':
                        container = self.root.findChild(QObject, 'uqParamContainer')
                        section = self._find_section(container, label + ' Leak Size')
                        self.assertIsNotNone(section)
                        section.setProperty('expanded', True)
                        _app.processEvents()
                    self._open_tree_help('faultTreeHelp' + tag, filename)

    def _open_tree_help(self, name: str, filename: str) -> None:
        help_item = self._find_named(self.root, name)
        self.assertIsNotNone(help_item)
        button = self._find_named(help_item, name + '.button')
        image = self._find_named(help_item, name + '.image')
        self.assertIsNotNone(button)
        self.assertIsNotNone(image)
        self.assertTrue(image.property('source').toString().endswith(filename))
        self.assertFalse(image.property('visible'))
        self.assertTrue(QMetaObject.invokeMethod(button, 'clicked', Qt.DirectConnection))
        _app.processEvents()
        self.assertTrue(image.property('visible'))
        self.assertGreater(image.property('width'), 0)
        self.assertGreater(image.property('height'), 0)
        ready = QQmlExpression(qmlContext(image), image, 'status === Image.Ready')
        value, undefined = ready.evaluate()
        self.assertFalse(undefined)
        self.assertFalse(ready.hasError(), str(ready.error()))
        self.assertTrue(value)

    def test_qra_override_disables_component_cell(self):
        """Flow test for the leak-size override feature: setting a release override disables that
        column's component cells. Drives the live QraForm scene via findChild and asserts the
        cell's `enabled` (a primitive the override binding drives)."""
        # With a release override set, the matching component cell loads disabled; with no
        # override it loads enabled. Reload the form each time so the binding re-evaluates.
        self._refs['override_d01'].value = 1.0e-5
        self._reload_form('qra')
        cell = self.root.findChild(QObject, 'compressorD01Cell')
        self.assertIsNotNone(cell, "compressorD01Cell not found in the loaded QraForm")
        self.assertFalse(cell.property('enabled'), "cell should load disabled when override is set")

        self._refs['override_d01'].value = None
        self._reload_form('qra')
        cell = self.root.findChild(QObject, 'compressorD01Cell')
        self.assertTrue(cell.property('enabled'), "cell should load enabled when no override")

    def test_uq_form_num_samples_and_override_disable(self):
        """Flow test for the UQ form: the num_samples control is present, and a release override
        disables the matching UQ component cell (validates the finding-#1 fix through the scene)."""
        self._refs['override_1'].value = None
        self._reload_form('qraUq')
        self.assertIsNotNone(self.root.findChild(QObject, 'numSamplesField'),
                             "numSamplesField not found in the loaded QraUqForm")
        cell = self._expand_leak_section('1% Leak Size', 'uqCompressor1Cell')
        self.assertTrue(cell.property('enabled'), "UQ cell should load enabled when no override")

        self._refs['override_1'].value = 1.0e-5
        self._reload_form('qraUq')
        cell = self._expand_leak_section('1% Leak Size', 'uqCompressor1Cell')
        self.assertFalse(cell.property('enabled'), "UQ cell should load disabled when override is set")
        self._refs['override_1'].value = None  # restore

    def _expand_leak_section(self, title, cell_name):
        """Opens a leak-size section and returns one of its component cells.

        The leak-size sections build their rows on first expansion, so nothing inside
        them exists in a form the user has not opened yet.
        """
        # From the form's own scroll container rather than the window: the sections are
        # Repeater delegates with no QObject parent, so they are reachable only through
        # the scene, and the container is the nearest thing to them that findChild sees.
        container = self.root.findChild(QObject, 'uqParamContainer')
        self.assertIsNotNone(container, 'uqParamContainer not found in the loaded QraUqForm')
        section = self._find_section(container, title)
        self.assertIsNotNone(section, f"'{title}' section not found in the loaded QraUqForm")
        section.setProperty('expanded', True)
        _app.processEvents()
        cell = self._find_named(container, cell_name)
        self.assertIsNotNone(cell, f"{cell_name} not found after expanding '{title}'")
        return cell

    @staticmethod
    def _find_named(obj, name, seen=None):
        """findChild through the scene, for items a Repeater built."""
        if seen is None:
            seen = set()
        key = QmlLoadTestCase._identity(obj)
        if key in seen:
            return None
        seen.add(key)
        if obj.property('objectName') == name:
            return obj
        for child in list(obj.children()) + QmlLoadTestCase._visual_children(obj):
            found = QmlLoadTestCase._find_named(child, name, seen)
            if found is not None:
                return found
        return None

    @staticmethod
    def _identity(obj):
        """A stable key for an object already visited.

        NOT id(): PySide makes a fresh Python wrapper each time an object is reached, and
        those wrappers are collected as the walk moves on, so id() values get recycled and
        whole subtrees read as already-seen. The C++ pointer is the object.
        """
        import shiboken6
        return shiboken6.getCppPointer(obj)[0]

    @staticmethod
    def _visual_children(obj):
        """An item's children in the scene, whatever its Python wrapper says.

        Two things make this awkward. Repeater delegates are parented into the scene
        visually but are not QObject children of anything, so children()/findChild never
        reaches them. And a QML-defined type (Section, SectionHeader) has no PySide
        binding, so it comes back as a bare QObject with no childItems() at all -- hence
        the cast, which is safe for anything that says it inherits QQuickItem.
        """
        # A window is not an item; everything in its scene hangs off its contentItem.
        if obj.inherits('QQuickWindow'):
            content = obj.property('contentItem')
            return [content] if content is not None else []
        if not obj.inherits('QQuickItem'):
            return []
        item = obj
        if not isinstance(item, QQuickItem):
            import shiboken6
            item = shiboken6.wrapInstance(shiboken6.getCppPointer(obj)[0], QQuickItem)
        return list(item.childItems())

    @staticmethod
    def _find_section(obj, title, seen=None):
        """Finds a section by its title, walking the scene rather than the QObject tree."""
        if seen is None:
            seen = set()
        key = QmlLoadTestCase._identity(obj)
        if key in seen:
            return None
        seen.add(key)
        if obj.property('title') == title:
            return obj
        for child in list(obj.children()) + QmlLoadTestCase._visual_children(obj):
            found = QmlLoadTestCase._find_section(child, title, seen)
            if found is not None:
                return found
        return None

    def test_settings_page_present(self):
        """The settings page (embedded in main.qml) exposes its session-directory selector."""
        self.assertIsNotNone(self.root.findChild(QObject, 'sessionDirSelector'),
                             "sessionDirSelector not found in the loaded settings page")

    def _reload_form(self, form_id):
        # Navigate away then back so the Loader rebuilds the form and re-evaluates bindings.
        # Flush DeferredDelete so the unloaded form's items are destroyed before we re-find a
        # child (otherwise findChild can return a stale item from a prior load).
        from PySide6.QtCore import QEvent
        self.root.changeForm('state', 1)
        _app.processEvents()
        _app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        _app.processEvents()
        self.root.changeForm(form_id, 1)
        _app.processEvents()

    def test_every_form_loads_without_qml_warnings(self):
        self.assertIsNotNone(self.root)
        failures = {}
        for form_id in FORM_IDS:
            _messages.clear()
            self.root.changeForm(form_id, 1)
            _app.processEvents()
            _app.processEvents()
            problems = _qml_problems(_messages)
            if problems:
                failures[form_id] = problems
        self.assertEqual(failures, {}, 'QML warnings while loading forms:\n' +
                         '\n'.join(f"  [{fid}]\n    " + '\n    '.join(msgs) for fid, msgs in failures.items()))


if __name__ == '__main__':
    unittest.main()


def test_event_loop_survives_scene_teardown() -> None:
    from PySide6.QtCore import QEventLoop, QTimer

    app = QGuiApplication.instance() or QGuiApplication([])
    loop = QEventLoop()
    timer = QTimer()
    timer.setSingleShot(True)
    delivered = []

    def on_timeout() -> None:
        delivered.append(True)
        loop.quit()

    timer.timeout.connect(on_timeout)
    timer.start(0)
    try:
        loop.exec()
    finally:
        timer.stop()
    assert delivered == [True], 'Scene teardown stopped the shared Qt event loop'
