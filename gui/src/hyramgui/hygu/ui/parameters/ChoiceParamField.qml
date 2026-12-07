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

import "../components"
import hygu.classes
import "../"


Row {
    property ChoiceFormField param;
    property string tipText;
    property alias label: labelId;
    property alias selector: valueSelector;

    id: container
    Behavior on opacity {NumberAnimation { duration: 100 }}

    function refresh()
    {
        valueSelector.currentIndex = param.get_index()
    }

    height: Globals.choiceRowHeight
    Layout.preferredHeight: Math.max(Globals.choiceRowHeight, labelId.implicitHeight)
    width: layout.width
    Layout.preferredWidth: layout.width

    RowLayout {
        id: layout

        Connections {
            target: param
            function onModelChanged() { refresh(); }
        }

        ParamLabel {
            id: labelId
            text: param?.label ?? ''
            tipText: container.tipText
            font.pixelSize: Globals.labelFontSize
            Layout.preferredWidth: Globals.paramLabelWidth
            wrapMode: Text.WordWrap
        }

        DenseComboBox {
            id: valueSelector
            accessibleName: param?.label ?? ''
            Layout.preferredWidth: Globals.defaultSelectorW
            Layout.maximumWidth: Globals.defaultSelectorW
            model: param?.choices ?? null
            currentIndex: param?.get_index() ?? 0
            textRole: "display"
            onActivated: param.value = currentIndex
        }
    }
}
