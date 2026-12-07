#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from hyramgui import app_settings
from hyramgui.forms.results import AnalysisResultsForm
from hyramgui.models import analyses, models
from hyramgui.models.enums import PoolModel


class PoolingResultsTestCase(unittest.TestCase):
    """Exercise each pooling solver through the Python-to-QML result boundary."""

    @classmethod
    def setUpClass(cls):
        app_settings.init()

    def test_all_models_produce_saved_plot_and_json_table(self):
        original_session_dir = app_settings.SESSION_DIR
        self.addCleanup(setattr, app_settings, 'SESSION_DIR', original_session_dir)
        with TemporaryDirectory() as temp_dir:
            session_dir = Path(temp_dir)

            for analysis_id, pool_model in enumerate(PoolModel.keys, start=1):
                with self.subTest(pool_model=pool_model):
                    state = models.State()
                    state.pool_model.value = pool_model
                    params = state.get_prepped_param_dict()
                    params.update(session_dir=session_dir,
                                  analysis_name=f'Pool {pool_model}')

                    result = analyses.do_pooling_analysis(analysis_id, params, {})

                    self.assertEqual(result['status'], 1, result.get('message'))
                    # The worker owns the result payload handed to the GUI process. It
                    # must not leak NumPy arrays or a live Matplotlib figure across it.
                    json.dumps(result['data'])

                    completed = models.State()
                    completed.pooling_results = result['data']
                    form = AnalysisResultsForm(analysis_id, 'pooling', state)
                    form.update_from_state_object(completed)

                    chart_rows = json.loads(form.pooling_chart_data)
                    self.assertEqual(chart_rows, result['data']['table_data'])
                    self.assertTrue(chart_rows)
                    self.assertEqual(set(chart_rows[0]), {'time', 'radius'})
                    self.assertTrue(all(type(value) is float
                                        for row in result['data']['table_data']
                                        for value in row.values()))
                    self.assertTrue(all(math.isfinite(row['time'])
                                        and math.isfinite(row['radius'])
                                        for row in chart_rows))

                    table_rows = json.loads(form.pooling_data)
                    self.assertEqual(table_rows, [
                        {'time': f"{row['time']:.5g}",
                         'radius': f"{row['radius']:.5g}"}
                        for row in chart_rows
                    ])

                    summary = result['data']['summary']
                    max_row = max(chart_rows, key=lambda row: row['radius'])
                    self.assertEqual(summary, {
                        'final_radius': chart_rows[-1]['radius'],
                        'max_radius': max_row['radius'],
                        'time_at_max_radius': max_row['time'],
                    })
                    self.assertEqual(json.loads(form.pooling_summary_data), [
                        {'label': 'Final radius',
                         'value': f"{summary['final_radius']:.5g} m"},
                        {'label': 'Maximum radius',
                         'value': f"{summary['max_radius']:.5g} m"},
                        {'label': 'Time at maximum radius',
                         'value': f"{summary['time_at_max_radius']:.5g} s"},
                    ])

                    gasp_rows = json.loads(form.pooling_gasp_chart_data)
                    if pool_model == PoolModel.gasp:
                        self.assertEqual(len(gasp_rows), len(chart_rows))
                        self.assertEqual(set(gasp_rows[0]), {
                            'time', 'height', 'velocity', 'mass', 'vaporization_flow'
                        })
                        self.assertTrue(all(math.isfinite(value)
                                            for row in gasp_rows
                                            for value in row.values()))
                    else:
                        self.assertEqual(gasp_rows, [])

                    plot_path = Path(form.pooling_plot)
                    self.assertTrue(plot_path.is_file())
                    self.assertEqual(plot_path.parent, result['output_dir'])


if __name__ == '__main__':
    unittest.main()
