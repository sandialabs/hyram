"""
Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the GNU General Public License along with HyRAM+.
If not, see https://www.gnu.org/licenses/.
"""
import unittest

from hyramgui import app_settings
from hyramgui.models.fields import HyUncertainField
from hyramgui.hygu.utils.distributions import Distributions

from hyram.qra.uq.distributions import ConstantInput, UncertainInput

DELTA = 1e-9


class DistributionKeyMappingTestCase(unittest.TestCase):
    """HyUncertainField bridges hygu's generic short distribution keys
    ('nor', 'tnor', ...) to the HyRAM backend's long keys ('normal',
    'trunc_normal', ...). hygu must stay app-agnostic, so the mapping lives in
    the HyRAM app. These tests guard the mapping in both directions.
    """

    def setUp(self) -> None:
        app_settings.init()

    def test_valid_distributions_use_hygu_short_keys(self) -> None:
        # Regression guard: the field must keep hygu's short keys (get_prepped_value
        # does the translation). A prior change set these to the backend's long keys,
        # which broke the validity guard for fields holding short keys.
        self.assertEqual(
            HyUncertainField._valid_distributions,
            ['det', 'nor', 'tnor', 'log', 'tlog', 'uni', 'beta'],
        )

    # ---- get_prepped_value(): hygu short key -> backend input object ----

    def test_prep_normal_maps_to_backend_normal(self) -> None:
        f = HyUncertainField('Test', value=1.0, slug='t', distr=Distributions.nor, mean=2.0, std=0.5)
        out = f.get_prepped_value()
        self.assertIsInstance(out, UncertainInput)
        self.assertEqual(out.distribution_type, 'normal')
        self.assertAlmostEqual(out.parameters['mean'], 2.0, delta=DELTA)
        self.assertAlmostEqual(out.parameters['std_deviation'], 0.5, delta=DELTA)

    def test_prep_trunc_normal(self) -> None:
        f = HyUncertainField('Test', value=1.0, slug='t', distr=Distributions.tnor,
                             mean=2.0, std=0.5, lower=0.0, upper=4.0)
        out = f.get_prepped_value()
        self.assertEqual(out.distribution_type, 'trunc_normal')
        self.assertAlmostEqual(out.parameters['lower_bound'], 0.0, delta=DELTA)
        self.assertAlmostEqual(out.parameters['upper_bound'], 4.0, delta=DELTA)

    def test_prep_lognormal(self) -> None:
        f = HyUncertainField('Test', value=1.0, slug='t', distr=Distributions.log, mu=0.5, sigma=0.3)
        out = f.get_prepped_value()
        self.assertEqual(out.distribution_type, 'lognormal')
        self.assertAlmostEqual(out.parameters['mu'], 0.5, delta=DELTA)
        self.assertAlmostEqual(out.parameters['sigma'], 0.3, delta=DELTA)

    def test_prep_trunc_lognormal(self) -> None:
        f = HyUncertainField('Test', value=1.0, slug='t', distr=Distributions.tlog,
                             mu=0.5, sigma=0.3, lower=0.1, upper=5.0)
        out = f.get_prepped_value()
        self.assertEqual(out.distribution_type, 'trunc_lognormal')
        self.assertAlmostEqual(out.parameters['mu'], 0.5, delta=DELTA)
        self.assertAlmostEqual(out.parameters['sigma'], 0.3, delta=DELTA)

    def test_prep_uniform(self) -> None:
        f = HyUncertainField('Test', value=1.0, slug='t', distr=Distributions.uni, lower=1.0, upper=2.0)
        out = f.get_prepped_value()
        self.assertEqual(out.distribution_type, 'uniform')
        self.assertAlmostEqual(out.parameters['lower_bound'], 1.0, delta=DELTA)
        self.assertAlmostEqual(out.parameters['upper_bound'], 2.0, delta=DELTA)

    def test_prep_beta_uses_a_b_params(self) -> None:
        # Backend beta distribution expects 'a'/'b', not 'alpha'/'beta'.
        f = HyUncertainField('Test', value=1.0, slug='t', distr=Distributions.beta, alpha=2.0, beta=3.0)
        out = f.get_prepped_value()
        self.assertEqual(out.distribution_type, 'beta')
        self.assertAlmostEqual(out.parameters['a'], 2.0, delta=DELTA)
        self.assertAlmostEqual(out.parameters['b'], 3.0, delta=DELTA)

    def test_prep_deterministic_returns_constant_input(self) -> None:
        f = HyUncertainField('Test', value=5.0, slug='t', distr=Distributions.det)
        out = f.get_prepped_value()
        self.assertIsInstance(out, ConstantInput)
        self.assertAlmostEqual(out.value, 5.0, delta=DELTA)

    # ---- set_values_from_uncertain_input(): backend long key -> hygu short key ----

    def test_set_values_normal_maps_to_short_key(self) -> None:
        f = HyUncertainField('Test', value=1.0, slug='t')
        ui = UncertainInput(name='t', distribution_type='normal',
                            parameters={'mean': 2.0, 'std_deviation': 0.5})
        f.set_values_from_uncertain_input(ui)
        self.assertEqual(f._distr, Distributions.nor)
        self.assertAlmostEqual(f._mean, 2.0, delta=DELTA)
        self.assertAlmostEqual(f._std, 0.5, delta=DELTA)

    def test_set_values_lognormal_maps_to_short_key(self) -> None:
        f = HyUncertainField('Test', value=1.0, slug='t')
        ui = UncertainInput(name='t', distribution_type='lognormal',
                            parameters={'mu': 0.5, 'sigma': 0.3})
        f.set_values_from_uncertain_input(ui)
        self.assertEqual(f._distr, Distributions.log)
        self.assertAlmostEqual(f._mu, 0.5, delta=DELTA)
        self.assertAlmostEqual(f._sigma, 0.3, delta=DELTA)

    def test_set_values_beta_reads_a_b_params(self) -> None:
        # Guards the 'a'/'b' (not 'alpha'/'beta') fix in set_values_from_uncertain_input.
        f = HyUncertainField('Test', value=1.0, slug='t')
        ui = UncertainInput(name='t', distribution_type='beta', parameters={'a': 2.0, 'b': 3.0})
        f.set_values_from_uncertain_input(ui)
        self.assertEqual(f._distr, Distributions.beta)
        self.assertAlmostEqual(f._alpha, 2.0, delta=DELTA)
        self.assertAlmostEqual(f._beta, 3.0, delta=DELTA)

    # ---- round trip backend -> field -> backend ----

    def test_round_trip_lognormal(self) -> None:
        ui = UncertainInput(name='t', distribution_type='lognormal',
                            parameters={'mu': 0.5, 'sigma': 0.3})
        f = HyUncertainField('Test', value=1.0, slug='t')
        f.set_values_from_uncertain_input(ui)
        out = f.get_prepped_value()
        self.assertEqual(out.distribution_type, 'lognormal')
        self.assertAlmostEqual(out.parameters['mu'], 0.5, delta=DELTA)
        self.assertAlmostEqual(out.parameters['sigma'], 0.3, delta=DELTA)

    def test_round_trip_beta(self) -> None:
        ui = UncertainInput(name='t', distribution_type='beta', parameters={'a': 2.0, 'b': 3.0})
        f = HyUncertainField('Test', value=1.0, slug='t')
        f.set_values_from_uncertain_input(ui)
        out = f.get_prepped_value()
        self.assertEqual(out.distribution_type, 'beta')
        self.assertAlmostEqual(out.parameters['a'], 2.0, delta=DELTA)
        self.assertAlmostEqual(out.parameters['b'], 3.0, delta=DELTA)


if __name__ == '__main__':
    unittest.main()
