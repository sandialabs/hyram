"""
Copyright 2024 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

"""
import unittest
import importlib

from ..utils.units_of_measurement import (Distance, Temperature, Pressure, SmallDistance,
                                           UNIT_TYPES_DICT, UNIT_TYPES_LIST, reset_unit_types)
from ..utils.distributions import Distributions, Uncertainties
from ..models.fields_probabilistic import UncertainField
from ..utils.validation import InputStatus


DELTA = 1e-4


class UncertainFieldInitTestCase(unittest.TestCase):
    """
    Verify creation of Parameter model with standard and non-standard units.
    Note: don't test unit conversions here.
    """

    def test_distance_init_det_std(self):
        """ Distance parameter with standard unit is initialized and displayed accurately. """
        val_m = 0.609
        par = UncertainField('Outer diameter', value=val_m, unit_type=Distance)
        self.assertAlmostEqual(par._value, val_m, delta=DELTA)
        self.assertEqual(par._mean, 0)
        self.assertEqual(par._std, 1)
        self.assertEqual(par._mu, 0)
        self.assertEqual(par._sigma, 1)
        self.assertEqual(par.unit, Distance.m)
        self.assertTrue(par.unit_type, Distance)
        self.assertEqual(par.distr, 'det')

        # display values
        self.assertAlmostEqual(par.value, val_m)

    def test_distance_init_det_inch(self):
        """ Distance parameter with non-standard unit is initialized accurately. """
        val_inch = 24
        val_m = 0.6095
        par = UncertainField('Outer diameter', value=val_inch, unit=Distance.inch)
        self.assertAlmostEqual(par._value, val_m, delta=DELTA)
        self.assertEqual(par._mean, 0)
        self.assertAlmostEqual(par._std, 0.0254, delta=DELTA)  # Default std=1 inch converted to meters

        self.assertAlmostEqual(par._mu, -3.673, delta=DELTA)
        self.assertEqual(par._sigma, 1)  # sigma is dimensionless, no conversion

        self.assertAlmostEqual(par.value, val_inch, delta=DELTA)

        self.assertEqual(par.unit, Distance.inch)
        self.assertTrue(par.unit_type, Distance)
        self.assertEqual(par.distr, 'det')

    def test_temp_init_det_k(self):
        """ Temperature parameter with standard unit is initialized and displayed accurately. """
        val_k = 301
        par = UncertainField('Temperature', value=val_k, unit_type=Temperature)
        self.assertAlmostEqual(par._value, val_k, delta=DELTA)
        self.assertEqual(par._mean, 0)
        self.assertEqual(par._std, 1)
        self.assertEqual(par._mu, 0)
        self.assertEqual(par._sigma, 1)
        self.assertTrue(par.unit_type, Temperature)
        self.assertEqual(par.unit, Temperature.k)
        self.assertEqual(par.distr, 'det')

        # display values
        self.assertAlmostEqual(par.value, val_k)

    def test_temp_init_det_c(self):
        """ Temperature parameter with non-standard unit is initialized accurately. """
        val_c = 35
        val_k = 308.15
        par = UncertainField('Temperature', value=val_c, unit=Temperature.c)
        self.assertAlmostEqual(par._value, val_k, delta=DELTA)
        self.assertEqual(par._mean, 273.15)
        self.assertEqual(par._std, 1)

        self.assertAlmostEqual(par._mu, 5.6137, delta=DELTA)
        self.assertEqual(par._sigma, 1)

        self.assertTrue(par.unit_type, Temperature)
        self.assertEqual(par.unit, Temperature.c)
        self.assertAlmostEqual(par.value, val_c, delta=DELTA)
        self.assertEqual(par.distr, 'det')

    def test_param_slug_from_label(self):
        """ Parameter slug value accurately determined from label. """
        val = 35
        par = UncertainField('Temperature', value=val, unit=Temperature.c)
        self.assertEqual(par.slug, 'temperature')

        par = UncertainField('Outer Diameter', value=val, unit=Distance.inch)
        self.assertEqual(par.slug, 'outer_diameter')


