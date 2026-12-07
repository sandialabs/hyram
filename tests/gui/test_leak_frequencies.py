#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import unittest

from hyram.qra.defaults import get_default_leak_frequencies
from hyram.qra.fault_tree.component import valid_component_categories
from hyram.qra.uq.defaults import get_default_leak_freq_dists

from hyramgui import app_settings
from hyramgui.models import models
from hyramgui.models.enums import FuelMixType, PhaseType
from hyramgui.models.utils import create_component_multi_inputs
from hyramgui.hygu.utils.validation import InputStatus


# Each fuel and phase supplies leak frequencies for a different subset of the components,
# and the subsets are not in a common order.
FUELS = [(FuelMixType.h2, 'h2'), (FuelMixType.ch4, 'ch4'), (FuelMixType.c3h8, 'c3h8')]
PHASES = [(PhaseType.fluid, None), (PhaseType.sliq, 'liquid')]


class LeakFrequencyDefaultsTestCase(unittest.TestCase):
    """Every component row must show that component's own data, and nothing else."""

    def setUp(self):
        app_settings.init()
        self.state = models.State()

    def _select(self, fuel, phase):
        self.state.fuel_mix.set_from_model(fuel)
        self.state.rel_phase.set_from_model(phase)
        self.state.set_fuel_specific_parameters()

    def test_deterministic_defaults_match_the_backend(self):
        for fuel, name in FUELS:
            for phase, backend_phase in PHASES:
                with self.subTest(fuel=name, phase=backend_phase):
                    self._select(fuel, phase)
                    defaults = get_default_leak_frequencies(name, backend_phase)

                    for key, fields in self.state.component_leak_freqs.items():
                        if key not in defaults:
                            continue
                        for idx, field in enumerate(fields):
                            self.assertAlmostEqual(field.value, defaults[key][idx],
                                                   delta=abs(defaults[key][idx]) * 1e-4)

    def test_uq_defaults_match_the_backend(self):
        for fuel, name in FUELS:
            for phase, backend_phase in PHASES:
                with self.subTest(fuel=name, phase=backend_phase):
                    self._select(fuel, phase)
                    defaults = get_default_leak_freq_dists(name, backend_phase)

                    for key, fields in self.state.uq_component_leak_freqs.items():
                        if key not in defaults:
                            continue
                        for idx, field in enumerate(fields):
                            expected = defaults[key][idx].parameters
                            self.assertAlmostEqual(field.mu, expected['mu'], places=4)
                            self.assertAlmostEqual(field.sigma, expected['sigma'], places=4)

    def test_components_the_fuel_has_no_data_for_are_empty(self):
        for fuel, name in FUELS:
            for phase, backend_phase in PHASES:
                with self.subTest(fuel=name, phase=backend_phase):
                    self._select(fuel, phase)
                    defaults = get_default_leak_frequencies(name, backend_phase)

                    for key in valid_component_categories:
                        if key in defaults:
                            continue
                        for field in self.state.component_leak_freqs[key]:
                            self.assertIsNone(field.value)
                        for field in self.state.uq_component_leak_freqs[key]:
                            self.assertIsNone(field.mu)
                            self.assertIsNone(field.sigma)

    def test_switching_fuel_does_not_leave_the_previous_fuels_data_behind(self):
        """Gaseous hydrogen has compressor data; liquid hydrogen does not."""
        self._select(FuelMixType.h2, PhaseType.fluid)
        self.assertIsNotNone(self.state.component_leak_freqs['compressor'][0].value)

        self._select(FuelMixType.h2, PhaseType.sliq)
        for field in self.state.component_leak_freqs['compressor']:
            self.assertIsNone(field.value)
        for field in self.state.uq_component_leak_freqs['compressor']:
            self.assertIsNone(field.mu)


class LeakFrequencyValidationTestCase(unittest.TestCase):
    """An empty component is only a problem once the user asks for some of them."""

    def setUp(self):
        app_settings.init()
        self.state = models.State()
        self.state.fuel_mix.set_from_model(FuelMixType.h2)
        self.state.rel_phase.set_from_model(PhaseType.fluid)
        self.state.set_fuel_specific_parameters()

    def test_empty_component_with_zero_count_is_accepted(self):
        # Hydrogen has no heat exchanger data, and the default count is zero.
        self.assertEqual(self.state.n_exchangers.value, 0)
        self.assertEqual(self.state.check_valid_qra().status, InputStatus.GOOD)
        self.assertEqual(self.state.check_valid_qra_uq().status, InputStatus.GOOD)

    def test_empty_component_with_nonzero_count_is_an_error(self):
        self.state.n_exchangers.value = 2

        for resp in (self.state.check_valid_qra(), self.state.check_valid_qra_uq()):
            self.assertEqual(resp.status, InputStatus.ERROR)
            self.assertIn('Heat Exchanger', resp.message)

    def test_error_is_not_hidden_behind_the_non_hydrogen_fuel_warning(self):
        """Methane raises a warning, and is also a fuel with missing components."""
        self.state.fuel_mix.set_from_model(FuelMixType.ch4)
        self.state.rel_phase.set_from_model(PhaseType.sliq)
        self.state.set_fuel_specific_parameters()
        self.assertEqual(self.state.check_valid_qra().status, InputStatus.WARN)

        self.state.n_compressors.value = 1  # liquid methane has no compressor data
        self.assertEqual(self.state.check_valid_qra().status, InputStatus.ERROR)

    def test_filling_in_the_missing_frequencies_clears_the_error(self):
        self.state.n_exchangers.value = 2
        for field in self.state.component_leak_freqs['exchanger']:
            field.value = 1e-5

        self.assertEqual(self.state.check_valid_qra().status, InputStatus.GOOD)


class LeakFrequencyBackendHandoffTestCase(unittest.TestCase):
    """Nothing empty may reach the backend as a number."""

    def setUp(self):
        app_settings.init()
        self.state = models.State()
        self.state.session_dir.value = '.'
        self.state.fuel_mix.set_from_model(FuelMixType.h2)
        self.state.rel_phase.set_from_model(PhaseType.fluid)
        self.state.set_fuel_specific_parameters()

    def test_an_empty_uncertain_field_preps_to_none(self):
        params = self.state.get_prepped_param_dict()
        self.assertIsNone(params['uq_exchanger_d01'])
        self.assertIsNotNone(params['uq_valve_d01'])

    def test_empty_components_are_left_out_of_the_uq_inputs(self):
        params = self.state.get_prepped_param_dict()
        names = [multi_input.name for multi_input in create_component_multi_inputs(params)]

        self.assertIn('valve', names)
        self.assertNotIn('exchanger', names)

    def test_a_used_component_with_no_data_is_refused_rather_than_scored_as_zero(self):
        self.state.n_exchangers.value = 2
        params = self.state.get_prepped_param_dict()

        with self.assertRaises(ValueError):
            create_component_multi_inputs(params)
