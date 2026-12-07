#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import unittest

import numpy as np

from hyram.qra.uq.distributions import UncertainInput

from hyramgui import app_settings
from hyramgui.models import models
from hyramgui.models.enums import FuelMixType, PhaseType
from hyramgui.models.fields import HyUncertainField
from hyramgui.hygu.utils.distributions import Distributions
from hyramgui.hygu.utils.units_of_measurement import Angle, Temperature
from hyramgui.hygu.utils.validation import InputStatus


class BoundDefaultsTestCase(unittest.TestCase):
    """Bounds used to default to -9999/9999, which is not a neutral placeholder: it
    makes a uniform sample negative values, turns a truncated normal's truncation into
    a no-op, and gives a truncated lognormal a NaN shape parameter from log(-9999)."""

    def setUp(self):
        app_settings.init()

    def _field(self, distr):
        return HyUncertainField(label='Leak diameter', slug='leak_d', value=3.0, distr=distr)

    def test_bounds_start_empty(self):
        field = self._field(Distributions.det)
        self.assertIsNone(field.lower)
        self.assertIsNone(field.upper)

    def test_a_bounded_distribution_is_incomplete_until_its_bounds_are_given(self):
        for distr in (Distributions.uni, Distributions.tnor, Distributions.tlog):
            with self.subTest(distr=distr):
                self.assertTrue(self._field(distr).is_incomplete)

    def test_an_empty_bounded_distribution_preps_to_none(self):
        """Rather than handing the backend a placeholder it would treat as real."""
        for distr in (Distributions.uni, Distributions.tnor, Distributions.tlog):
            with self.subTest(distr=distr):
                self.assertIsNone(self._field(distr).get_prepped_value())

    def test_uniform_needs_both_bounds(self):
        field = self._field(Distributions.uni)
        field.lower = 0.0
        self.assertTrue(field.is_incomplete)

        field.upper = 10.0
        self.assertFalse(field.is_incomplete)
        self.assertEqual(field.get_prepped_value().parameters,
                         {'lower_bound': 0.0, 'upper_bound': 10.0})

    def test_a_truncated_distribution_needs_both_bounds(self):
        """hygu lets a truncated distribution's empty upper bound mean infinity, as HELPR
        does. HyRAM+ has no way to express that: it builds the shape parameters from both
        bounds, and an empty one used to reach scipy as None."""
        field = self._field(Distributions.tnor)
        field.mean = 3.0
        field.std = 1.0
        field.lower = 1.0
        self.assertTrue(field.is_incomplete)
        self.assertIsNone(field.get_prepped_value())

        field.upper = 5.0
        self.assertFalse(field.is_incomplete)
        self.assertEqual(field.get_prepped_value().parameters,
                         {'mean': 3.0, 'std_deviation': 1.0,
                          'lower_bound': 1.0, 'upper_bound': 5.0})


