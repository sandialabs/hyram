"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

Runtime configuration for hygu.

Host apps build a HyguConfig and call configure() once at startup; hygu
reads via get_config(). When a host_settings module is supplied, writes
forward to its UPPER_CASE attributes so legacy module-globals stay in
sync.
"""
from __future__ import annotations

from typing import Any, Optional


# Mapping from HyguConfig snake_case field to host module UPPER_CASE attribute.
_HOST_NAMES: dict[str, str] = {
    "app_name": "APPNAME",
    "app_name_lower": "APPNAME_LOWER",
    "version": "VERSION",
    "debug": "DEBUG",
    "is_windows": "IS_WINDOWS",
    "use_subprocess": "USE_SUBPROCESS",
    "shutdown_timer": "SHUTDOWN_TIMER",
    "cwd_dir": "CWD_DIR",
    "data_dir": "DATA_DIR",
    "session_dir": "SESSION_DIR",
    "user_set_session_dir": "USER_SET_SESSION_DIR",
    "mp_pool": "MP_POOL",
}

_DEFAULTS: dict[str, Any] = {
    "app_name": "App",
    "app_name_lower": "app",
    "version": "0.0.0",
    "debug": False,
    "is_windows": False,
    "use_subprocess": True,
    "shutdown_timer": 5,
    "cwd_dir": None,
    "data_dir": None,
    "session_dir": None,
    "user_set_session_dir": False,
    "mp_pool": None,
}


class HyguConfig:
    """Runtime configuration store.

    Without ``host_settings``, values live on the instance (used by tests).
    With one, reads and writes pass through to the host module's
    UPPER_CASE attributes so module-globals and hygu state stay in sync.
    """

    def __init__(self, host_settings: Any = None, **overrides: Any) -> None:
        object.__setattr__(self, "_host_settings", host_settings)
        object.__setattr__(self, "_local_values", {})
        if host_settings is None:
            values = dict(_DEFAULTS)
            values.update(overrides)
            for name, value in values.items():
                setattr(self, name, value)
        else:
            for name, value in overrides.items():
                setattr(self, name, value)

    def __getattr__(self, name: str) -> Any:
        if name in _HOST_NAMES:
            host = object.__getattribute__(self, "_host_settings")
            if host is not None:
                return getattr(host, _HOST_NAMES[name], None)
            return object.__getattribute__(self, "_local_values").get(name)
        raise AttributeError(f"HyguConfig has no attribute {name!r}")

    def __setattr__(self, name: str, value: Any) -> None:
        if name in _HOST_NAMES:
            host = object.__getattribute__(self, "_host_settings")
            if host is not None:
                setattr(host, _HOST_NAMES[name], value)
            else:
                object.__getattribute__(self, "_local_values")[name] = value
        else:
            raise AttributeError(
                f"HyguConfig has no attribute {name!r}; "
                f"valid fields are: {sorted(_HOST_NAMES)}"
            )


_config: Optional[HyguConfig] = None


def configure(config: HyguConfig) -> None:
    """Install runtime config. Call once at app startup, before any other
    hygu module is imported."""
    global _config
    _config = config


def get_config() -> HyguConfig:
    """Return the active config, or a default one so module-level imports
    don't fail when no host has called configure() yet."""
    global _config
    if _config is None:
        _config = HyguConfig()
    return _config
