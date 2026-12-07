/*
 * Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 *
 */
.pragma library

/* Shared widths for the deterministic occupant-position header and rows. */
var nameW = 180;
var coordW = 90;
var hoursW = 84;
var duplicateW = 44;
var deleteW = 44;
var spacing = 8;

var buttonSpacing = 2;

function tableWidth() {
    return nameW + 3 * coordW + hoursW + duplicateW + deleteW + 5 * spacing + buttonSpacing;
}
