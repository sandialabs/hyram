/*
 * Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 *
 */

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import QtQuick.Window
import QtQuick.Controls.Material

import hygu.classes
import hygu.ui.parameters
import hygu.ui
import hygu.ui.components
import hygu.ui.components.buttons

import "../parameters"
import "ignition_columns.js" as Cols


/* One flow-rate threshold row in the table headed by IgnitionHeader. */
Rectangle {
    required property int index
    required property var modelData

    // Suppress writes during initialization and destruction.
    property bool watchChanges: false
    property var minRate;
    property var maxRate;
    property bool hideDelete: false

    Component.onCompleted: {
        setFromModel(modelData);
        watchChanges = true;
    }
    Component.onDestruction: watchChanges = false

    property bool showPooling: false

    id: rect
    objectName: "ignitionRow" + index
    width: Cols.tableWidth(showPooling)
    height: rowLayout.implicitHeight + 10
    radius: 4
    color: index % 2 === 0 ? Globals.color_surface_sunken : "transparent"

    clip: true  // hide extra content when collapsed
    Behavior on height { NumberAnimation { duration: 200}}

    Connections {target: immedProb; function onEditingFinished() { handleDataChanged(); } }
    Connections {target: immedProb; function onActiveFocusChanged() { handleDataChanged(); } }
    Connections {target: delayProb; function onEditingFinished() { handleDataChanged(); } }
    Connections {target: delayProb; function onActiveFocusChanged() { handleDataChanged(); } }
    Connections {target: poolProb; function onEditingFinished() { handleDataChanged(); } }
    Connections {target: poolProb; function onActiveFocusChanged() { handleDataChanged(); } }

    function getData() {
        var data = {
            "min": minRate,
            "max": maxRate,
            "immed": immedProb.val,
            "delay": delayProb.val,
            "pooling": poolProb.val,
        };
        return data;
    }

    function handleDataChanged()
    {
        if (watchChanges)
        {
            setModelIgnitionData(index);
        }
    }

    function setFromModel(data)
    {
        var watcher = watchChanges;
        watchChanges = false;

        minRate = data.min;
        maxRate = data.max;

        if (minRate === null || minRate === undefined)
        {
            rate.text = "< " + maxRate;
        }
        else if (maxRate === null || maxRate === undefined)
        {
            rate.text = "≥ " + minRate;
        }
        else
        {
            rate.text = "" + minRate + " - " + maxRate;
        }
        immedProb.val = data.immed;
        delayProb.val = data.delay;
        poolProb.val = data.pooling;

        watchChanges = watcher;
    }

    RowLayout {
        id: rowLayout
        anchors.fill: parent
        spacing: Cols.spacing

        Text {
            id: rate
            color: Globals.color_primary
            horizontalAlignment: Text.AlignHCenter
            Layout.alignment: Qt.AlignVCenter
            font.pixelSize: Globals.labelFontSize
            Layout.preferredWidth: Cols.rateW
        }

        // Pin inputs to the shared column width.
        NumInput {
            id: immedProb
            w: Cols.inputW
            Layout.preferredWidth: Cols.inputW
            Layout.fillWidth: false
            Layout.alignment: Qt.AlignVCenter | Qt.AlignHCenter
            Layout.leftMargin: (Cols.probW - Cols.inputW) / 2
            Layout.rightMargin: (Cols.probW - Cols.inputW) / 2
            min: 0
            max: 1
            accessibleName: "Immediate ignition probability"
            tipText: "Enter a value between 0 and 1"
        }

        NumInput {
            id: delayProb
            w: Cols.inputW
            Layout.preferredWidth: Cols.inputW
            Layout.fillWidth: false
            Layout.alignment: Qt.AlignVCenter | Qt.AlignHCenter
            Layout.leftMargin: (Cols.probW - Cols.inputW) / 2
            Layout.rightMargin: (Cols.probW - Cols.inputW) / 2
            min: 0
            max: 1
            accessibleName: "Delayed ignition probability"
            tipText: "Enter a value between 0 and 1"
        }

        NumInput {
            id: poolProb
            objectName: rect.objectName + ".pooling"
            visible: showPooling
            w: Cols.inputW
            Layout.preferredWidth: showPooling ? Cols.inputW : 0
            Layout.fillWidth: false
            Layout.alignment: Qt.AlignVCenter | Qt.AlignHCenter
            Layout.leftMargin: showPooling ? (Cols.probW - Cols.inputW) / 2 : 0
            Layout.rightMargin: showPooling ? (Cols.probW - Cols.inputW) / 2 : 0
            min: 0
            max: 1
            accessibleName: "Pooling ignition probability"
            tipText: "Probability of a delayed ignition over a cryogenic liquid pool (given delayed ignition). Requires a nonzero delayed ignition probability and a pool surface."
        }

        // Keep the delete column aligned when the button is hidden.
        Item {
            Layout.preferredWidth: Cols.deleteW
            Layout.preferredHeight: deleteBtn.implicitHeight
            Layout.alignment: Qt.AlignVCenter

            IconButton {
                id: deleteBtn
                anchors.centerIn: parent
                visible: !rect.hideDelete
                enabled: !rect.hideDelete
                img: 'trash-solid'
                tooltip: "Remove ignition"
                bgColor: Globals.color_danger_soft
                onClicked: function() {
                    removeIgnition(index);
                }
            }
        }
    }
}
