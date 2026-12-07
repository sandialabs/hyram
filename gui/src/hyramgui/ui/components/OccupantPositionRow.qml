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
import QtQuick.Window
import QtQuick.Controls.Material

import hygu.classes
import hygu.ui
import hygu.ui.parameters
import hygu.ui.components
import hygu.ui.components.buttons

import "../parameters"
import "occupant_position_columns.js" as Cols


/* One deterministic occupant-position row. Units are selected for the whole table. */
Rectangle {
    id: rect

    required property int index
    required property var modelData

    // Suppress writes during initialization and destruction.
    property bool watchChanges: false

    Component.onCompleted: {
        setFromModel(modelData);
        watchChanges = true;
    }
    Component.onDestruction: watchChanges = false
    property bool canDelete: true;
    // Index into the position units, set by the table.
    property int units: 0;

    width: Cols.tableWidth()
    height: summaryRow.implicitHeight + 10
    radius: 4
    color: index % 2 === 0 ? Globals.color_surface_sunken : "transparent"

    Connections { target: groupName; function onEditingFinished() { handleDataChanged(); } }
    Connections { target: groupName; function onActiveFocusChanged() { handleDataChanged(); } }
    Connections { target: xInput; function onValChanged() { handleDataChanged(); } }
    Connections { target: yInput; function onValChanged() { handleDataChanged(); } }
    Connections { target: zInput; function onValChanged() { handleDataChanged(); } }
    Connections { target: hours; function onValChanged() { handleDataChanged(); } }

    function getData() {
        return {
            "descrip": groupName.text,
            "hours": hours.val,
            "units": rect.units,
            "x": xInput.val,
            "y": yInput.val,
            "z": zInput.val,
        };
    }

    function handleDataChanged() {
        if (watchChanges) {
            setModelOccupantPositions();
        }
    }

    function setFromModel(data) {
        var watcher = watchChanges;
        watchChanges = false;

        groupName.text = data.descrip;
        hours.val = data.hours;
        units = data.units;
        xInput.val = data.x;
        yInput.val = data.y;
        zInput.val = data.z;

        watchChanges = watcher;
    }

    RowLayout {
        id: summaryRow
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.topMargin: 5
        spacing: Cols.spacing

        TextField {
            id: groupName
            Material.containerStyle: Material.Outlined
            implicitHeight: Globals.inputFieldHeight
            topPadding: Globals.inputFieldPadding
            bottomPadding: Globals.inputFieldPadding
            Layout.preferredWidth: Cols.nameW
            Layout.maximumWidth: Cols.nameW
            Layout.alignment: Qt.AlignVCenter
            horizontalAlignment: Text.AlignLeft
            text: "Station worker"
            hoverEnabled: true
            Tip {
                visible: parent.hovered
                text: "(Optional) Enter a description of this occupant"
            }
        }

        NumInput {
            id: xInput
            w: Cols.coordW
            Layout.preferredWidth: Cols.coordW
            Layout.alignment: Qt.AlignVCenter
            val: 1
            accessibleName: "Occupant position along X"
            tipText: "Distance from the leak along the facility's length. The leak is at the origin and extends in +x."
        }

        NumInput {
            id: yInput
            w: Cols.coordW
            Layout.preferredWidth: Cols.coordW
            Layout.alignment: Qt.AlignVCenter
            val: 0
            accessibleName: "Occupant position along Y"
            tipText: "Height above the leak."
        }

        NumInput {
            id: zInput
            w: Cols.coordW
            Layout.preferredWidth: Cols.coordW
            Layout.alignment: Qt.AlignVCenter
            val: 1
            accessibleName: "Occupant position along Z"
            tipText: "Distance from the leak across the facility's width."
        }

        NumInput {
            id: hours
            w: Cols.hoursW
            Layout.preferredWidth: Cols.hoursW
            Layout.alignment: Qt.AlignVCenter
            val: 2000
            accessibleName: "Exposed hours per year"
            tipText: "Enter a positive number representing exposed hours per year for this occupant"
        }

        // Fixed slots keep action columns aligned.
        RowLayout {
            spacing: Cols.buttonSpacing
            Layout.alignment: Qt.AlignVCenter

            Item {
                Layout.preferredWidth: Cols.duplicateW
                Layout.preferredHeight: duplicateBtn.implicitHeight

                IconButton {
                    id: duplicateBtn
                    anchors.centerIn: parent
                    img: 'clone-solid'
                    tooltip: "Duplicate this occupant"
                    onClicked: function() { app_form.duplicate_occupant_position(rect.index); }
                }
            }

            Item {
                Layout.preferredWidth: Cols.deleteW
                Layout.preferredHeight: deleteBtn.implicitHeight

                IconButton {
                    id: deleteBtn
                    anchors.centerIn: parent
                    img: 'trash-solid'
                    enabled: rect.canDelete
                    opacity: rect.canDelete ? 1.0 : 0.35
                    tooltip: rect.canDelete ? "Remove occupant"
                                            : "An analysis needs at least one occupant"
                    bgColor: Globals.color_danger_soft
                    onClicked: function() { removeOccupantPosition(rect.index); }
                }
            }
        }
    }
}
