/*
 * Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 */

import QtQuick
import QtQuick.Layouts

import hygu.ui

/* Shared table header. Columns contain label, width, and optional alignment/visibility. */
Item {
    id: root

    property var columns: []
    property int colSpacing: 8

    implicitHeight: headerRow.implicitHeight + 6

    RowLayout {
        id: headerRow
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 4
        spacing: root.colSpacing

        Repeater {
            model: root.columns
            delegate: Text {
                required property var modelData
                visible: modelData.visible ?? true
                text: modelData.label ?? ""
                color: Globals.color_text_secondary
                font.pixelSize: Globals.labelFontSize - 1
                font.bold: true
                horizontalAlignment: modelData.align === "left" ? Text.AlignLeft
                                                                : Text.AlignHCenter
                wrapMode: Text.WordWrap
                Layout.preferredWidth: modelData.width
            }
        }
    }

    Rectangle {
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        height: 1
        color: Globals.color_border_strong
    }
}
