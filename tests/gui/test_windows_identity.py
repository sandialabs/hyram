# Copyright 2023-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
# Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights
# in this software. You should have received a copy of the GNU General Public License along with HyRAM+.
# If not, see https://www.gnu.org/licenses/.

"""Windows upgrades retain the shell identity used by installed shortcuts."""
from types import SimpleNamespace

from hyramgui import app_settings


def test_windows_identity_does_not_change_with_version(monkeypatch) -> None:
    identities = []
    shell = SimpleNamespace(SetCurrentProcessExplicitAppUserModelID=identities.append)
    monkeypatch.setattr(app_settings, 'windll', SimpleNamespace(shell32=shell), raising=False)
    monkeypatch.setattr(app_settings, 'IS_WINDOWS', True)
    monkeypatch.setattr(app_settings, 'USE_LOGFILE', False)
    expected = app_settings.CWD_DIR.joinpath('assets/windows_app_id.txt').read_text().strip()

    for version in ('7.0.0', '8.0.0'):
        monkeypatch.setattr(app_settings, 'VERSION', version)
        app_settings.init()

    assert expected
    assert identities == [expected, expected]
