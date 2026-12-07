"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

Back-compat shim. ``UncertainField`` moved to
``hygu.models.uncertain_field`` after the strategy split; new code
should import from there.
"""
from .uncertain_field import UncertainField  # noqa: F401