class UncertainFieldUnitChangeTestCase(unittest.TestCase):
    """ Verify handling of unit changes within Parameter. """

    def test_change_unit_from_m_to_inch(self):
        """ Changing unit from std to non-std is reflected in parameter but displayed value is unchanged. """
        orig = 2
        disp = 2
        par = UncertainField('Outer diameter', value=orig, unit=Distance.m)
        self.assertAlmostEqual(par._value, orig, delta=DELTA)
        self.assertAlmostEqual(par.value, disp, delta=DELTA)
        par.set_unit_from_display(Distance.inch)

        raw = 0.0508  # 2 inches in meters
        self.assertAlmostEqual(par.value, disp, delta=DELTA)
        self.assertAlmostEqual(par._value, raw, delta=DELTA)
        self.assertEqual(par.unit, Distance.inch)

    def test_change_unit_from_mm_to_m(self):
        """ Changing unit from non-std to std is reflected in parameter display. """
        orig = 20.4
        raw = orig / 1000
        par = UncertainField('Outer diameter', value=orig, unit=Distance.mm)
        self.assertAlmostEqual(par._value, raw, delta=DELTA)
        self.assertAlmostEqual(par.value, orig, delta=DELTA)

        par.set_unit_from_display(Distance.m)
        new_raw = 20.4
        new_disp = 20.4
        self.assertAlmostEqual(par.value, new_disp, delta=DELTA)
        self.assertAlmostEqual(par._value, new_raw, delta=DELTA)
        self.assertEqual(par.unit, Distance.m)

    def test_change_unit_from_inch_to_mm(self):
        """ Changing unit from non-std to non-std is reflected in parameter but displayed value is unchanged. """
        orig = 5.443
        raw = 0.1383
        par = UncertainField('Outer diameter', value=orig, unit=Distance.inch)
        self.assertAlmostEqual(par.value, orig, delta=DELTA)
        self.assertAlmostEqual(par._value, raw, delta=DELTA)

        par.set_unit_from_display(Distance.mm)
        new_disp = 5.443
        new_raw = 5.443 / 1000
        self.assertAlmostEqual(par.value, new_disp, delta=DELTA)
        self.assertAlmostEqual(par._value, new_raw, delta=DELTA)
        self.assertEqual(par.unit, Distance.mm)


class FieldOutputTestCase(unittest.TestCase):

    def test_prepped_values(self):
        pass

    def test_dist_to_dict_contents(self):
        par = UncertainField('Outer diameter', value=30, unit=Distance.inch)
        out = par.to_dict()
        keys = out.keys()
        self.assertIs(type(out), dict)

        actual_keys = ['label', 'slug', 'unit_type', 'unit', 'uncertainty',
                       'value', 'min_value', 'max_value', 'distr']
        self.assertIs(len(keys), len(actual_keys))
        for key in actual_keys:
            self.assertTrue(key in keys)

    def test_to_dict_data_types(self):
        par = UncertainField('Outer diameter', value=30, unit=Distance.inch)
        out = par.to_dict()
        str_keys = ['label', 'slug', 'unit_type', 'unit', 'uncertainty',
                    'min_value', 'max_value', 'distr', ]
        float_keys = ['value']

        for key in str_keys:
            self.assertIs(type(out[key]), str)

        for key in float_keys:
            self.assertIs(type(out[key]), float)

    def test_to_dict_prob_data_when_deterministic(self):
        par = UncertainField('Outer diameter', value=30, unit=Distance.inch)
        out = par.to_dict()
        self.assertTrue('mean' not in out)
        self.assertTrue('std' not in out)
        self.assertTrue('mu' not in out)
        self.assertTrue('lower' not in out)
        self.assertIs(out['distr'], 'det')

    def test_to_dict_saves_in_std_units(self):
        par = UncertainField('Outer diameter', value=30, unit=Distance.inch)
        out = par.to_dict()
        self.assertAlmostEqual(out['value'], 0.762, delta=DELTA)
        self.assertIs(out['unit'], 'in')
        self.assertIs(out['unit_type'], 'dist_sm')

    def test_dist_from_dict(self):
        pass


