/*
 * Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 */
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import hygu.ui
import hygu.ui.components
import hygu.ui.components.buttons
import hygu.ui.parameters

ColumnLayout {
    id: root
    required property QtObject controller
    signal positionRemoved(int index)
    signal positionAdded()
    readonly property int numberWidth: 64
    readonly property int coordinateWidth: 90
    readonly property int actionWidth: 44
    readonly property int columnSpacing: Globals.spaceSm
    readonly property int tableWidth: numberWidth + 3 * coordinateWidth + actionWidth + 4 * columnSpacing
    readonly property int rowHeight: Globals.inputFieldHeight + 10
    spacing: Globals.spaceXs

    RowLayout {
        spacing: Globals.spaceXs
        Text {
            text: "Position units"
            color: Globals.color_primary
            font.pixelSize: Globals.labelFontSize
        }
        DenseComboBox {
            objectName: root.objectName + ".units"
            model: root.controller.unit_names
            currentIndex: root.controller.units
            Layout.preferredWidth: 105
            Layout.maximumWidth: 105
            onActivated: root.controller.set_units(currentIndex)
        }
        Text {
            text: "applies to every position below"
            color: Globals.color_text_muted
            font.italic: true
            font.pixelSize: Globals.labelFontSize
            Layout.leftMargin: 4
        }
    }
    TableHeaderRow {
        objectName: root.objectName + ".header"
        Layout.preferredWidth: root.tableWidth
        colSpacing: root.columnSpacing
        columns: [
            { label: "Position", width: root.numberWidth },
            { label: "X (" + root.controller.unit_abbrev + ")", width: root.coordinateWidth },
            { label: "Y (" + root.controller.unit_abbrev + ")", width: root.coordinateWidth },
            { label: "Z (" + root.controller.unit_abbrev + ")", width: root.coordinateWidth },
            { width: root.actionWidth }
        ]
    }
    ListView {
        id: rowView
        objectName: root.objectName + ".list"
        model: root.controller.rows
        clip: true
        Layout.preferredWidth: root.tableWidth
        Layout.preferredHeight: Math.min(count, 8) * root.rowHeight
        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
        delegate: Rectangle {
            id: positionRow
            required property int index
            required property var rowData
            property bool ready: false
            width: root.tableWidth
            height: root.rowHeight
            radius: 4
            color: index % 2 === 0 ? Globals.color_surface_sunken : "transparent"
            Component.onCompleted: ready = true
            onRowDataChanged: {
                if (!ready) return;
                ready = false;
                try {
                    for (var axis = 0; axis < coordinates.count; axis++)
                        coordinates.itemAt(axis).val = rowData[axis];
                } finally {
                    ready = true;
                }
            }
            RowLayout {
                anchors.fill: parent
                anchors.topMargin: 5
                anchors.bottomMargin: 5
                spacing: root.columnSpacing
                Text {
                    text: positionRow.index + 1
                    color: Globals.color_text_secondary
                    font.pixelSize: Globals.labelFontSize
                    horizontalAlignment: Text.AlignHCenter
                    Layout.preferredWidth: root.numberWidth
                    Layout.maximumWidth: root.numberWidth
                }
                Repeater {
                    id: coordinates
                    model: 3
                    NumInput {
                        required property int index
                        objectName: root.objectName + ".row" + positionRow.index + "." + ["x", "y", "z"][index]
                        val: positionRow.rowData[index]
                        w: root.coordinateWidth
                        Layout.preferredWidth: root.coordinateWidth
                        Layout.maximumWidth: root.coordinateWidth
                        accessibleName: "Position " + (positionRow.index + 1) + " " + ["X", "Y", "Z"][index]
                        onValChanged: {
                            if (positionRow.ready && val !== positionRow.rowData[index])
                                root.controller.edit_coordinate(positionRow.index, index, val);
                        }
                    }
                }
                Item {
                    Layout.preferredWidth: root.actionWidth
                    Layout.preferredHeight: removeButton.implicitHeight
                    IconButton {
                        id: removeButton
                        anchors.centerIn: parent
                        objectName: root.objectName + ".remove" + positionRow.index
                        img: "trash-solid"
                        bgColor: Globals.color_danger_soft
                        tooltip: "Remove position"
                        onClicked: root.positionRemoved(positionRow.index)
                    }
                }
            }
        }
    }
    IconButton {
        objectName: root.objectName + ".add"
        img: "plus-solid"
        tooltip: "Add position"
        onClicked: {
            root.positionAdded();
            Qt.callLater(function() { rowView.positionViewAtEnd(); });
        }
    }
}
