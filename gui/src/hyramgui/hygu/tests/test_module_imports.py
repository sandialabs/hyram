"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

Smoke tests for hygu modules that aren't exercised by the model-layer
unit / regression suites.

The other hygu test files target individual classes (Event, NumField,
ModelBase, distributions) and never load AnalysisThread, AppForm, etc.
That left a gap: import-time errors in those modules were only caught
when the live GUI launched. These tests close the gap by importing
every hygu module and instantiating the AnalysisThread.
"""
import importlib

import pytest


# ---------------------------------------------------------------- (A)
# Import-time smoke: catches bad relative imports, syntax errors,
# missing dependencies in modules not loaded by other unit tests.

@pytest.mark.parametrize("module_path", [
    "..config",
    "..threads",
    "..displays",
    "..forms.forms",
    "..forms.fields",
    "..forms.fields_probabilistic",
    "..forms.results",
    "..models.uncertain_field",
    "..models.fields_probabilistic",  # shim
    "..models.distributions",
])
def test_module_imports_clean(module_path: str):
    """Module loads with no exceptions at import time."""
    # Relative to this test package (<host>.hygu.tests) so the suite is
    # host-agnostic: '..config' -> '<host>.hygu.config'.
    importlib.import_module(module_path, package=__package__)


# ---------------------------------------------------------------- (B)
# AnalysisThread construction + clean shutdown. Catches breaks in the
# pool/manager wiring or the get_config().mp_pool assignment.

def test_analysis_thread_initializes_and_shuts_down():
    """AnalysisThread constructs, exposes its pool via hygu.config, and
    shuts down without leaking workers."""
    from ..config import get_config
    from ..models.models import ModelBase
    from ..threads import AnalysisThread

    thread = AnalysisThread(state=ModelBase(), num_processes=1)
    try:
        assert get_config().mp_pool is thread.pool, \
            "AnalysisThread did not register its pool with hygu.config"

        thread.start()
        thread.shutdown()
        thread.join(timeout=15)

        assert not thread.is_alive(), "thread did not exit after shutdown()"
        assert thread.is_shutdown, "AnalysisThread.is_shutdown was not set"
    finally:
        # Best-effort cleanup if any assertion above failed mid-cycle.
        if thread.is_alive():
            thread._do_shutdown = True
            thread.join(timeout=5)
        try:
            thread.manager.shutdown()
        except Exception:
            pass
