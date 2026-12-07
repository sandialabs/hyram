"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

"""
import logging
import os
import sys
from pathlib import Path
import tempfile


def _init_mpl_cache_dir():
    """
    Point matplotlib at a stable, writable, per-user font-cache directory.

    Must run BEFORE matplotlib is imported. PyInstaller's bundled runtime hook
    (pyi_rth_mplconfig) hard-sets MPLCONFIGDIR to a NEW temporary directory on every
    launch and deletes it at exit, so matplotlib rebuilds its font cache every single
    launch. Worse, each spawned worker process (spawn, not fork, on macOS/Windows) gets
    its own temp dir, so there is no shared build lock and the cache is rebuilt once per
    process ("Matplotlib is building the font cache..." printed N times).

    We therefore OVERRIDE that variable (not setdefault) with a persistent directory
    shared by every process. The first process to need the cache builds it under the
    build lock; the rest reuse it, and later launches skip the build entirely. Keyed per
    frozen-app name so each app's bundled-font paths stay valid.
    """
    try:
        if sys.platform == "win32":
            base = Path(os.getenv("APPDATA") or Path.home())
        else:
            base = Path("~/Library/Application Support").expanduser()
        name = Path(sys.executable).stem if getattr(sys, "frozen", False) else "hygu"
        cache = base / name / "matplotlib"
        cache.mkdir(parents=True, exist_ok=True)
        os.environ["MPLCONFIGDIR"] = str(cache)  # override PyInstaller's per-launch temp dir
    except Exception:
        pass  # fall back to matplotlib's default cache location


_init_mpl_cache_dir()

# Default interactive backend causes bouncing dock icons in macOS.
import matplotlib
from .utils import helpers


matplotlib.use("Agg")
matplotlib.rcParams['agg.path.chunksize'] = 10000


"""
This module contains default application-wide settings and parameters. Functionality and parameters here must be idempotent.
Do not import these settings directly. Import these into an app-specific settings file and then import that file.

"""

DEBUG = False
VERBOSE = True
USE_LOGFILE = True

APPNAME = ""
APPNAME_LOWER = ""
VERSION = ""

# Ascertain platform (Windows or Mac)
IS_WINDOWS = True
WINDOWS_APP_ID = ""
try:
    from ctypes import windll  # Only exists on Windows.
    IS_WINDOWS = True
except ImportError:
    IS_WINDOWS = False
except ModuleNotFoundError:
    IS_WINDOWS = False

# Disable to see exceptions in dev terminal
USE_SUBPROCESS = True
MP_POOL = None

# Max delay time, in seconds, in which to gracefully shut down thread and pool after user quits app.
SHUTDOWN_TIMER = 30

BASE_DIR = Path(os.path.dirname(__file__))

# Persistent application data directory for e.g. configuration files
DATA_DIR = None

# session_dir name includes time at app startup. Sub-processes must be passed its value directly.
SESSION_DIR = None
# Whether user manually set session dir
USER_SET_SESSION_DIR = False

# global app configuration
CONF_FILEPATH = None

# Check if running from pyinstaller bundle, i.e. installed as app
if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
    APPLICATION_MODE = True
    CWD_DIR = Path(sys._MEIPASS)
else:
    APPLICATION_MODE = False
    CWD_DIR = BASE_DIR.parent

# Dev-only access to in-development module code without reloading/reinstalling
# if not APPLICATION_MODE:
#     pkg_path = Path.cwd().parents[1].joinpath('src')
#     sys.path.insert(0, pkg_path.as_posix())

LOG_FORMAT = "%(asctime)s - %(process)d - %(levelname)s - %(message)s"
LOG_DT_FORMAT = "%d-%b-%y %H:%M:%S"