class UnitDisplayTestCase(unittest.TestCase):
    def setUp(self):
        # Host apps may register their own unit types (e.g. a Pa-based Pressure)
        # by mutating the shared registry in place. Isolate these tests to hygu's
        # built-in units so conversions are deterministic regardless of the host.
        self._saved_unit_dict = dict(UNIT_TYPES_DICT)
        self._saved_unit_list = list(UNIT_TYPES_LIST)
        reset_unit_types()

    def tearDown(self):
        UNIT_TYPES_DICT.clear()
        UNIT_TYPES_DICT.update(self._saved_unit_dict)
        UNIT_TYPES_LIST[:] = self._saved_unit_list

    def test_distance_display_inch(self):
        """ Tests that non-standard unit is stored in standard units and displayed in selected unit. """
        par = UncertainField('Outer diameter', unit=Distance.inch, distr=Distributions.uni, value=22, lower=21.9, upper=22.1)
        self.assertAlmostEqual(par._value, 0.5588, delta=DELTA)
        self.assertAlmostEqual(par._lower, 0.55626, delta=DELTA)
        self.assertAlmostEqual(par._upper, 0.56134, delta=DELTA)
        self.assertAlmostEqual(par.value, 22, delta=DELTA)
        self.assertAlmostEqual(par.lower, 21.9, delta=DELTA)
        self.assertAlmostEqual(par.upper, 22.1, delta=DELTA)

    def test_distance_display_m(self):
        par = UncertainField('Outer diameter', unit=Distance.m, distr=Distributions.uni, value=22, lower=21.9, upper=22.1)
        self.assertAlmostEqual(par._value, 22, delta=DELTA)
        self.assertAlmostEqual(par._lower, 21.9, delta=DELTA)
        self.assertAlmostEqual(par._upper, 22.1, delta=DELTA)
        self.assertAlmostEqual(par.value, 22, delta=DELTA)
        self.assertAlmostEqual(par.lower, 21.9, delta=DELTA)
        self.assertAlmostEqual(par.upper, 22.1, delta=DELTA)

    def test_pressure_display_psi(self):
        """ Ensure user-input pressure value is displayed accurately. """
        par = UncertainField('Max pressure', unit=Pressure.psi, distr=Distributions.nor, value=0.85, mean=0.85, std=0.02)
        self.assertAlmostEqual(par._value, 0.00586, delta=DELTA)
        self.assertAlmostEqual(par._mean, 0.005861, delta=DELTA)
        self.assertAlmostEqual(par._std, 0.000138, delta=DELTA)
        self.assertAlmostEqual(par.value, 0.85, delta=DELTA)
        self.assertAlmostEqual(par.mean, 0.85, delta=DELTA)
        self.assertAlmostEqual(par.std, 0.02, delta=DELTA)

    def test_pressure_display_mpa(self):
        """ Ensure user-input pressure std value is displayed accurately. """
        par = UncertainField('Max pressure', unit=Pressure.mpa, distr=Distributions.nor, value=0.85, mean=0.85, std=0.02)
        self.assertAlmostEqual(par._value, 0.85, delta=DELTA)
        self.assertAlmostEqual(par._mean, 0.85, delta=DELTA)
        self.assertAlmostEqual(par._std, 0.02, delta=DELTA)
        self.assertAlmostEqual(par.value, 0.85, delta=DELTA)
        self.assertAlmostEqual(par.mean, 0.85, delta=DELTA)
        self.assertAlmostEqual(par.std, 0.02, delta=DELTA)

    def test_temperature_display_c(self):
        """ Ensure user-input temperature value is displayed correctly. """
        par = UncertainField('Temperature', unit=Temperature.c, distr=Distributions.nor, value=15, mean=13.5, std=21)
        self.assertAlmostEqual(par._value, 288.15, delta=DELTA)

        self.assertAlmostEqual(par._mean, 286.65, delta=DELTA)
        self.assertAlmostEqual(par._std, 21, delta=DELTA)

        self.assertAlmostEqual(par.value, 15, delta=DELTA)
        self.assertAlmostEqual(par.mean, 13.5, delta=DELTA)
        self.assertAlmostEqual(par.std, 21, delta=DELTA)

    def test_temperature_display_k(self):
        """ Ensure user-input temperature std value is displayed accurately. """
        par = UncertainField('Temperature', unit=Temperature.k, distr=Distributions.nor, value=15, mean=13.5, std=21)
        self.assertAlmostEqual(par._value, 15, delta=DELTA)
        self.assertAlmostEqual(par._mean, 13.5, delta=DELTA)
        self.assertAlmostEqual(par._std, 21, delta=DELTA)
        self.assertAlmostEqual(par.value, 15, delta=DELTA)
        self.assertAlmostEqual(par.mean, 13.5, delta=DELTA)
        self.assertAlmostEqual(par.std, 21, delta=DELTA)


