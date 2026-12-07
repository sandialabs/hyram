/*
 * Copyright 2023-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import hygu.classes
import "../"
import "../components"
import "../components/buttons"

RowLayout {
    id: root
    required property NumListFormField param
    property string labelText: param.label
    property string tipText: ""
    property string afterText: ""
    property int labelWidth: Globals.paramLabelWidth
    property int maxVisibleRows: 8
    readonly property int valueWidth: 160
    readonly property int actionWidth: 76
    readonly property int rowHeight: Globals.inputFieldHeight + 2 * Globals.spaceXs
    readonly property int tableWidth: valueWidth + actionWidth + Globals.spaceSm
    enabled: param.enabled

    function addLevel() {
        newLevel.commit();
        if (!newLevel.isNull && root.param.add_entry(newLevel.value)) {
            newLevel.isNull = true;
            newLevel.forceActiveFocus();
            Qt.callLater(function() { rowView.positionViewAtEnd(); });
        }
    }

    ColumnLayout {
        Layout.preferredWidth: root.labelWidth
        Layout.maximumWidth: root.labelWidth
        Layout.alignment: Qt.AlignTop
        Layout.topMargin: Globals.spaceSm
        spacing: Globals.spaceXxs

        ParamLabel {
            id: headingLabel
            objectName: root.objectName + ".heading"
            text: root.labelText
            tipText: root.tipText
            font.pixelSize: Globals.fontH2
            font.weight: Font.DemiBold
            wrapMode: Text.WordWrap
            Layout.preferredWidth: root.labelWidth
            Layout.maximumWidth: root.labelWidth
        }
        Text {
            id: unitLabel
            objectName: root.objectName + ".unit"
            text: root.afterText ? "(" + root.afterText + ")" : ""
            visible: text.length > 0
            color: Globals.color_text_muted
            font.pixelSize: Globals.fontLabel
        }
    }

    ColumnLayout {
        id: editorColumn
        objectName: root.objectName + ".editor"
        Layout.preferredWidth: root.tableWidth
        Layout.alignment: Qt.AlignTop
        spacing: Globals.spaceXs

        ListView {
            id: rowView
            objectName: root.objectName + ".list"
            model: root.param.entries
            clip: true
            Layout.preferredWidth: root.tableWidth
            Layout.preferredHeight: Math.min(count, root.maxVisibleRows) * root.rowHeight
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
            delegate: Rectangle {
                id: entryRow
                width: rowView.width
                height: root.rowHeight
                required property int index
                required property real rowData
                property bool ready: false
                color: "transparent"
                Component.onCompleted: ready = true
                onRowDataChanged: if (ready) entryInput.val = rowData
                RowLayout {
                    anchors.fill: parent
                    spacing: Globals.spaceSm
                    NumInput {
                        id: entryInput
                        objectName: root.objectName + ".entry" + entryRow.index
                        val: entryRow.rowData
                        min: root.param.min_value
                        max: root.param.max_value
                        w: root.valueWidth
                        Layout.preferredWidth: root.valueWidth
                        Layout.maximumWidth: root.valueWidth
                        horizontalAlignment: Text.AlignRight
                        accessibleName: root.labelText + " level " + (entryRow.index + 1)
                        onValChanged: if (entryRow.ready && val !== entryRow.rowData)
                                          root.param.set_entry(entryRow.index, val)
                    }
                    Item {
                        Layout.preferredWidth: root.actionWidth
                        Layout.preferredHeight: removeButton.implicitHeight
                        IconButton {
                            id: removeButton
                            anchors.centerIn: parent
                            objectName: root.objectName + ".remove" + entryRow.index
                            img: "trash-solid"
                            flat: true
                            iconSize: 16
                            btnHeight: Globals.inputFieldHeight
                            tooltip: "Remove contour level"
                            onClicked: root.param.remove_entry(entryRow.index)
                        }
                    }
                }
            }
        }

        RowLayout {
            spacing: Globals.spaceSm
            NumInput {
                id: newLevel
                objectName: root.objectName + ".new"
                nullable: true
                // An Add action must not fall back to an earlier valid draft.
                onInputRejected: isNull = true
                min: root.param.min_value
                max: root.param.max_value
                w: root.valueWidth
                Layout.preferredWidth: root.valueWidth
                Layout.maximumWidth: root.valueWidth
                horizontalAlignment: Text.AlignRight
                placeholderText: activeFocus || text.length > 0 ? "" : "New level"
                accessibleName: "New " + root.labelText + " level"
                tipText: "Enter a contour level, then press Enter or Add."
                Keys.onReturnPressed: function(event) { root.addLevel(); event.accepted = true; }
                Keys.onEnterPressed: function(event) { root.addLevel(); event.accepted = true; }
            }
            IconTextButton {
                objectName: root.objectName + ".add"
                btnText: "Add"
                img: "plus-solid"
                iconSize: 14
                btnHeight: Globals.inputFieldHeight
                minWidth: root.actionWidth
                Layout.preferredWidth: root.actionWidth
                enabled: newLevel.text.trim().length > 0
                tooltip: "Add the entered contour level"
                onClicked: root.addLevel()
            }
        }
    }
}
