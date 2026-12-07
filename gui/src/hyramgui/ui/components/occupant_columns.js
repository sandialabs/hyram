/*
 * Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 *
 */
.pragma library

/* Shared widths and vocabulary for the occupant-group header and rows. */
var expandW = 28;
var nameW = 180;
var countW = 70;
var hoursW = 80;
var positionW = 268;
var deleteW = 44;
var spacing = 8;

/* Total width of the table. Six columns, so five gaps between them. */
function tableWidth() {
    return expandW + nameW + countW + hoursW + positionW + deleteW + 5 * spacing;
}

/* Persisted distribution indices; do not reorder without a file migration. */
var NORMAL = 0;
var UNIFORM = 1;
var CONSTANT = 2;

/* Parameter labels in the same order as the Python-owned distribution choices. */
var distributionParams = [
    { paramA: "mean",  paramB: "std dev" },   // NORMAL
    { paramA: "min",   paramB: "max" },       // UNIFORM
    { paramA: "value", paramB: "" },          // CONSTANT
];
