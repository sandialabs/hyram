/*
 * Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 *
 */

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls

import hygu.ui
import hygu.ui.components

import "occupant_columns.js" as Cols

/* Column headings for the occupant-group table. */
Item {
    implicitWidth: Cols.tableWidth()
    implicitHeight: heading.implicitHeight

    TableHeaderRow {
        id: heading
        anchors.fill: parent
        colSpacing: Cols.spacing
        columns: [
            // Aligns with the row's expand button.
            { width: Cols.expandW },
            { label: "Group", width: Cols.nameW, align: "left" },
            { label: "Occupants", width: Cols.countW },
            { label: "Hours / yr", width: Cols.hoursW },
            { label: "Position", width: Cols.positionW, align: "left" },
            // Aligns with the row's delete button.
            { width: Cols.deleteW },
        ]
    }

}
