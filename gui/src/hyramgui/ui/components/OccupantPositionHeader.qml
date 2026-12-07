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
import hygu.ui.parameters

import "occupant_position_columns.js" as Cols

/* Headings and shared unit selector for deterministic occupant positions. */
Item {
    id: root

    property alias unitsIndex: unitsCombo.currentIndex

    // The selector briefly reports -1 while it initializes.
    readonly property string unitAbbrev:
        app_form.occupant_unit_abbrevs[unitsCombo.currentIndex] ?? ""

    // Excludes programmatic changes made while loading the model.
    signal unitsPicked()

    implicitWidth: Cols.tableWidth()
    implicitHeight: unitsRow.implicitHeight + heading.implicitHeight + 6

    RowLayout {
        id: unitsRow
        anchors.left: parent.left
        anchors.top: parent.top
        spacing: 6

        Text {
            text: "Position units"
            color: Globals.color_primary
            font.pixelSize: Globals.labelFontSize
        }
        DenseComboBox {
            id: unitsCombo
            model: app_form.occupant_unit_names
            currentIndex: 0
            Layout.preferredWidth: 105
            Layout.maximumWidth: 105
            onActivated: root.unitsPicked()
        }
        Text {
            text: "applies to every occupant below"
            color: Globals.color_text_muted
            font.italic: true
            font.pixelSize: Globals.labelFontSize
            Layout.leftMargin: 4
        }
    }

    TableHeaderRow {
        id: heading
        anchors.top: unitsRow.bottom
        anchors.topMargin: 6
        colSpacing: Cols.spacing
        columns: [
            { label: "Occupant", width: Cols.nameW, align: "left" },
            { label: "X (" + root.unitAbbrev + ")", width: Cols.coordW },
            { label: "Y (" + root.unitAbbrev + ")", width: Cols.coordW },
            { label: "Z (" + root.unitAbbrev + ")", width: Cols.coordW },
            { label: "Hours / yr", width: Cols.hoursW },
            // One slot spanning the row's duplicate and delete buttons.
            { width: Cols.duplicateW + Cols.deleteW + Cols.buttonSpacing },
        ]
    }

}
