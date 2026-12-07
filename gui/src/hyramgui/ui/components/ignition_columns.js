/*
 * Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 *
 */
.pragma library

/* Shared widths for the ignition-probability header and rows. */
var rateW = 150;
var probW = 170;
var inputW = 110;
var deleteW = 44;
var spacing = 8;

/* Total width of the table, with or without the pooling column. */
function tableWidth(showPooling) {
    var columns = rateW + (showPooling ? 3 : 2) * probW + deleteW;
    return columns + (showPooling ? 5 : 4) * spacing;
}
