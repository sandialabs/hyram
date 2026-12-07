/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import QtQuick.Window
import QtQuick.Dialogs
import QtQuick.Controls.Material

import "../components"
import "../components/buttons"
import hygu.classes
import "../"


Item {
    property StringFormField param;
    property int inputLength: 240;
    property bool hasError: false;  // TODO: unused?
    property string errorMsg: "";
    property string tipText;
    property alias folderDialog: dialog;
    property alias extraButton: extraBtn;


    id: paramContainer
    // The selector is a two-row box (label + input, then the alert line). It grows if the
    // label wraps: ParamLabel wraps at the label column's width, and a 70px box would clip
    // the second line -- which is what every other param field already avoids by measuring
    // its label. Nothing moves while the label fits on one line.
    Layout.preferredHeight: Math.max(70, paramLabel.implicitHeight + 36)

    Component.onCompleted:
    {
        refresh();
    }

    function refresh()
    {
        // The alert binds itself to param.status/param.alert.
        paramLabel.color = Globals.color_text_levels[param.status];

        valueInput.visible = true;
        valueInput.text = param.value;
        valueInput.enabled = param.enabled;
    }

    FolderDialog {
        // dir selection handled in parent
        id: dialog
        currentFolder: "file:///" + param?.value
    }


    Row
    {
        id: paramInputRow

        Component.onCompleted:
        {
            refresh();
        }

        RowLayout {
            Connections {
                target: param
                function onModelChanged() { refresh(); }
            }

            ParamLabel {
                id: paramLabel
                text: param?.label ?? ''
                tipText: paramContainer.tipText
                Layout.preferredWidth: Globals.paramLabelWidth
                font.pixelSize: Globals.labelFontSize
            }

            StringTextField {
                id: valueInput
                text: param.value
                field: "value"
                readOnly: true
                Layout.maximumWidth: inputLength
                Layout.preferredWidth: inputLength
                horizontalAlignment: Text.AlignLeft
            }

            IconButton {
                id: folderBtn
                img: "ellipsis-solid"
                tooltip: "select an output directory for analysis results"
                Layout.maximumHeight: 40
                Layout.maximumWidth: Layout.maximumHeight * 9/8
                onClicked:
                {
                    dialog.open();
                }
            }

            IconButton {
                id: extraBtn
                img: "repeat-solid"
                tooltip: "Reset output behavior to always create new session directory"
                Layout.maximumHeight: 40
                Layout.maximumWidth: Layout.maximumHeight * 9/8
            }
        }
    }

    // Status message for the selection (invalid path, missing file, ...).
    Alert {
        id: alertDisplay
        anchors.left: parent.left
        anchors.leftMargin: Globals.alertIndent
        anchors.top: paramInputRow.bottom
        level: param?.status ?? 1
        message: param?.alert ?? ""
    }
}
