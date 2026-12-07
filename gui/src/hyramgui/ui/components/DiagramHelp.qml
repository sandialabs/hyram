/*
 * Copyright 2023-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 */

import QtQuick
import QtQuick.Layouts
import hygu.ui
import hygu.ui.components

RowLayout {
    id: root
    property string title: ""
    property string diagramSource: ""
    property string tipText: ""
    property int popupWidth: 1050

    Text {
        text: root.title
        visible: root.title.length > 0
        font.bold: true
        font.pixelSize: Globals.labelFontSize
        Layout.alignment: Qt.AlignVCenter
    }
    HelpPopup {
        id: help
        objectName: root.objectName + ".button"
        w: root.popupWidth
        h: diagramColumn.height + 30
        tipText: root.tipText
        ColumnLayout {
            id: diagramColumn
            parent: help.contentRef
            width: parent.width - 20
            SimImage {
                objectName: root.objectName + ".image"
                filename: root.diagramSource
                source: root.diagramSource
                useHeight: false
                w: parent.width
            }
        }
    }
}
