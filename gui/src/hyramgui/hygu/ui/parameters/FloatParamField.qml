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

import hygu.classes
import "../components"
import "../"


Rectangle {
    property NumFormField param;
    property string tipText;
    property bool hasError: false
    property string errorMsg: ""
    property bool isReadOnly: false
    property bool showUnitSelector: true
    // when true, the value may be cleared to null and renders blank
    property bool nullable: false
    property alias label: paramLabel;
    property alias input: valueInput;
    property alias extraText: extraTextId;
    // per-instance row/input height; override (e.g. for compact table cells) to shrink the field
    property int rowHeight: Globals.paramRowHeight
    // referenced by the default value tooltip; guard against a null/torn-down param
    property var minValue: (param && param.min_value != null) ? param.min_value : 0
    property var maxValue: (param && param.max_value != null) ? param.max_value : 0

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
        container.Layout.preferredHeight = Utils.paramRowHeight(hasError, paramLabel.implicitHeight,
                                                                rowHeight, Globals.paramRowErrorHeight);
        paramLabel.color = hasError ? Globals.color_danger : Globals.color_primary;
        alertDisplay.message = hasError ? errorMsg : "";
        alertDisplay.visible = hasError;

        if (showUnitSelector)
        {
            unitSelector.currentIndex = param.get_unit_index();
        }

        if (isReadOnly)
        {
            valueInput.visible = true;
            valueInput.readOnly = true;
            if (!nullable) valueInput.text = Utils.formatNum(param.value);
            return;
        }

        valueInput.refresh();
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
            function onUnitChanged() { refresh(); }
        }

        ParamLabel {
            id: paramLabel
            text: param?.label_rtf ?? ''
            tipText: container.tipText
            Layout.preferredWidth: Globals.paramLabelWidth
            Layout.alignment: Qt.AlignVCenter
            width: Globals.paramLabelWidth
            font.pixelSize: Globals.labelFontSize
            textFormat: Text.RichText
            wrapMode: Text.WordWrap
        }

        DoubleTextInput {
            id: valueInput
            field: 'value'
            nullable: container.nullable
            min: minValue
            max: maxValue
            // Borrow the row height only when it's SHORTER than a standard control (compact
            // fault-tree cells, rowHeight 26); a normal row is a few px taller than its
            // contents and would stretch this input past the selectors beside it.
            implicitHeight: Math.min(rowHeight, Globals.inputFieldHeight)
            Layout.preferredWidth: Globals.defaultInputW
            Layout.maximumWidth: Globals.defaultInputW
            Layout.alignment: Qt.AlignVCenter
            tooltip.text: container.nullable
                ? valueInput.tooltipText
                : (param?.value_tooltip ?? "Enter a value between " + Utils.formatNum(minValue) + " and " + Utils.formatNum(maxValue))
        }

        DenseComboBox {
            id: unitSelector
            accessibleName: (param?.label ?? '') + " units"
            Layout.alignment: Qt.AlignVCenter
            visible: showUnitSelector && param && param.unit_type !== 'unitless'
            model: param?.unit_choices ?? null
            currentIndex: param?.get_unit_index() ?? 0
            onActivated: {
                if (param !== null) param.unit = displayText
            }

        }

        Text {
            id: extraTextId
            color: Globals.color_primary
            Layout.leftMargin: Globals.spaceXs
            font.pixelSize: Globals.labelFontSize - 1
            textFormat: Text.RichText
        }

    }

    InlineAlert {
        id: alertDisplay
        anchors.top: paramInputRow.bottom
    }
}