class UncertainFieldTestCase(unittest.TestCase):
    def setUp(self):
        self.field = UncertainField(
            label='Test Parameter',
            value=10.0,
            unit_type=Distance,
            distr=Distributions.det,
            uncertainty=Uncertainties.ale,
            min_value=0, max_value=100
        )

    def test_initial_values(self):
        self.assertEqual(self.field.distr, Distributions.det)
        self.assertEqual(self.field.uncertainty, Uncertainties.ale)
        # TODO: for deterministic distribution, the descriptive properties should not be accessible
        # with self.assertRaises(AttributeError):
        #     _ = self.field.mean
        # with self.assertRaises(AttributeError):
        #     _ = self.field.std
        # with self.assertRaises(AttributeError):
        #     _ = self.field.mu
        # with self.assertRaises(AttributeError):
        #     _ = self.field.sigma
        # with self.assertRaises(AttributeError):
        #     _ = self.field.lower
        # with self.assertRaises(AttributeError):
        #     _ = self.field.upper

    def test_set_distr_invalid(self):
        with self.assertRaises(ValueError):
            self.field.distr = 'invalid_distr'

    def test_set_uncertainty_invalid(self):
        with self.assertRaises(ValueError):
            self.field.uncertainty = 'invalid_uncertainty'

    def test_is_normal(self):
        self.field.distr = Distributions.nor
        self.assertTrue(self.field.is_normal)

        self.field.distr = Distributions.log
        self.assertTrue(self.field.is_normal)

        self.field.distr = Distributions.det
        self.assertFalse(self.field.is_normal)

    def test_is_scale_unit(self):
        self.unit_type = Temperature
        self.field.unit_type = Temperature
        self.assertTrue(self.field.is_scale_unit)

        # Reset to a non-scale unit type
        self.field.unit_type = None
        self.assertFalse(self.field.is_scale_unit)

    def test_set_values_ignore_lims(self):
        # Test with normal distribution
        self.field.distr = Distributions.nor
        self.field.set_values_ignore_lims(20.0, mean=25.0, std=5.0)
        self.assertEqual(self.field._value, 20.0)
        self.assertEqual(self.field._mean, 25.0)
        self.assertEqual(self.field._std, 5.0)
        
        # Test with uniform distribution
        self.field.distr = Distributions.uni
        self.field.set_values_ignore_lims(30.0, lower=10.0, upper=50.0)
        self.assertEqual(self.field._value, 30.0)
        self.assertEqual(self.field._lower, 10.0)
        self.assertEqual(self.field._upper, 50.0)

    def test_str_display(self):
        self.field.unit = 'm'
        self.field.value = 10.0

        # Deterministic distribution
        display_str = self.field.str_display
        self.assertIn('Test Parameter: 10.0 m', display_str)

        # Normal distribution
        self.field.distr = Distributions.nor
        self.field.mean = 2.0
        self.field.std = 3.0
        display_str = self.field.str_display
        self.assertIn("Normal", display_str)
        self.assertIn("Mean 2.0", display_str)
        self.assertIn("Std 3.0", display_str)

    def test_property_setters(self):
        self.field.distr = Distributions.nor
        self.field.mean = 5.0
        self.assertEqual(self.field.mean, 5.0)

        self.field.std = 6.0
        self.assertEqual(self.field.std, 6.0)
        
        self.field.distr = Distributions.uni
        self.field.lower = 7.0
        self.assertEqual(self.field.lower, 7.0)

        self.field.upper = 8.0
        self.assertEqual(self.field.upper, 8.0)

    def test_setters_with_out_of_bounds(self):
        self.field.distr = Distributions.nor
        old_mean = 50.0
        self.field.mean = old_mean
        # Try to set mean out of bounds
        self.field.mean = -5.0  # Below min_value
        self.assertEqual(self.field.mean, old_mean)  # Should not change

        old_std = 10.0
        self.field.std = old_std
        self.field.std = 200.0  # Above max_value
        self.assertEqual(self.field.std, 200)  # SHOULD change because std is relative to input


