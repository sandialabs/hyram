/*
 * Copyright 2023-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import "../"
import "../components"
import "../components/buttons"

ColumnLayout {
    id: root
    required property QtObject rows
    property string labelText: "Positions (m)"
    signal positionEdited(int index, var values)
    signal positionRemoved(int index)
    signal positionAdded()
    spacing: Globals.spaceXs

    ParamLabel { text: root.labelText }
    RowLayout {
        spacing: Globals.spaceSm
        Repeater {
            model: ["X", "Y", "Z"]
            BodyText {
                required property string modelData
                text: modelData
                Layout.preferredWidth: Globals.defaultSelectorW
            }
        }
    }
    ListView {
        id: rowView
        objectName: root.objectName + ".list"
        model: root.rows
        clip: true
        spacing: Globals.spaceXs
        Layout.preferredWidth: 4 * Globals.defaultSelectorW
        Layout.preferredHeight: Math.min(count, 8) * (Globals.inputFieldHeight + spacing)
        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
        delegate: RowLayout {
            id: positionRow
            width: rowView.width - Globals.spaceLg
            required property int index
            required property var rowData
            property bool ready: false
            Component.onCompleted: ready = true
            onRowDataChanged: {
                if (!ready) return;
                for (var axis = 0; axis < coordinates.count; axis++)
                    coordinates.itemAt(axis).val = rowData[axis];
            }
            spacing: Globals.spaceSm
            Repeater {
                id: coordinates
                model: 3
                NumInput {
                    id: coordinate
                    required property int index
                    property bool ready: false
                    Component.onCompleted: ready = true
                    objectName: root.objectName + ".row" + positionRow.index + "." + ["x", "y", "z"][index]
                    val: positionRow.rowData[index]
                    w: Globals.defaultSelectorW
                    Layout.preferredWidth: Globals.defaultSelectorW
                    Layout.minimumWidth: Globals.defaultSelectorW
                    Layout.maximumWidth: Globals.defaultSelectorW
                    accessibleName: "Position " + (positionRow.index + 1) + " " + ["X", "Y", "Z"][index]
                    onValChanged: {
                        if (!ready || val === positionRow.rowData[index]) return;
                        var values = positionRow.rowData.slice();
                        values[index] = val;
                        root.positionEdited(positionRow.index, values);
                    }
                }
            }
            IconButton {
                objectName: root.objectName + ".remove" + positionRow.index
                img: "trash-solid"
                tooltip: "Remove position"
                onClicked: root.positionRemoved(positionRow.index)
            }
            Item { Layout.fillWidth: true }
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
