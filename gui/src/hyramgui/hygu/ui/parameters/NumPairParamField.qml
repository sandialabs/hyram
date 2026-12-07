/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import QtQuick.Window
import QtQuick.Controls.Material 2.12

import "../utils.js" as Utils
import "../components"
import hygu.classes
import "../"


Item {
    property NumFormField param1;
    property NumFormField param2;
    property string labelText;
    property string tipText;
    property bool hasError: false
    property string errorMsg: ""
    property bool isReadOnly: false

    id: param1Container

    Component.onCompleted:
    {
        refresh();
    }

    function refresh()
    {
        if (hasError)
        {
            param1Container.Layout.preferredHeight = Math.max(Globals.paramRowErrorHeight,
                                                              paramLabel.implicitHeight + Globals.paramRowErrorHeight - Globals.paramRowHeight);
            paramLabel.color = Globals.color_danger;
            alertDisplay.message = errorMsg;
            alertDisplay.visible = true;
        }
        else
        {
            param1Container.Layout.preferredHeight = Math.max(Globals.paramRowHeight, paramLabel.implicitHeight);
            paramLabel.color = Globals.color_primary;
            alertDisplay.message = "";
            alertDisplay.visible = false;
        }

        unitSelector.currentIndex = param1.get_unit_index();


        if (isReadOnly)
        {
            // Both halves read-only. Dormant: no call site sets isReadOnly.
            value1Input.font.italic = true;
            value2Input.font.italic = true;
            value1Input.text = Utils.formatNum(param1.value);
            value2Input.text = Utils.formatNum(param2.value);
            value1Input.readOnly = true;
            value2Input.readOnly = true;
            return;
        }

        value1Input.refreshLimits();
        value2Input.refreshLimits();
    }


    Row
    {
        id: paramInputRow

        Component.onCompleted:
        {
            refresh();
        }


        RowLayout {
            id: paramGrid

            Connections {
                target: param1
                function onModelChanged() { refresh(); }
                function onUnitChanged() { refresh(); }
            }

            ParamLabel {
                id: paramLabel
                text: labelText
                tipText: param1Container.tipText
                Layout.preferredWidth: Globals.paramLabelWidth
                width: Globals.paramLabelWidth
                font.pixelSize: Globals.labelFontSize
                textFormat: Text.RichText
            }

            DoubleTextInput {
                id: value1Input
                field: 'value'
                paramRef: param1
            }

            Text {
                text: "to"
                color: Globals.color_primary
                font.pixelSize: Globals.labelFontSize
                Layout.alignment: Qt.AlignVCenter
            }

            DoubleTextInput {
                id: value2Input
                field: 'value'
                paramRef: param2
            }

            DenseComboBox {
                id: unitSelector
                model: param1?.unit_choices ?? null
                currentIndex: param1?.get_unit_index() ?? 0
                onActivated: {
                    if (param1 !== null) param1.unit = displayText
                }
            }

        }
    }

    InlineAlert {
        id: alertDisplay
        anchors.top: paramInputRow.bottom
    }
}
