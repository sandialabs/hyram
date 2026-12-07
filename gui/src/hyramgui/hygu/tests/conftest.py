"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

Shared configuration for hygu's own test suite.
"""
import pytest

from ..utils.units_of_measurement import (UNIT_TYPES_DICT, UNIT_TYPES_LIST,
                                          reset_unit_types)


@pytest.fixture(autouse=True)
def hygu_default_unit_types():
    """Run every hygu test against hygu's built-in unit types.

    Host applications register their own unit types by mutating the shared
    registry in place, and some of them replace a hygu default outright: hyram
    installs a Pa-based Pressure over hygu's MPa-based one, both labeled 'pres'.
    That mutation happens at import time, and pytest imports every test module
    during collection, so merely collecting a host's test suite alongside this
    one is enough to swap the units out from under these tests: they assert
    against hygu's defaults and would fail by whatever factor separates the two
    (1e6, for Pa versus MPa).

    Snapshot the registry, reset it to hygu's defaults for the test, and restore
    the host's version afterward so the host's own tests are unaffected.
    """
    saved_dict = dict(UNIT_TYPES_DICT)
    saved_list = list(UNIT_TYPES_LIST)
    reset_unit_types()
    yield
    UNIT_TYPES_DICT.clear()
    UNIT_TYPES_DICT.update(saved_dict)
    UNIT_TYPES_LIST[:] = saved_list
