#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

"""Fast GUI regressions for pooling results built from synthetic numeric payloads."""

import json
from pathlib import Path
import unittest

from PySide6.QtCore import QCoreApplication, QObject, QUrl, qInstallMessageHandler
from PySide6.QtGui import QGuiApplication, QTextDocument
from PySide6.QtQml import QQmlComponent, QQmlContext, QQmlEngine

from hyramgui import app_settings
from hyramgui.forms.results import AnalysisResultsForm
from hyramgui.models.enums import PoolModel
from hyramgui.models.models import State


UI_DIR = Path(__file__).resolve().parents[2] / 'gui' / 'src' / 'hyramgui' / 'ui'
STATIC_IMAGE = UI_DIR.parent / 'assets' / 'logo' / 'icon_512_mac.png'


def _payload(gasp=True):
    table = [
        {'time': 0.0, 'radius': 0.01},
        {'time': 1.23456789, 'radius': 0.23456789},
        {'time': 2.0, 'radius': 0.2},
    ]
    gasp_rows = [
        {'time': row['time'], 'height': 0.01 * index,
         'velocity': 0.1 * index, 'mass': 0.5 * index,
         'vaporization_flow': 0.02 * index}
        for index, row in enumerate(table)
    ] if gasp else []
    return {
        'table_data': table,
        'summary': {
            'final_radius': 0.2,
            'max_radius': 0.23456789,
            'time_at_max_radius': 1.23456789,
        },
        'gasp_data': gasp_rows,
        'plot': str(STATIC_IMAGE),
    }


def _form(gasp=True):
    submitted = State()
    submitted.pool_model.value = PoolModel.gasp if gasp else PoolModel.engineering
    completed = State()
    completed.pooling_results = _payload(gasp)
    form = AnalysisResultsForm(1, 'pooling', submitted)
    form.update_from_state_object(completed)
    return form


class PoolingResultFormRegressionTestCase(unittest.TestCase):
    """Pin the Python-to-QML presentation contract without running a solver."""

    @classmethod
    def setUpClass(cls):
        app_settings.init()

    def test_full_precision_chart_and_readable_table_are_separate(self):
        form = _form()

        self.assertEqual(json.loads(form.pooling_chart_data), _payload()['table_data'])
        self.assertEqual(json.loads(form.pooling_data), [
            {'time': '0', 'radius': '0.01'},
            {'time': '1.2346', 'radius': '0.23457'},
            {'time': '2', 'radius': '0.2'},
        ])

    def test_summary_labels_values_and_units_are_stable(self):
        self.assertEqual(json.loads(_form().pooling_summary_data), [
            {'label': 'Final radius', 'value': '0.2 m'},
            {'label': 'Maximum radius', 'value': '0.23457 m'},
            {'label': 'Time at maximum radius', 'value': '1.2346 s'},
        ])

    def test_gasp_choice_survives_analysis_snapshot(self):
        state = State()
        state.pool_model.set_value_from_key(PoolModel.gasp)
        restored = State()

        restored.restore_from_snapshot(state.get_state_snapshot())

        self.assertEqual(restored.pool_model.value, PoolModel.gasp)
        self.assertEqual(restored.pool_model.get_value_display(), 'GASP')

    def test_gasp_series_is_model_specific(self):
        self.assertEqual(json.loads(_form().pooling_gasp_chart_data),
                         _payload()['gasp_data'])
        self.assertEqual(json.loads(_form(gasp=False).pooling_gasp_chart_data), [])

    def test_long_chart_series_is_bounded_and_preserves_extrema(self):
        row_count = 10_001
        table = [
            {'time': float(index), 'radius': 100.0 if index == 4321 else float(index % 17)}
            for index in range(row_count)
        ]
        gasp_rows = [
            {'time': float(index), 'height': 200.0 if index == 1234 else 1.0,
             'velocity': -300.0 if index == 2345 else 2.0,
             'mass': 400.0 if index == 3456 else 3.0,
             'vaporization_flow': -500.0 if index == 4567 else 4.0}
            for index in range(row_count)
        ]
        form = _form()
        form._state.pooling_results['table_data'] = table
        form._state.pooling_results['gasp_data'] = gasp_rows

        radius_chart = json.loads(form.pooling_chart_data)
        gasp_chart = json.loads(form.pooling_gasp_chart_data)

        self.assertLessEqual(len(radius_chart), 1000)
        self.assertLessEqual(len(gasp_chart), 1000)
        self.assertEqual([radius_chart[0], radius_chart[-1]], [table[0], table[-1]])
        self.assertEqual([gasp_chart[0], gasp_chart[-1]], [gasp_rows[0], gasp_rows[-1]])
        self.assertEqual(max(row['radius'] for row in radius_chart), 100.0)
        self.assertEqual(max(row['height'] for row in gasp_chart), 200.0)
        self.assertEqual(min(row['velocity'] for row in gasp_chart), -300.0)
        self.assertEqual(max(row['mass'] for row in gasp_chart), 400.0)
        self.assertEqual(min(row['vaporization_flow'] for row in gasp_chart), -500.0)
        self.assertEqual(json.loads(form.pooling_data), [
            {'time': f"{row['time']:.5g}", 'radius': f"{row['radius']:.5g}"}
            for row in table
        ])


