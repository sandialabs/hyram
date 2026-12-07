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

import hygu.classes
import "../components"
import "../"


Rectangle {
    property IntFormField param;
    property bool hasError: false;
    property bool allowNull: false;
    property string errorMsg: "";
    property string tipText: "";
    property alias label: paramLabel;
    property alias input: valueInput;
    property int minValue: (param && param.min_value !== null) ? parseInt(param.min_value) : 0
    property int maxValue: (param && param.max_value !== null) ? parseInt(param.max_value) : 2e9

    id: container
    color: "transparent";
    width: paramInputRow.width
    Behavior on opacity {NumberAnimation { duration: 100 }}

    Component.onCompleted:
    {
        refresh();
    }

    function refresh()
    {
        valueInput.refresh();

        container.Layout.preferredHeight = Utils.paramRowHeight(hasError, paramLabel.implicitHeight,
                                                                Globals.paramRowHeight, Globals.paramRowErrorHeight);
        paramLabel.color = hasError ? Globals.color_danger : Globals.color_primary;
        alertDisplay.message = hasError ? errorMsg : "";
        alertDisplay.visible = hasError;
    }


    RowLayout
    {
        id: paramInputRow
        anchors.verticalCenter: parent.verticalCenter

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
            tipText: container.tipText
            Layout.preferredWidth: Globals.paramLabelWidth
            font.pixelSize: Globals.labelFontSize
            textFormat: Text.RichText
            wrapMode: Text.WordWrap
        }

        IntNullableParamInput {
            id: valueInput
            allowNullVal: allowNull
            Layout.preferredWidth: Globals.defaultInputW
            Layout.maximumWidth: Globals.defaultInputW
            min: minValue
            max: maxValue
            tooltip.text: param?.value_tooltip ?? "Enter a value between " + minValue + " and " + maxValue
        }
    }

    InlineAlert {
        id: alertDisplay
        anchors.top: paramInputRow.bottom
    }
}
