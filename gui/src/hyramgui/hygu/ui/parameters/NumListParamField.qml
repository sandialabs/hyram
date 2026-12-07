/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import QtQuick.Window
import QtQuick.Controls.Material

import "../utils.js" as Utils

import "../components"
import hygu.classes
import "../"


Item {
    property NumListFormField param;
    property int inputLength: 120;
    property bool hasError: false;
    property string errorMsg: "";
    property string tipText;
    property string afterText: "";
    property alias label: paramLabel;
    property alias input: valueInput;

    id: paramContainer

    Component.onCompleted:
    {
        refresh();
    }

    function refresh()
    {
        paramContainer.Layout.preferredHeight = Utils.paramRowHeight(hasError, paramLabel.implicitHeight,
                                                                     Globals.paramRowHeight, Globals.paramRowErrorHeight);
        paramLabel.color = hasError ? Globals.color_danger : Globals.color_primary;
        alertDisplay.message = hasError ? errorMsg : "";
        alertDisplay.visible = hasError;

        valueInput.visible = true;
        valueInput.text = param.value;
        valueInput.enabled = param.enabled;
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
                wrapMode: Text.WordWrap
            }

            StringTextField {
                id: valueInput
                allowBlank: true
                text: param.value
                field: "value"
                Layout.maximumWidth: inputLength
                Layout.preferredWidth: inputLength
                horizontalAlignment: Text.AlignLeft
            }

            Text {
                color: Globals.color_primary
                text: afterText
                visible: afterText !== ""

            }
        }
    }

    InlineAlert {
        id: alertDisplay
        anchors.top: paramInputRow.bottom
    }
}
