#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

"""Reusing flow solutions across UQ samples must not change any of them.

The cache hands the same Flame and Jet objects to sample after sample, so the risk this
guards against is a sample quietly inheriting something from the one before it: these
compare a cached run against an uncached one and require exact agreement, not closeness.
"""
import pytest

from hyram.qra.uq import conduct_uq_analysis
from hyram.qra.uq.distributions import ConstantInput, UncertainInput, UQMultiInput

from hyramgui.models import uq_cache


LEAK_SIZES = [0.01, 0.1, 1.0, 10.0, 100.0]
N_OCCUPANTS = 6


def _component(name, quantity):
    return UQMultiInput(
        name=name, quantity=quantity,
        inputs=[UncertainInput(name=size, distribution_type='lognormal',
                               parameters={'mu': mu, 'sigma': 0.67})
                for size, mu in zip(LEAK_SIZES, [-13.0, -14.0, -15.0, -16.0, -17.0])])


def _uncertain_parameters(sample_release_state: bool):
    """The uncertain inputs for a study, with the release state held or sampled."""
    if sample_release_state:
        state = [UncertainInput(name='rel_pres', distribution_type='normal',
                                parameters={'mean': 3.5e7, 'std_deviation': 1e6}),
                 ConstantInput(name='amb_pres', value=101325.0)]
    else:
        state = [ConstantInput(name='rel_pres', value=3.5e7),
                 ConstantInput(name='amb_pres', value=101325.0)]
    return [
        _component('valve', 5),
        _component('joint', 35),
        UQMultiInput(name='locations', quantity=N_OCCUPANTS, inputs=[
            UncertainInput(name='x', distribution_type='uniform',
                           parameters={'lower_bound': 1.0, 'upper_bound': 20.0}),
            ConstantInput(name='y', value=0.0),
            UncertainInput(name='z', distribution_type='uniform',
                           parameters={'lower_bound': 1.0, 'upper_bound': 12.0}),
        ]),
        ConstantInput(name='amb_temp', value=288.0),
        ConstantInput(name='rel_temp', value=287.8),
    ] + state


STATIC = {
    'pipe_inner_diam': 0.00695,
    'rel_species': 'H2',
    'rel_phase': None,
    'occupant_hours': [2000.0] * N_OCCUPANTS,
    'discharge_coeff': 1.0,
    'detection_credit': 0.9,
    'overp_method': 'bst',
    'tnt_factor': 0.03,
    'bst_flame_speed': 0.35,
    'thermal_probit_id': 'eise',
    'exposure_time': 30.0,
    'overp_probit_id': 'head',
    'nozzle_model': 'yuce',
    'rel_angle': 0.0,
    'rel_humid': 0.89,
    'ign_probs': {'flow_thresholds': [0.125, 6.25],
                  'immed_ign_probs': [0.008, 0.053, 0.23],
                  'delayed_ign_probs': [0.004, 0.027, 0.12],
                  'pooling_ign_probs': [0.0, 0.0, 0.0]},
    'verbose': False,
}

METRICS = ('total_pll', 'far', 'air')


@pytest.fixture(autouse=True)
def _clean_cache():
    """Every test starts with the real classes in place and nothing held."""
    uq_cache.uninstall()
    yield
    uq_cache.uninstall()


def _evaluate(inputs_per_sample):
    return [{metric: conducted[metric] for metric in METRICS}
            for conducted in (conduct_uq_analysis(sample, STATIC)
                              for sample in inputs_per_sample)]


def _study_inputs(sample_release_state, num_samples=4):
    from hyramgui.models import uq_runner
    _, inputs_per_sample = uq_runner.build_study(
        study_type='random', num_samples=num_samples,
        uncertain_parameters=_uncertain_parameters(sample_release_state),
        static_parameters=STATIC, random_seed=20260731)
    return inputs_per_sample


@pytest.mark.parametrize('sample_release_state', [False, True],
                         ids=['state_held', 'state_sampled'])
def test_cached_samples_match_uncached_exactly(sample_release_state):
    """Cached and uncached runs of the same study agree bit for bit."""
    inputs_per_sample = _study_inputs(sample_release_state)

    uncached = _evaluate(inputs_per_sample)
    uq_cache.install()
    cached = _evaluate(inputs_per_sample)

    assert cached == uncached


def test_flows_are_reused_when_the_release_state_is_held():
    """A study that does not vary the state solves each leak size once, not once
    per sample."""
    inputs_per_sample = _study_inputs(sample_release_state=False, num_samples=4)
    uq_cache.install()
    _evaluate(inputs_per_sample)

    # Five leak sizes, one flow apiece, however many samples were run.
    assert uq_cache.stats()['flows'] == 5


def test_a_sampled_release_state_grows_the_cache_per_sample():
    """The case the cache cannot help still produces correct results, and is what the
    size bound exists for."""
    inputs_per_sample = _study_inputs(sample_release_state=True, num_samples=3)
    uq_cache.install()
    _evaluate(inputs_per_sample)

    assert uq_cache.stats()['flows'] == 5 * 3


def test_cache_is_dropped_once_it_passes_its_bound(monkeypatch):
    """Past the bound the cache is dropped wholesale rather than growing forever."""
    monkeypatch.setattr(uq_cache, 'MAX_STATES', 6)
    inputs_per_sample = _study_inputs(sample_release_state=True, num_samples=4)
    uq_cache.install()
    _evaluate(inputs_per_sample)

    assert uq_cache.stats()['flows'] <= uq_cache.MAX_STATES + 5


def test_uninstall_restores_the_real_classes():
    from hyram.qra import analysis as qra_analysis
    from hyram.phys import DevelopingFlow

    uq_cache.install()
    assert qra_analysis.DevelopingFlow is not DevelopingFlow
    uq_cache.uninstall()
    assert qra_analysis.DevelopingFlow is DevelopingFlow
    assert uq_cache.stats() == {'flows': 0, 'flames': 0, 'jets': 0, 'chems': 0}