class UnitChoiceTestCase(unittest.TestCase):
    def test_limited_pressure_units(self):
        yield_str = UncertainField('Yield strength', unit=Pressure.psi, value=52_000, unit_choices=['mpa', 'psi'])
        self.assertEqual(yield_str.unit_choices_display, ['MPa', 'psi'])
        self.assertEqual(yield_str._unit_choices, ['mpa', 'psi'])

    def test_excluded_last_unit_still_indexes_correctly(self):
        yield_str = UncertainField('Yield strength', unit=Pressure.psi, value=52_000, unit_choices=['mpa', 'psi'])
        self.assertEqual(yield_str.get_unit_index(), 1)
        yield_str.set_unit_from_display('MPa')
        self.assertEqual(yield_str.get_unit_index(), 0)

    def test_excluded_2nd_unit_still_indexes_correctly(self):
        out_diam = UncertainField('Outer diameter', unit=SmallDistance.inch, distr=Distributions.uni,
                                  unit_choices=['m', 'in'],
                                  value=22, lower=21.9, upper=22.1)
        self.assertEqual(out_diam.get_unit_index(), 1)
        self.assertEqual(out_diam.value, 22)
        self.assertEqual(out_diam.value_raw, 0.5588)

        out_diam.set_unit_from_display('m')
        self.assertEqual(out_diam.get_unit_index(), 0)
        self.assertEqual(out_diam.value, 22)
        self.assertEqual(out_diam.value_raw, 22)


class DistributionSwapPreservesStorageTestCase(unittest.TestCase):
    """The storage-vs-behaviour separation guarantees that switching the
    active distribution at runtime swaps the consulted behaviour without
    touching any sub-parameter slot. A user who configures Normal mean/std,
    flips to Lognormal, and flips back must find their original mean/std
    intact."""

    def test_normal_to_lognormal_to_normal_preserves_mean_and_std(self):
        field = UncertainField('Test', value=50, distr=Distributions.nor,
                               mean=10, std=2,
                               min_value=0, max_value=100,
                               unit_type=Distance, unit=Distance.m)
        self.assertEqual(field._mean, 10)
        self.assertEqual(field._std, 2)

        field.distr = Distributions.log
        self.assertEqual(field._mean, 10)
        self.assertEqual(field._std, 2)

        field.distr = Distributions.nor
        self.assertEqual(field._mean, 10)
        self.assertEqual(field._std, 2)

    def test_lognormal_to_normal_to_lognormal_preserves_mu_and_sigma(self):
        field = UncertainField('Test', value=50, distr=Distributions.log,
                               mu=1.5, sigma=0.4,
                               min_value=0, max_value=100,
                               unit_type=Distance, unit=Distance.m)
        self.assertAlmostEqual(field._mu, 1.5, delta=DELTA)
        self.assertAlmostEqual(field._sigma, 0.4, delta=DELTA)

        field.distr = Distributions.nor
        self.assertAlmostEqual(field._mu, 1.5, delta=DELTA)
        self.assertAlmostEqual(field._sigma, 0.4, delta=DELTA)

        field.distr = Distributions.log
        self.assertAlmostEqual(field._mu, 1.5, delta=DELTA)
        self.assertAlmostEqual(field._sigma, 0.4, delta=DELTA)

    def test_full_round_trip_across_all_distributions(self):
        """Configure every sub-parameter and walk through every distribution
        - storage must be byte-identical at every step."""
        field = UncertainField('Test', value=50,
                               distr=Distributions.tnor,
                               mean=10, std=2,
                               mu=1.5, sigma=0.4,
                               lower=5, upper=90,
                               alpha=2.0, beta=5.0,
                               min_value=0, max_value=100,
                               unit_type=Distance, unit=Distance.m)
        snapshot = (field._mean, field._std, field._mu, field._sigma,
                    field._lower, field._upper, field._alpha, field._beta)

        for key in [Distributions.det, Distributions.nor, Distributions.log,
                    Distributions.tnor, Distributions.tlog, Distributions.uni,
                    Distributions.beta, Distributions.tnor]:
            field.distr = key
            current = (field._mean, field._std, field._mu, field._sigma,
                       field._lower, field._upper, field._alpha, field._beta)
            self.assertEqual(current, snapshot,
                             msg=f"Storage drifted after switching to {key!r}")

    def test_distribution_behavior_object_swaps_with_distr(self):
        """The active behaviour object on the field updates in lockstep with
        the ``distr`` setter; that's what makes downstream dispatch consult
        the right rules."""
        from ..models.distributions import (
            NormalDistributionBehavior, LognormalDistributionBehavior,
            BetaDistributionBehavior,
        )
        field = UncertainField('Test', value=50, distr=Distributions.nor,
                               mean=10, std=2,
                               min_value=0, max_value=100)
        self.assertIsInstance(field._distribution, NormalDistributionBehavior)

        field.distr = Distributions.log
        self.assertIsInstance(field._distribution, LognormalDistributionBehavior)

        field.distr = Distributions.beta
        self.assertIsInstance(field._distribution, BetaDistributionBehavior)


