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
    property StringFormField param;
    property int inputLength: 120;
    property bool hasError: false;
    property string errorMsg: "";
    property string tipText;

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


    RowLayout
    {
        id: paramInputRow

        Component.onCompleted:
        {
            refresh();
        }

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
            Layout.maximumWidth: inputLength
            Layout.preferredWidth: inputLength
            horizontalAlignment: Text.AlignLeft
        }
    }

    InlineAlert {
        id: alertDisplay
        anchors.top: paramInputRow.bottom
    }
}
