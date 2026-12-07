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
import hygu.ui
import hygu.ui.parameters
import hygu.ui.components
import hygu.ui.components.buttons

import "../parameters"
import "occupant_columns.js" as Cols


/* One expandable uncertain occupant-group row. */
Rectangle {
    id: rect
    objectName: "uqOccupantRow" + index

    required property int index
    required property var modelData

    // Suppress writes during initialization and destruction.
    property bool watchChanges: false
    property bool canDelete: true
    property bool expanded: false

    Component.onCompleted: {
        setFromModel(modelData);
        watchChanges = true;
    }
    onModelDataChanged: if (watchChanges) setFromModel(modelData)
    Component.onDestruction: watchChanges = false

    // The selector briefly reports -1 while it initializes.
    readonly property string unitAbbrev:
        app_form.occupant_unit_abbrevs[unitsCombo.currentIndex] ?? ""

    // The parameter labels for a distribution index, guarded for the frame a combo
    // still reports -1 while it builds.
    function paramLabels(distribution) {
        return Cols.distributionParams[distribution] ?? { paramA: "", paramB: "" };
    }

    /*
     * One axis, as a phrase short enough for the collapsed row. The range keeps
     * spaces around its dash because a bound can be negative, and "-3–3" is not
     * readable as a range from minus three to three.
     */
    function axisSummary(distribution, a, b) {
        if (distribution === Cols.CONSTANT) return "" + a;
        if (distribution === Cols.UNIFORM) return a + " – " + b;
        return a + " ± " + b;
    }

    // The group's position, spelled out for the closed row.
    readonly property string positionSummary:
        "X " + axisSummary(xAxis.distribution, xAxis.valueA, xAxis.valueB) +
        "  ·  Y " + axisSummary(yAxis.distribution, yAxis.valueA, yAxis.valueB) +
        "  ·  Z " + axisSummary(zAxis.distribution, zAxis.valueA, zAxis.valueB) +
        " " + unitAbbrev

    width: Cols.tableWidth()
    height: summaryRow.implicitHeight + 10 + (expanded ? detail.implicitHeight + 10 : 0)
    radius: 4
    color: index % 2 === 0 ? Globals.color_surface_sunken : "transparent"

    clip: true
    Behavior on height { NumberAnimation { duration: 200 } }

    Connections { target: nOccupants; function onValChanged() { handleDataChanged(); } }
    Connections { target: groupName; function onEditingFinished() { handleDataChanged(); } }
    Connections { target: groupName; function onActiveFocusChanged() { handleDataChanged(); } }
    Connections { target: hours; function onValChanged() { handleDataChanged(); } }
    Connections { target: unitsCombo; function onActivated() { handleDataChanged(); } }

    function getData() {
        return {
            "occupants": nOccupants.val,
            "descrip": groupName.text,
            "hours": hours.val,
            "units": unitsCombo.currentIndex,
            "xd": xAxis.distribution,
            "xa": xAxis.valueA,
            "xb": xAxis.valueB,
            "yd": yAxis.distribution,
            "ya": yAxis.valueA,
            "yb": yAxis.valueB,
            "zd": zAxis.distribution,
            "za": zAxis.valueA,
            "zb": zAxis.valueB,
        };
    }

    function handleDataChanged() {
        if (watchChanges) {
            setModelOccupantData();
        }
    }

    function setFromModel(data) {
        var watcher = watchChanges;
        watchChanges = false;

        nOccupants.val = data.occupants;
        groupName.text = data.descrip;
        hours.val = data.hours;
        unitsCombo.currentIndex = data.units;

        xAxis.distribution = data.xd;
        xAxis.valueA = data.xa;
        xAxis.valueB = data.xb;
        yAxis.distribution = data.yd;
        yAxis.valueA = data.ya;
        yAxis.valueB = data.yb;
        zAxis.distribution = data.zd;
        zAxis.valueA = data.za;
        zAxis.valueB = data.zb;

        watchChanges = watcher;
    }

    /* One axis distribution and its required parameters. */
    component AxisRow: RowLayout {
        id: axisRoot

        property string axisLabel: ""
        property alias distribution: distrCombo.currentIndex
        property alias valueA: inputA.val
        property alias valueB: inputB.val
        readonly property bool hasSecondParam: distrCombo.currentIndex !== Cols.CONSTANT

        signal edited()

        spacing: 6

        Text {
            text: axisRoot.axisLabel
            color: Globals.color_primary
            font.pixelSize: Globals.labelFontSize
            Layout.preferredWidth: 78
        }
        DenseComboBox {
            id: distrCombo
            model: app_form.occupant_distribution_names
            Layout.preferredWidth: 105
            Layout.maximumWidth: 105
            onActivated: axisRoot.edited()
        }
        Text {
            text: rect.paramLabels(distrCombo.currentIndex).paramA
            color: Globals.color_text_secondary
            font.pixelSize: Globals.labelFontSize
            horizontalAlignment: Text.AlignRight
            Layout.preferredWidth: 54
        }
        NumInput {
            id: inputA
            w: 78
            Layout.preferredWidth: 78
            accessibleName: axisRoot.axisLabel + " " + rect.paramLabels(distrCombo.currentIndex).paramA
            tipText: "Position of this group along " + axisRoot.axisLabel + "."
            onValChanged: axisRoot.edited()
        }
        Text {
            text: rect.paramLabels(distrCombo.currentIndex).paramB
            visible: axisRoot.hasSecondParam
            color: Globals.color_text_secondary
            font.pixelSize: Globals.labelFontSize
            horizontalAlignment: Text.AlignRight
            Layout.preferredWidth: axisRoot.hasSecondParam ? 54 : 0
        }
        NumInput {
            id: inputB
            visible: axisRoot.hasSecondParam
            w: 78
            Layout.preferredWidth: axisRoot.hasSecondParam ? 78 : 0
            accessibleName: axisRoot.axisLabel + " " + rect.paramLabels(distrCombo.currentIndex).paramB
            tipText: "Spread of this group along " + axisRoot.axisLabel + "."
            onValChanged: axisRoot.edited()
        }
    }

    ColumnLayout {
        id: container
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.topMargin: 5
        spacing: 10

        RowLayout {
            id: summaryRow
            Layout.fillWidth: true
            spacing: Cols.spacing

            IconButton {
                id: expandBtn
                objectName: rect.objectName + ".expand"
                Layout.preferredWidth: Cols.expandW
                Layout.alignment: Qt.AlignVCenter
                // Sized through iconSize; IconButton derives its own box from that, and
                // pinning implicitWidth/Height instead fights it.
                flat: true
                iconSize: 16
                img: rect.expanded ? 'chevron-down-solid' : 'chevron-right-solid'
                tooltip: rect.expanded ? "Hide position details" : "Edit position details"
                onClicked: function() { rect.expanded = !rect.expanded; }
            }

            TextField {
                id: groupName
                // Outlined, like every other input on the form. This alone was Filled,
                // which drew it as a shaded box and read as a highlight or an error.
                Material.containerStyle: Material.Outlined
                implicitHeight: Globals.inputFieldHeight
                topPadding: Globals.inputFieldPadding
                bottomPadding: Globals.inputFieldPadding
                Layout.preferredWidth: Cols.nameW
                Layout.maximumWidth: Cols.nameW
                Layout.alignment: Qt.AlignVCenter
                horizontalAlignment: Text.AlignLeft
                text: "Station workers"
                hoverEnabled: true
                Tip {
                    visible: parent.hovered
                    text: "(Optional) Enter a description of the occupants"
                }
            }

            NumInput {
                id: nOccupants
                objectName: rect.objectName + ".count"
                isInt: true
                w: Cols.countW
                Layout.preferredWidth: Cols.countW
                Layout.alignment: Qt.AlignVCenter
                min: 1
                val: 1
                accessibleName: "Number of occupants"
                tipText: "Enter a number of occupants for this group"
            }

            NumInput {
                id: hours
                objectName: rect.objectName + ".hours"
                w: Cols.hoursW
                Layout.preferredWidth: Cols.hoursW
                Layout.alignment: Qt.AlignVCenter
                val: 2000
                accessibleName: "Exposed hours per occupant per year"
                tipText: "Enter a positive number representing exposed hours per occupant, per year, for each occupant in the group"
            }

            Text {
                id: positionText
                text: rect.positionSummary
                color: Globals.color_text_secondary
                font.pixelSize: Globals.labelFontSize
                elide: Text.ElideRight
                Layout.preferredWidth: Cols.positionW
                Layout.maximumWidth: Cols.positionW
                Layout.alignment: Qt.AlignVCenter
            }

            // Keep the action column aligned when deletion is disabled.
            Item {
                Layout.preferredWidth: Cols.deleteW
                Layout.preferredHeight: deleteBtn.implicitHeight
                Layout.alignment: Qt.AlignVCenter

                IconButton {
                    id: deleteBtn
                    anchors.centerIn: parent
                    img: 'trash-solid'
                    enabled: rect.canDelete
                    opacity: rect.canDelete ? 1.0 : 0.35
                    tooltip: rect.canDelete ? "Remove occupant group"
                                            : "An analysis needs at least one occupant group"
                    bgColor: Globals.color_danger_soft
                    onClicked: function() { removeOccupantGroup(rect.index); }
                }
            }
        }

        // Position details, opened per group.
        ColumnLayout {
            id: detail
            visible: rect.expanded
            Layout.leftMargin: Cols.expandW + Cols.spacing
            Layout.bottomMargin: 4
            spacing: 6

            RowLayout {
                spacing: 6
                Text {
                    text: "Units"
                    color: Globals.color_primary
                    font.pixelSize: Globals.labelFontSize
                    Layout.preferredWidth: 78
                }
                DenseComboBox {
                    id: unitsCombo
                    model: app_form.occupant_unit_names
                    currentIndex: 0
                    Layout.preferredWidth: 105
                    Layout.maximumWidth: 105
                }
                Text {
                    text: "applies to all three axes"
                    color: Globals.color_text_muted
                    font.italic: true
                    font.pixelSize: Globals.labelFontSize
                    Layout.leftMargin: 4
                }
            }

            Item { Layout.preferredHeight: 2 }

            AxisRow {
                id: xAxis
                axisLabel: "X (length)"
                distribution: Cols.UNIFORM
                valueA: 1
                valueB: 20
                onEdited: rect.handleDataChanged()
            }
            AxisRow {
                id: yAxis
                axisLabel: "Y (height)"
                distribution: Cols.CONSTANT
                valueA: 0
                valueB: 0
                onEdited: rect.handleDataChanged()
            }
            AxisRow {
                id: zAxis
                axisLabel: "Z (width)"
                distribution: Cols.UNIFORM
                valueA: 1
                valueB: 12
                onEdited: rect.handleDataChanged()
            }
        }
    }
}