class PoolingResultPageRegressionTestCase(unittest.TestCase):
    """Create the real pooling result page and inspect its visible GUI contract."""

    messages = []

    @classmethod
    def setUpClass(cls):
        app_settings.init()
        cls.app = QCoreApplication.instance() or QGuiApplication([])
        cls.engine = QQmlEngine()
        cls.engine.addImportPath(str(UI_DIR.parent))
        qInstallMessageHandler(cls._message_handler)

    @classmethod
    def tearDownClass(cls):
        qInstallMessageHandler(None)
        from shiboken6 import Shiboken
        if Shiboken.isValid(cls.engine):
            cls.engine.clearComponentCache()
            Shiboken.delete(cls.engine)
        cls.engine = None

    @classmethod
    def _message_handler(cls, mode, context, message):
        cls.messages.append(message)

    def tearDown(self):
        from shiboken6 import Shiboken
        if (hasattr(self, 'page') and self.page is not None
                and Shiboken.isValid(self.page)):
            self.page.deleteLater()
        if (hasattr(self, 'stub') and self.stub is not None
                and Shiboken.isValid(self.stub)):
            self.stub.deleteLater()
        self.app.processEvents()
        self.page = None
        self.stub = None
        self.form = None
        self.context = None
        self.component = None
        self.stub_component = None

    def _load_page(self, gasp=True):
        self.stub_component = QQmlComponent(self.engine)
        self.stub_component.setData(
            b'import QtQuick\nItem { width: 1400; height: 1000; '
            b'function close() {} function removeItem(i) {} }',
            QUrl('pooling_test_stub.qml'))
        self.stub = self.stub_component.create()
        self.context = QQmlContext(self.engine.rootContext())
        self.context.setContextProperty('resultContainer', self.stub)
        self.context.setContextProperty('queueListView', self.stub)
        self.form = _form(gasp)

        self.messages.clear()
        self.component = QQmlComponent(
            self.engine, QUrl.fromLocalFile(str(UI_DIR / 'physics' / 'PoolingResultPage.qml')))
        self.page = self.component.createWithInitialProperties(
            {'pyform': self.form, 'parent': self.stub}, self.context)
        self.assertFalse(self.component.isError(),
                         '\n'.join(error.toString() for error in self.component.errors()))
        self.assertIsNotNone(self.page)
        self.page.metaObject().invokeMethod(self.page, 'updateContent')
        self.app.processEvents()
        self.assertEqual(self.messages, [], f'QML messages: {self.messages}')
        return self.page

    @staticmethod
    def _variant(value):
        return value.toVariant() if hasattr(value, 'toVariant') else value

    def test_analysis_parameters_include_surface_units(self) -> None:
        page = self._load_page()
        conductivity = page.findChild(QObject, 'poolConductivityResult')
        diffusivity = page.findChild(QObject, 'poolDiffusivityResult')
        self.assertIsNotNone(conductivity)
        self.assertIsNotNone(diffusivity)
        document = QTextDocument()
        document.setHtml(conductivity.property('text'))
        self.assertEqual(document.toPlainText(), 'Surface thermal conductivity: 1.4 W/(m-K)')
        document.setHtml(diffusivity.property('text'))
        self.assertEqual(document.toPlainText(), 'Surface thermal diffusivity: 0.000022 m2/s')

    def test_radius_plot_modes_toggle_and_table_is_populated(self):
        page = self._load_page()
        chart = page.findChild(QObject, 'poolRadiusChart')
        static_plot = page.findChild(QObject, 'poolRadiusStaticPlot')
        mode_pills = page.findChild(QObject, 'poolRadiusModePills')
        table = page.findChild(QObject, 'poolingDataTable')

        self.assertIsNotNone(chart)
        self.assertIsNotNone(static_plot)
        self.assertIsNotNone(mode_pills)
        self.assertTrue(chart.property('enabled'))
        self.assertTrue(chart.property('visible'))
        self.assertFalse(static_plot.property('visible'))
        self.assertEqual(static_plot.property('filename'), str(STATIC_IMAGE))
        self.assertEqual(table.property('nRows'), 3)

        mode_pills.setProperty('interactive', False)
        page.setProperty('showInteractiveRadius', False)
        self.app.processEvents()
        self.assertFalse(chart.property('visible'))
        self.assertTrue(static_plot.property('visible'))

    def test_summary_is_one_selectable_rich_text_document(self):
        page = self._load_page()
        summary = page.findChild(QObject, 'poolingSummary')

        summary.selectAll()

        selected = summary.property('selectedText')
        self.assertIn('Final radius', selected)
        self.assertIn('0.2 m', selected)
        self.assertIn('Maximum radius', selected)
        self.assertIn('Time at maximum radius', selected)

    def test_gasp_selector_switches_the_chart_quantity(self):
        page = self._load_page()
        selector = page.findChild(QObject, 'gaspMetricSelector')
        chart = page.findChild(QObject, 'gaspPoolChart')

        self.assertTrue(chart.property('visible'))
        expected = [
            ('height', 'Pool height', 'm'),
            ('velocity', 'Spreading velocity', 'm/s'),
            ('mass', 'Liquid mass', 'kg'),
            ('vaporization_flow', 'Vaporization mass flow rate', 'kg/s'),
        ]
        for index, (key, label, unit) in enumerate(expected):
            selector.setProperty('currentIndex', index)
            self.app.processEvents()
            self.assertEqual(chart.property('metricKey'), key)
            self.assertEqual(chart.property('metricLabel'), label)
            self.assertEqual(chart.property('unitLabel'), unit)

    def test_non_gasp_result_hides_the_model_specific_chart(self):
        page = self._load_page(gasp=False)
        chart = page.findChild(QObject, 'gaspPoolChart')

        self.assertFalse(chart.property('visible'))
        self.assertEqual(self._variant(page.property('gaspChartData')), [])
        self.assertEqual(len(self._variant(page.property('poolingSummaryData'))), 3)


if __name__ == '__main__':
    unittest.main()
