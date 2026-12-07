/*
 * Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 *
 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 */

import QtQuick
import QtQuick.Controls
import hygu.ui

Row {
    id: root
    objectName: "chartModePills"

    property bool interactive: true
    signal modeSelected(bool interactiveMode)

    spacing: 6

    ButtonGroup { id: modeGroup; exclusive: true }

    Button {
        id: staticButton
        objectName: "staticChartPill"
        ButtonGroup.group: modeGroup
        checkable: true
        checked: !root.interactive
        height: 34
        text: "Static"
        width: 96
        onClicked: root.modeSelected(false)

        background: Rectangle {
            border.color: staticButton.checked ? Globals.color_accent : Globals.color_divider
            border.width: 1
            color: staticButton.checked ? Globals.color_accent : Globals.color_surface_alt
            radius: height / 2
        }
        contentItem: Text {
            color: staticButton.checked ? Globals.color_on_accent : Globals.color_primary
            font.bold: staticButton.checked
            font.pixelSize: Globals.fontSizeBase
            horizontalAlignment: Text.AlignHCenter
            text: staticButton.text
            verticalAlignment: Text.AlignVCenter
        }
    }

    Button {
        id: interactiveButton
        objectName: "interactiveChartPill"
        ButtonGroup.group: modeGroup
        checkable: true
        checked: root.interactive
        height: 34
        text: "Interactive"
        width: 112
        onClicked: root.modeSelected(true)

        background: Rectangle {
            border.color: interactiveButton.checked ? Globals.color_accent : Globals.color_divider
            border.width: 1
            color: interactiveButton.checked ? Globals.color_accent : Globals.color_surface_alt
            radius: height / 2
        }
        contentItem: Text {
            color: interactiveButton.checked ? Globals.color_on_accent : Globals.color_primary
            font.bold: interactiveButton.checked
            font.pixelSize: Globals.fontSizeBase
            horizontalAlignment: Text.AlignHCenter
            text: interactiveButton.text
            verticalAlignment: Text.AlignVCenter
        }
    }
}