class RequirePositiveSpreadTestCase(unittest.TestCase):
    """The last-line guard apps call from get_prepped_value() before building a
    backend distribution, to reject a non-positive spread (std/sigma)."""

    def _field(self):
        return UncertainField('Outer diameter', value=22, unit=Distance.m,
                              distr=Distributions.nor, mean=22, std=2)

    def test_positive_value_passes_through(self):
        field = self._field()
        self.assertEqual(field.require_positive_spread(2.5, "std deviation", "NormalDistribution"), 2.5)

    def test_zero_raises_with_names(self):
        field = self._field()
        with self.assertRaises(ValueError) as ctx:
            field.require_positive_spread(0, "std deviation", "NormalDistribution")
        msg = str(ctx.exception)
        self.assertIn('std', msg.lower())
        self.assertIn('Outer diameter', msg)
        self.assertIn('NormalDistribution', msg)

    def test_negative_raises(self):
        field = self._field()
        with self.assertRaises(ValueError):
            field.require_positive_spread(-1e-9, "sigma", "LognormalDistribution")


class NullableMuSigmaTestCase(unittest.TestCase):
    """An app with no data for a lognormal parameter must be able to leave it
    empty instead of inventing a placeholder value."""

    def _field(self):
        return UncertainField('Leak frequency', value=0, distr=Distributions.log,
                              mu=-5.0, sigma=0.5)

    def test_mu_and_sigma_accept_none(self):
        field = self._field()
        field.mu = None
        field.sigma = None
        self.assertIsNone(field.mu)
        self.assertIsNone(field.sigma)

    def test_empty_displays_as_blank(self):
        field = self._field()
        field.mu = None
        field.sigma = None
        self.assertEqual(field.mu_str, "")
        self.assertEqual(field.sigma_str, "")

    def test_empty_is_not_a_field_level_error(self):
        """Whether an empty parameter is acceptable depends on how the owning model
        uses the field, so the field itself must not reject it."""
        field = self._field()
        field.mu = None
        field.sigma = None
        self.assertEqual(field.check_valid().status, InputStatus.GOOD)

    def test_empty_survives_a_save_load_round_trip(self):
        field = self._field()
        field.mu = None
        field.sigma = None
        restored = self._field()
        restored.from_dict(field.to_dict())
        self.assertIsNone(restored.mu)
        self.assertIsNone(restored.sigma)

    def test_populated_sigma_still_rejects_nonpositive(self):
        field = self._field()
        field.sigma = -1
        self.assertEqual(field.check_valid().status, InputStatus.ERROR)


class IsIncompleteTestCase(unittest.TestCase):
    """``is_incomplete`` tells an owning model whether the active distribution is
    missing a parameter, so the model can decide whether that matters."""

    def test_populated_lognormal_is_complete(self):
        field = UncertainField('f', value=0, distr=Distributions.log, mu=-5.0, sigma=0.5)
        self.assertFalse(field.is_incomplete)

    def test_empty_mu_is_incomplete(self):
        field = UncertainField('f', value=0, distr=Distributions.log, mu=-5.0, sigma=0.5)
        field.mu = None
        self.assertTrue(field.is_incomplete)

    def test_empty_sigma_is_incomplete(self):
        field = UncertainField('f', value=0, distr=Distributions.log, mu=-5.0, sigma=0.5)
        field.sigma = None
        self.assertTrue(field.is_incomplete)

    def test_only_the_active_distributions_params_count(self):
        """An empty mu does not matter while the field is set to normal."""
        field = UncertainField('f', value=0, distr=Distributions.nor, mean=1, std=2)
        field.mu = None
        self.assertFalse(field.is_incomplete)

    def test_empty_upper_bound_means_infinity_not_missing(self):
        field = UncertainField('f', value=0, distr=Distributions.tnor,
                               mean=1, std=2, lower=0, upper=10)
        field.upper = None
        self.assertFalse(field.is_incomplete)


