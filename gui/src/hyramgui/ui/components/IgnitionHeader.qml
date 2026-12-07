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

import "ignition_columns.js" as Cols

/* Column headings for the ignition-probability table. */
Item {
    objectName: "ignitionHeader"
    property bool showPooling: true

    implicitWidth: Cols.tableWidth(showPooling)
    implicitHeight: heading.implicitHeight

    TableHeaderRow {
        id: heading
        anchors.fill: parent
        colSpacing: Cols.spacing
        columns: [
            { label: "Release Rate (kg/s)", width: Cols.rateW },
            { label: "Immediate Ignition", width: Cols.probW },
            { label: "Delayed Ignition", width: Cols.probW },
            { label: "Pooling Ignition", width: Cols.probW, visible: showPooling },
            // Aligns with the row's delete button.
            { width: Cols.deleteW },
        ]
    }

}
