/*
 * Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 */
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import QtQuick.Window
import QtQuick.Controls.Material 2.12

import "../../hygu/ui/utils.js" as Utils
import hygu.ui
import hygu.ui.components
import hygu.ui.components.buttons
import hygu.ui.parameters
import "../components"
import hygu.classes
import hyram.classes


Item {
    property DistributionFormField param;
    property string tipText;
    property bool hasError: false
    property string errorMsg: ""
    property bool isReadOnly: false
    property var distrs: ["beta", "ln", "ev"]
    property var distrIndexes: {"beta": 0, "ln": 1, "ev": 2}

    id: paramContainer

    Component.onCompleted:
    {
        refresh();
    }

    function refresh() {
        if (hasError) {
            paramContainer.Layout.preferredHeight = Globals.paramRowErrorHeight;
            paramLabel.color = Globals.color_danger;
            alertDisplay.message = errorMsg;
            alertDisplay.visible = true;
        } else {
            paramContainer.Layout.preferredHeight = Globals.paramRowHeight;
            paramLabel.color = Globals.color_primary;
            alertDisplay.message = "";
            alertDisplay.visible = false;
        }

        if (Utils.isNullish(param)) return;

        distrSelector.currentIndex = distrIndexes[param.distr];
        paInput.text = param.pa;
        pbInput.text = param.pb;
    }

    Row
    {
        id: paramInputRow

        Component.onCompleted:
        {
            refresh();
        }

        RowLayout
        {
            id: paramGrid

            Connections {
                target: param
                function onModelChanged() { refresh(); }
                function onDistrChanged() { refresh(); }
                function onPChanged() { refresh(); }
            }

            ParamLabel {
                id: paramLabel
                text: param?.label_rtf ?? ''
                tipText: paramContainer.tipText
                Layout.preferredWidth: Globals.paramLabelWidth + 100
                font.pixelSize: Globals.labelFontSize
                textFormat: Text.RichText
                wrapMode: Text.WordWrap
            }

            DenseComboBox {
                id: distrSelector
                Layout.preferredWidth: 145
                Layout.maximumWidth: 145
                model: ["Beta", "LogNormal", "Expected value"]
                currentIndex: if (param !== null) distrIndexes[param.distr]
                onActivated: {
                    if (param !== null) param.distr = distrs[currentIndex];
                }
            }

            DoubleTextInput {
                id: paInput
                field: 'pa'
                tooltip.text: "Enter a value"
            }
            DoubleTextInput {
                id: pbInput
                field: 'pb'
                visible: distrSelector.currentIndex === 0 || distrSelector.currentIndex === 1
            }
        }
    }

    InlineAlert {
        id: alertDisplay
        anchors.top: paramInputRow.bottom
    }

}
