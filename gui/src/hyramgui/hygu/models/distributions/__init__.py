"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

Distribution behavior package.

One stateless ``DistributionBehavior`` per distribution holds the
validation/visibility/tooltip/serialization rules; the field that
consults it owns all sub-parameter storage. The split lets the user
swap distribution at runtime without nulling already-entered values.
"""
from ...utils.distributions import Distributions
from .base import DistributionBehavior
from .beta import BetaDistributionBehavior
from .deterministic import DeterministicDistributionBehavior
from .lognormal import LognormalDistributionBehavior
from .normal import NormalDistributionBehavior
from .truncated_lognormal import TruncatedLognormalDistributionBehavior
from .truncated_normal import TruncatedNormalDistributionBehavior
from .uniform import UniformDistributionBehavior

# Singletons keyed by ``Distributions.{key}``.
DISTRIBUTION_REGISTRY = {
    Distributions.det: DeterministicDistributionBehavior(),
    Distributions.nor: NormalDistributionBehavior(),
    Distributions.log: LognormalDistributionBehavior(),
    Distributions.tnor: TruncatedNormalDistributionBehavior(),
    Distributions.tlog: TruncatedLognormalDistributionBehavior(),
    Distributions.uni: UniformDistributionBehavior(),
    Distributions.beta: BetaDistributionBehavior(),
}


def get_distribution_behavior(key: str) -> DistributionBehavior:
    """Behavior registered for ``key`` (a ``Distributions.*`` value).
    Raises ``KeyError`` for unknown keys — validate user input against
    ``Distributions.keys`` upstream."""
    return DISTRIBUTION_REGISTRY[key]


__all__ = [
    'DistributionBehavior',
    'DeterministicDistributionBehavior',
    'NormalDistributionBehavior',
    'LognormalDistributionBehavior',
    'TruncatedNormalDistributionBehavior',
    'TruncatedLognormalDistributionBehavior',
    'UniformDistributionBehavior',
    'BetaDistributionBehavior',
    'DISTRIBUTION_REGISTRY',
    'get_distribution_behavior',
]