class BoundValidationTestCase(unittest.TestCase):
    """An uncertain parameter with a missing bound must stop the UQ analysis."""

    def setUp(self):
        app_settings.init()
        self.state = models.State()
        self.state.fuel_mix.set_from_model(FuelMixType.h2)
        self.state.rel_phase.set_from_model(PhaseType.fluid)
        self.state.set_fuel_specific_parameters()

    def test_uq_is_valid_with_the_default_deterministic_parameters(self):
        self.assertEqual(self.state.check_valid_qra_uq().status, InputStatus.GOOD)

    def test_selecting_uniform_without_bounds_is_an_error(self):
        self.state.uq_rel_angle.distr = Distributions.uni

        resp = self.state.check_valid_qra_uq()
        self.assertEqual(resp.status, InputStatus.ERROR)
        self.assertIn('Release angle', resp.message)

    def test_filling_in_the_bounds_clears_the_error(self):
        self.state.uq_rel_angle.distr = Distributions.uni
        self.state.uq_rel_angle.lower = 0.0
        self.state.uq_rel_angle.upper = 90.0

        self.assertEqual(self.state.check_valid_qra_uq().status, InputStatus.GOOD)

    def test_a_leak_frequency_switched_to_uniform_without_bounds_is_an_error(self):
        for field in self.state.uq_component_leak_freqs['valve']:
            field.distr = Distributions.uni

        resp = self.state.check_valid_qra_uq()
        self.assertEqual(resp.status, InputStatus.ERROR)
        self.assertIn('Valve', resp.message)

    def test_a_truncated_distribution_missing_its_upper_bound_is_an_error(self):
        """The analysis used to be submitted, then die building the scipy distribution."""
        self.state.uq_rel_angle.distr = Distributions.tnor
        self.state.uq_rel_angle.mean = 30.0
        self.state.uq_rel_angle.std = 5.0
        self.state.uq_rel_angle.lower = 10.0

        resp = self.state.check_valid_qra_uq()
        self.assertEqual(resp.status, InputStatus.ERROR)
        self.assertIn('Release angle', resp.message)

        self.state.uq_rel_angle.upper = 50.0
        self.assertEqual(self.state.check_valid_qra_uq().status, InputStatus.GOOD)

    def test_a_lognormal_bound_of_zero_is_caught_before_submission(self):
        """The backend refuses it, but names the parameter by its slug
        ('uq_rel_angle'), which means nothing to the person reading the message."""
        self.state.uq_rel_angle.distr = Distributions.tlog
        self.state.uq_rel_angle.mu = 0.0
        self.state.uq_rel_angle.sigma = 0.5
        self.state.uq_rel_angle.lower = 0.0
        self.state.uq_rel_angle.upper = 10.0

        resp = self.state.check_valid_qra_uq()
        self.assertEqual(resp.status, InputStatus.ERROR)
        self.assertIn('Release angle', resp.message)
        self.assertIn('positive', resp.message)
        self.assertNotIn('uq_rel_angle', resp.message)

    def test_a_backend_rejection_names_the_field_the_way_the_form_does(self):
        """The safety net for a bad input the form does not know to catch."""
        self.state.uq_leak_d.distr = Distributions.tlog
        self.state.uq_leak_d.mu = 0.0
        self.state.uq_leak_d.sigma = 0.5
        self.state.uq_leak_d.lower = 0.0
        self.state.uq_leak_d.upper = 10.0

        with self.assertRaises(ValueError) as ctx:
            self.state.get_prepped_param_dict()

        self.assertIn('Leak diameter', str(ctx.exception))
        self.assertNotIn('uq_leak_d', str(ctx.exception))

    def test_an_unused_component_switched_to_uniform_stays_silent(self):
        """Hydrogen has no heat exchanger data and the default count is zero."""
        for field in self.state.uq_component_leak_freqs['exchanger']:
            field.distr = Distributions.uni

        self.assertEqual(self.state.check_valid_qra_uq().status, InputStatus.GOOD)


class UncertainFieldLimitsTestCase(unittest.TestCase):
    """An uncertain field used to declare a minimum of -infinity whatever it held, so a
    leak diameter could be given a negative bound its deterministic twin would refuse,
    and the range half of every tooltip was empty. Limits now mirror the twin's."""

    def setUp(self):
        app_settings.init()
        self.state = models.State()

    def test_a_negative_bound_is_refused_on_a_quantity_that_cannot_be_negative(self):
        field = self.state.uq_leak_d
        field.distr = Distributions.uni
        field.lower = -5

        self.assertIsNone(field.lower, 'a negative leak diameter should never be stored')

    def test_the_deterministic_twin_agrees(self):
        self.state.leak_d.value = -5
        self.assertNotEqual(self.state.leak_d.value, -5)

    def test_the_tooltip_states_the_limit(self):
        field = self.state.uq_leak_d
        field.distr = Distributions.uni
        field.upper = 5.0

        self.assertIn('Must be ≥ 0', field.get_sub_tooltip('lower'))
        self.assertIn('upper bound', field.get_sub_tooltip('lower'))

    def test_a_temperature_still_accepts_a_negative_value(self):
        """Entered in C or F as readily as K, so its twin allows it too."""
        field = self.state.uq_amb_t
        field.unit = Temperature.c
        field.distr = Distributions.uni
        field.lower = -20

        self.assertEqual(field.lower, -20)

    def test_a_leak_frequency_keeps_its_log_space_parameters_unbounded(self):
        """mu is log-space, so the field's own minimum must not gate it."""
        field = self.state.uq_valve_1
        field.mu = -11.7

        self.assertEqual(field.mu, -11.7)
        self.assertEqual(field.check_valid().status, InputStatus.GOOD)


