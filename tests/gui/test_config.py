"""
Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the GNU General Public License along with HyRAM+.
If not, see https://www.gnu.org/licenses/.
"""
import unittest

from hyramgui import app_settings
from hyramgui.hygu.config import get_config, HyguConfig


class HyguConfigDITestCase(unittest.TestCase):
    """Guards the hygu.config dependency-injection wiring done in
    hyramgui/__init__.py. The new hygu reads runtime settings (cwd_dir, etc.)
    via get_config(); the host app must call configure(HyguConfig(host_settings))
    so hygu sees HyRAM's app_settings instead of unconfigured defaults.
    """

    def setUp(self) -> None:
        app_settings.init()

    def test_import_installs_host_bound_config(self) -> None:
        # Importing hyramgui (at module load) must have installed a HyguConfig
        # bound to app_settings, so hygu resolves a real cwd_dir rather than None.
        cfg = get_config()
        self.assertIsNotNone(cfg.cwd_dir)
        self.assertEqual(cfg.cwd_dir, app_settings.CWD_DIR)

    def test_config_reads_forward_to_host(self) -> None:
        cfg = HyguConfig(host_settings=app_settings)
        self.assertEqual(cfg.app_name, app_settings.APPNAME)
        self.assertEqual(cfg.data_dir, app_settings.DATA_DIR)

    def test_config_writes_forward_to_host(self) -> None:
        cfg = HyguConfig(host_settings=app_settings)
        original = app_settings.SESSION_DIR
        try:
            cfg.session_dir = 'sentinel'
            self.assertEqual(app_settings.SESSION_DIR, 'sentinel')
            self.assertEqual(cfg.session_dir, 'sentinel')
        finally:
            app_settings.SESSION_DIR = original

    def test_unknown_field_raises(self) -> None:
        cfg = HyguConfig(host_settings=app_settings)
        with self.assertRaises(AttributeError):
            cfg.not_a_real_setting = 5


if __name__ == '__main__':
    unittest.main()
