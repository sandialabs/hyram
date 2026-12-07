"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

Tooltip-context helpers shared by the truncated and uniform
distributions. Each returns the suffix appended to a base tooltip,
typically ``\\nMust be ≥ ...`` / ``\\nMust be ≤ ...`` lines. Message
text is asserted in tests, so don't rephrase casually.
"""
from __future__ import annotations

import numpy as np


def simple_min_max_tooltip(field) -> str:
    """Range context for sub-parameters without user bounds
    (Normal, Lognormal, Beta nominal/mean)."""
    context = ''
    if field._min_value != -np.inf:
        context += f"\nMust be ≥ {field.min_value_str}"
    if field._max_value != np.inf:
        context += f"\nMust be ≤ {field.max_value_str}"
    return context


def nominal_or_mean_with_bounds_tooltip(field) -> str:
    """Range context for bound-aware sub-parameters: prefers user
    lower/upper strings to min/max when set. Used by tnor/tlog/uni
    NOMINAL and (tnor only) MEAN."""
    context = ''
    if field._lower not in [None, -np.inf]:
        context += f"\nMust be ≥ lower bound {field.lower_str}"
    elif field._min_value != -np.inf:
        context += f"\nMust be ≥ {field.min_value_str}"
    if field._upper not in [None, np.inf]:
        context += f"\nMust be ≤ upper bound {field.upper_str}"
    elif field._max_value != np.inf:
        context += f"\nMust be ≤ {field.max_value_str}"
    return context


def lower_bound_tooltip(field) -> str:
    """Range context for the LOWER bound itself."""
    context = ''
    if field._min_value != -np.inf:
        context += f"\nMust be ≥ {field.min_value_str}"
    if field._upper not in [None, np.inf]:
        context += f"\nMust be ≤ upper bound {field.upper_str}"
    elif field._max_value != np.inf:
        context += f"\nMust be ≤ {field.max_value_str}"
    return context


def upper_bound_tooltip(field) -> str:
    """Range context for the UPPER bound itself."""
    context = ''
    if field._lower not in [None, -np.inf]:
        context += f"\nMust be ≥ lower bound {field.lower_str}"
    elif field._min_value != -np.inf:
        context += f"\nMust be ≥ {field.min_value_str}"
    if field._max_value != np.inf:
        context += f"\nMust be ≤ {field.max_value_str}"
    return context
