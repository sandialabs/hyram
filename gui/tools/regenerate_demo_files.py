#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

"""Rewrite the shipped demo files from the current State.

    python gui/tools/regenerate_demo_files.py            # rewrite in place
    python gui/tools/regenerate_demo_files.py --check     # report, change nothing

Demo files are complete form snapshots, including field metadata. Regeneration keeps
them synchronized with new fields and current bounds. The test suite also checks that
the generated content matches the shipped files.
"""
import argparse
import json
import os
import sys
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')  # before any Qt import

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from hyramgui.models.enums import FuelMixType, PhaseType  # noqa: E402
from hyramgui.models.models import State  # noqa: E402


# Values that define each demo rather than coming from a fresh State. The seed keeps
# generated occupant positions deterministic.
CARRIED = {
    'h2_defaults.hrm': ('seed', 'analysis_name'),
    # Leak frequencies and component counts are rebuilt for methane.
    'ch4_test.hrm': ('seed', 'analysis_name', 'fluid_phase', 'rel_t', 'rel_p', 'amb_p',
                     'leak_d', 'uo_overp_contours'),
}

INDENT = 4  # matches the files as they have always been written


def build_h2_defaults() -> State:
    """The default form exactly -- this is what File -> New restores."""
    return State()


def build_ch4_test() -> State:
    """Build the saturated-vapor methane demo through the form's change path."""
    state = State()
    state.rel_phase.value = PhaseType.svap
    state.conc_h2.value = 0.0
    state.conc_ch4.value = 100.0  # concentrations are shown as percentages
    if state.fuel_mix.value != FuelMixType.ch4:
        raise RuntimeError(f"fuel did not switch to methane (got {state.fuel_mix.value})")
    if state.valve_1.value is None:
        raise RuntimeError('methane leak frequencies did not load')
    return state


BUILDERS = {
    'h2_defaults.hrm': build_h2_defaults,
    'ch4_test.hrm': build_ch4_test,
}


def demo_path(name: str) -> Path:
    return State().demo_dir / name


def regenerate(name: str) -> str:
    """The file's new contents, as text."""
    state = BUILDERS[name]()
    old = json.loads((state.demo_dir / name).read_text(encoding='utf-8'))
    fresh = state.to_dict()

    missing = {field.slug for field in state.fields} - set(fresh)
    if missing:
        raise RuntimeError(f'to_dict did not describe {sorted(missing)}')

    for slug in CARRIED[name]:
        if slug in old and slug in fresh and old[slug].get('value') is not None:
            # Preserve the demo value, but use current field metadata.
            fresh[slug] = fresh[slug] | {'value': old[slug]['value']}

    return json.dumps(fresh, indent=INDENT) + '\n'


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--check', action='store_true',
                        help='report what would change and exit non-zero if anything would')
    args = parser.parse_args()

    stale = []
    for name in BUILDERS:
        path = demo_path(name)
        before = path.read_text(encoding='utf-8')
        after = regenerate(name)

        added = len(json.loads(after)) - len(json.loads(before))
        if before == after:
            print(f'{name}: up to date')
            continue

        stale.append(name)
        change = (f"+{added} field{'' if added == 1 else 's'}" if added else 'values only')
        if args.check:
            print(f'{name}: STALE ({change})')
        else:
            path.write_text(after, encoding='utf-8')
            print(f'{name}: rewritten ({change})')

    if args.check and stale:
        print(f"\n{len(stale)} demo file(s) stale. Rerun without --check to rewrite.")
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
