"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

Bound-aware validation helpers shared by the truncated and uniform
distributions. Each returns the error message (empty when acceptable);
the caller wraps it in a ``ValidationResponse``. Message text is
asserted in tests, so don't rephrase casually.
"""
from __future__ import annotations

import numpy as np


def validate_nominal_with_bounds(val, val_str, field) -> str:
    """NOMINAL vs both hard min/max and user-set lower/upper bounds.

    User bounds take precedence over min/max in the message; if both
    ends are violated, the upper-side message wins (last write).
    """
    msg = ''
    if field._lower is not None and val < field._lower:
        msg = f'Nominal value below lower bound ({val_str} < {field.lower_str})'
    elif val < field._min_value:
        msg = f'Nominal value below minimum ({val_str} < {field.min_value_str})'
    if field._upper is not None and val > field._upper:
        msg = f'Nominal value above upper bound ({val_str} > {field.upper_str})'
    elif val > field._max_value:
        msg = f'Nominal value above maximum ({val_str} > {field.max_value_str})'
    return msg


def validate_mean_with_bounds(val, val_str, field) -> str:
    """Same logic as :func:`validate_nominal_with_bounds`, relabelled
    for the truncated-Normal MEAN sub-parameter."""
    msg = ''
    if field._lower is not None and val < field._lower:
        msg = f'Mean below lower bound ({val_str} < {field.lower_str})'
    elif val < field._min_value:
        msg = f'Mean below minimum ({val_str} < {field.min_value_str})'
    if field._upper is not None and val > field._upper:
        msg = f'Mean above upper bound ({val_str} > {field.upper_str})'
    elif val > field._max_value:
        msg = f'Mean above maximum ({val_str} > {field.max_value_str})'
    return msg


def validate_lower(val, val_str, field) -> str:
    """LOWER bound vs min/max and the current upper bound. ``val=None`` means the
    bound was left empty; whether that is acceptable is the distribution's call
    (see ``DistributionBehavior.optional_params``), not this rule's."""
    msg = ''
    if val is None:
        return msg
    if val < field._min_value:
        msg = f'Lower bound is below minimum ({val_str} < {field.min_value_str})'
    if field._upper is not None and val > field._upper:
        msg = f'Lower bound is above upper bound ({val_str} > {field.upper_str})'
    elif val > field._max_value:
        msg = f'Lower bound is above maximum ({val_str} > {field.max_value_str})'
    return msg


def validate_upper(val, val_str, field) -> str:
    """UPPER bound vs min/max and the current lower bound. ``val=None``
    means infinity (blank input)."""
    msg = ''
    # vs max
    if val is None:
        if field._max_value != np.inf:
            msg = f'Upper bound must be below maximum ({field.max_value_str})'
    elif val > field._max_value:
        msg = f'Upper bound is above maximum ({val_str} > {field.max_value_str})'

    # vs lower / min
    if val is None:
        pass
    elif field._lower is not None and val < field._lower:
        msg = f'Upper bound is below lower bound ({val_str} < {field.lower_str})'
    elif val < field._min_value:
        msg = f'Upper bound is below minimum ({val_str} < {field.min_value_str})'

    return msg