class ReleaseAngleTestCase(unittest.TestCase):
    """A release angle is bounded by a full turn. Limits are given in the field's own unit
    and converted to standard units on the way in, and an angle's standard unit is the
    radian -- so a limit of 360 must mean degrees, not 360 radians."""

    def setUp(self):
        app_settings.init()
        self.state = models.State()

    def test_a_full_turn_is_accepted(self):
        self.state.rel_angle.value = 360
        self.assertEqual(self.state.rel_angle.value, 360)

    def test_an_angle_within_the_turn_is_accepted(self):
        self.state.rel_angle.value = 270
        self.assertEqual(self.state.rel_angle.value, 270)

    def test_beyond_a_full_turn_is_refused(self):
        self.state.rel_angle.value = 400
        self.assertNotEqual(self.state.rel_angle.value, 400)

    def test_the_limit_holds_for_the_uncertain_field_too(self):
        field = self.state.uq_rel_angle
        field.distr = Distributions.uni
        field.lower = 0
        field.upper = 400

        self.assertNotEqual(field.upper, 400)

        field.upper = 360
        self.assertEqual(field.upper, 360)

    def test_the_limit_follows_a_unit_change(self):
        field = self.state.uq_rel_angle
        field.unit = Angle.rad

        self.assertAlmostEqual(float(field.max_value_str), 2 * np.pi, places=1)


class DischargeCoefficientTestCase(unittest.TestCase):
    """A discharge coefficient is a fraction of the ideal flow, so it cannot exceed 1.
    The QRA form's field said so; the Energy Toolkit's copy of the same quantity did not."""

    def setUp(self):
        app_settings.init()
        self.state = models.State()

    def test_the_toolkit_refuses_a_coefficient_above_one(self):
        self.state.etk_discharge.value = 1.5
        self.assertNotEqual(self.state.etk_discharge.value, 1.5)


class BackendBoundCheckTestCase(unittest.TestCase):
    """A truncated lognormal logs its lower bound, so a non-positive bound is a domain
    error. It used to pass silently and produce a NaN shape parameter, which only blew
    up later, at sampling time."""

    def test_negative_lower_bound_is_refused_up_front(self):
        with self.assertRaises(ValueError) as ctx:
            UncertainInput(name='x', distribution_type='trunc_lognormal',
                           parameters={'mu': 0.0, 'sigma': 0.1,
                                       'lower_bound': -9999, 'upper_bound': 9999})
        self.assertIn('positive', str(ctx.exception))

    def test_zero_lower_bound_is_refused(self):
        with self.assertRaises(ValueError):
            UncertainInput(name='x', distribution_type='trunc_lognormal',
                           parameters={'mu': 0.0, 'sigma': 0.1,
                                       'lower_bound': 0, 'upper_bound': 10})

    def test_a_positive_lower_bound_is_still_accepted(self):
        unc_input = UncertainInput(name='x', distribution_type='trunc_lognormal',
                                   parameters={'mu': 0.0, 'sigma': 0.1,
                                               'lower_bound': 0.001, 'upper_bound': 10})
        self.assertEqual(len(unc_input.distribution.rvs(3, random_state=1)), 3)

    def test_lower_above_upper_is_still_refused(self):
        with self.assertRaises(ValueError):
            UncertainInput(name='x', distribution_type='uniform',
                           parameters={'lower_bound': 10, 'upper_bound': 1})