class BoundedDistributionCompletenessTestCase(unittest.TestCase):
    """A bounded distribution must be told what its bounds are. Which bounds it can
    do without is the distribution's own call, not a blanket rule."""

    def _field(self, distr):
        return UncertainField('f', value=1, distr=distr,
                              mean=1, std=2, mu=0, sigma=1)

    def test_bounds_may_be_left_empty(self):
        field = self._field(Distributions.uni)
        field.lower = None
        field.upper = None
        self.assertIsNone(field.lower)
        self.assertIsNone(field.upper)
        self.assertEqual(field.lower_str, "")

    def test_uniform_needs_both_bounds(self):
        field = self._field(Distributions.uni)
        field.lower = None
        field.upper = None
        self.assertTrue(field.is_incomplete)

        field.lower = 0
        self.assertTrue(field.is_incomplete, 'a uniform has no shape without an upper bound')

        field.upper = 10
        self.assertFalse(field.is_incomplete)

    def test_truncated_normal_reads_an_empty_upper_bound_as_infinity(self):
        field = self._field(Distributions.tnor)
        field.lower = 0
        field.upper = None
        self.assertFalse(field.is_incomplete)

    def test_truncated_normal_still_needs_a_lower_bound(self):
        field = self._field(Distributions.tnor)
        field.lower = None
        self.assertTrue(field.is_incomplete)

    def test_truncated_lognormal_reads_an_empty_upper_bound_as_infinity(self):
        field = self._field(Distributions.tlog)
        field.lower = 1e-6
        field.upper = None
        self.assertFalse(field.is_incomplete)


class LognormalBoundDomainTestCase(unittest.TestCase):
    """A truncated lognormal's bounds are logged to give the truncation its shape, so a
    non-positive bound is outside its domain. Unchecked it becomes a NaN shape parameter
    that only surfaces when the distribution is sampled."""

    def _field(self):
        return UncertainField('f', value=1, distr=Distributions.tlog, mu=0, sigma=1)

    def test_a_lower_bound_of_zero_is_an_error(self):
        field = self._field()
        field.lower = 0
        resp = field.check_valid()
        self.assertEqual(resp.status, InputStatus.ERROR)
        self.assertIn('positive', resp.message)

    def test_a_negative_lower_bound_is_an_error(self):
        field = self._field()
        field.lower = -1
        self.assertEqual(field.check_valid().status, InputStatus.ERROR)

    def test_a_positive_lower_bound_is_accepted(self):
        field = self._field()
        field.lower = 1e-6
        self.assertEqual(field.check_valid().status, InputStatus.GOOD)

    def test_an_empty_upper_bound_still_means_infinity(self):
        field = self._field()
        field.lower = 1e-6
        field.upper = None
        self.assertEqual(field.check_valid().status, InputStatus.GOOD)


class RequireEveryParamTestCase(unittest.TestCase):
    """An app whose backend cannot express an omitted parameter says so by overriding
    optional_params. HyRAM+ does: it builds a truncated distribution's shape from both
    bounds, so an open side has no representation there."""

    class _StrictField(UncertainField):
        @property
        def optional_params(self):
            return []

    def _field(self, distr):
        return self._StrictField('f', value=1, distr=distr,
                                 mean=1, std=2, mu=0, sigma=1)

    def test_truncated_normal_needs_its_upper_bound(self):
        field = self._field(Distributions.tnor)
        field.lower = 0
        field.upper = None
        self.assertTrue(field.is_incomplete)

        field.upper = 10
        self.assertFalse(field.is_incomplete)

    def test_truncated_lognormal_needs_its_upper_bound(self):
        field = self._field(Distributions.tlog)
        field.lower = 1e-6
        field.upper = None
        self.assertTrue(field.is_incomplete)

    def test_an_empty_bound_is_not_a_field_level_error(self):
        """The model decides when a bound is actually needed, so the field must not go
        red the moment the user picks the distribution."""
        field = self._field(Distributions.uni)
        field.lower = None
        field.upper = None
        self.assertEqual(field.check_valid().status, InputStatus.GOOD)

    def test_populated_bounds_validate_as_before(self):
        field = self._field(Distributions.uni)
        field.lower = 10
        field.upper = 1  # upper below lower
        self.assertEqual(field.check_valid().status, InputStatus.ERROR)

    def test_empty_bounds_survive_a_save_load_round_trip(self):
        field = self._field(Distributions.uni)
        field.lower = None
        field.upper = None

        restored = self._field(Distributions.uni)
        restored.from_dict(field.to_dict())
        self.assertIsNone(restored.lower)
        self.assertIsNone(restored.upper)
