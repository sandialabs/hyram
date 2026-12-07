"""
Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the GNU General Public License along with HyRAM+.
If not, see https://www.gnu.org/licenses/.

"""
# Inject HyRAM's settings into hygu's runtime config before any models/forms are imported,
# so subprocess analysis workers and tests are configured too (not just the main() launch path).
from .hygu.config import configure as _configure, HyguConfig as _HyguConfig
from . import app_settings
_configure(_HyguConfig(host_settings=app_settings))
del _configure, _HyguConfig
