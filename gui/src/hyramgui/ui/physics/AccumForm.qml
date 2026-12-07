/*
 * Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 */
import QtQuick 2.12
import QtQuick.Layouts
import QtQuick.Controls 2.12
import QtQuick.Dialogs
import QtQuick.Window
import QtQuick.Controls.Material 2.12

import hygu.ui
import hygu.ui.components
import hygu.ui.components.buttons
import hygu.ui.parameters
import hygu.ui.pages
import "../components"
import "../parameters"
import hyram.classes

FormPage {
    property int labelW: 225;

    Connections {
        target: app_form

        function onAlertChanged(genMsg, genLevel) {
            updateAlerts();
        }
    }

    function updateAlerts() {
        alert.level = 1;
        alert.msg = "";
        // Get shared-state and phys ValidationResponses separately
        var resp = app_form.check_valid_shared_state();
        alert.level = parseInt(resp[0]);
        alert.msg = "" + resp[1];

        if (alert.level === 1)
        {
            resp = app_form.check_valid_accum();
            alert.level = parseInt(resp[0]);
            alert.msg = "" + resp[1];
        }
    }

    ColumnLayout {
        width: parent.width
        anchors.fill: parent

        // Form header
        Text {
            color: Globals.color_primary
            font.pixelSize: Globals.header1FontSize
            id: formHeader
            font.weight: 600
            Layout.leftMargin: 14
            text: "Accumulation"
        }

        Rectangle {
            height: 2
            Layout.fillWidth: true
            Layout.leftMargin: 16
            Layout.rightMargin: 4
            color: Globals.color_accent
        }
        RowLayout {
            Layout.leftMargin: 14

            Text {
                color: Globals.color_primary
                font.pixelSize: Globals.contentFontSize + 1
                id: formDescrip
                font.italic: true
                text: "Calculate overpressure and layering (accumulation) behavior for gaseous hydrogen in an enclosure"
            }

            HelpPopup {
                id: infoPopup
                objectName: "accumulationHelp"
                h: infoCol.height + 30
                tipText: "View illustration of indoor release geometry"

                ColumnLayout {
                    id: infoCol
                    parent: infoPopup.contentRef
                    width: parent.width - 20
                    spacing: 20
                    SimImage {
                        filename: appDir + "ui/resources/geometry_of_indoor_release.png";
                        source: appDir + "ui/resources/geometry_of_indoor_release.png";
                        height: 400
                        sourceSize.height: height
                    }

                    Text {
                        id: accumulationHelpText
                        objectName: "accumulationHelpText"
                        color: Globals.color_primary
                        textFormat: Text.RichText
                        onLinkActivated: function(link) { Qt.openUrlExternally(link); }
                        text: "Enclosure parameters for accumulation analysis. See the <a href='%1' style='color: %2'>HyRAM+ Technical Reference Manual</a> for more information."
                            .arg(app_form.accumulation_documentation_url).arg(Globals.color_accent)
                        Layout.preferredWidth: 700
                        font.italic: true
                        font.pixelSize: Globals.fontSizeMd
                        wrapMode: Text.WordWrap

                        HoverHandler { id: accumulationLinkHover }

                        Tip {
                            objectName: "accumulationLinkTip"
                            // Popup edge flipping uses the whole paragraph as its anchor.
                            x: Math.min(accumulationLinkHover.point.position.x + Globals.spaceSm,
                                        (accumulationHelpText.Window.window?.width ?? accumulationHelpText.width)
                                        - width - Globals.spaceSm
                                        - accumulationHelpText.mapToItem(null, 0, 0).x)
                            y: accumulationLinkHover.point.position.y + Globals.spaceMd
                            margins: Globals.spaceSm
                            visible: accumulationHelpText.hoveredLink !== ""
                            text: accumulationHelpText.hoveredLink
                        }
                    }
                }
            }

        }
        Item {
            id: inputSpacer2
            Layout.preferredHeight: 4
        }

        FlickableForm
        {
            id: paramContainer
            objectName: "accumParamContainer"
            contentHeight: paramCols.height + 20 + 120
            // Follows the sections, which size themselves to their widest row: the form scrolls
            // sideways only when a row really does not fit, and nobody measures one by hand.
            contentW: paramCols.implicitWidth + 20

            // ==========================
            // ==== Parameter Inputs ====
            Item {
                id: paramColContainer
                Layout.fillHeight: true
                height: paramCols.height

                ColumnLayout {
                    id: paramCols
                    spacing: Globals.spaceSm

                    GridLayout {
                        id: releaseRow
                        columns: 3
                        rows: 2
                        flow: GridLayout.TopToBottom
                        Layout.preferredWidth: 700
                        Layout.preferredHeight: 60
                        Layout.bottomMargin: Globals.spaceSm

                        Text {
                            color: Globals.color_primary
                            text: "Release type"
                            font.pixelSize: Globals.labelFontSize
                            topPadding: 6
                            Layout.topMargin: 0
                            Layout.preferredHeight: 30
                            Layout.preferredWidth: labelW
                            Layout.alignment: Qt.AlignVCenter
                        }
                        Item {}

                        RadioButton {
                            id: isBlowdown
                            checked: is_blowdown_c.value === true
                            text: "Blowdown"
                            font.pixelSize: Globals.labelFontSize
                            Layout.maximumHeight: 30
                            Layout.alignment: Qt.AlignLeft
                            onClicked: { is_blowdown_c.value = true; }
                        }

                        RadioButton {
                            checked: is_blowdown_c.value === false
                            text: "Steady"
                            font.pixelSize: Globals.labelFontSize
                            Layout.maximumHeight: 30
                            Layout.alignment: Qt.AlignLeft
                            onClicked: { is_blowdown_c.value = false; }
                        }

                        Item {
                            Layout.fillWidth: true
                            Layout.preferredHeight: 30
                        }
                        Item {
                            Layout.fillWidth: true
                            Layout.preferredHeight: 30
                        }
                    }

                    FloatParamField {
                        param: leak_d_c
                        label.Layout.preferredWidth: labelW
                    }

                    FloatParamField {
                        param: rel_h_c
                        label.Layout.preferredWidth: labelW
                    }

                    FloatParamField {
                        param: enclosure_h_c
                        label.Layout.preferredWidth: labelW
                    }

                    FloatParamField {
                        param: floor_ceil_a_c
                        label.Layout.preferredWidth: labelW
                    }

                    FloatParamField {
                        param: rel_wall_dist_c
                        label.Layout.preferredWidth: labelW
                    }

                    FloatParamField {
                        param: ceil_xarea_c
                        label.Layout.preferredWidth: labelW
                    }

                    FloatParamField {
                        param: ceil_h_c
                        label.Layout.preferredWidth: labelW
                    }

                    FloatParamField {
                        param: floor_xarea_c
                        label.Layout.preferredWidth: labelW
                    }

                    FloatParamField {
                        param: floor_h_c
                        label.Layout.preferredWidth: labelW
                    }

                    FloatParamField {
                        param: tank_v_c
                        enabled: is_blowdown_c.value
                        opacity: is_blowdown_c.value ? 1 : fadeVal
                        label.Layout.preferredWidth: labelW
                    }

                    FloatParamField {
                        param: vent_flow_c
                        label.Layout.preferredWidth: labelW
                        extraText.text: "m<sup>3</sup>/s"
                    }

                    Section {
                        id: outputOptsSection
                        level: 2
                        title: "Output Options"
                        w: paramContainer.width - 20

                        NumListEntriesParamField {
                            objectName: "accumOutputTimes"
                            param: out_ts_c
                            labelWidth: labelW
                            labelText: "Output pressure times"
                            afterText: "s"
                            maxVisibleRows: 8
                            tipText: "Times at which to report output pressure. Add or remove individual times."
                        }

                        FloatParamField {
                            Layout.topMargin: Globals.spaceSm
                            param: t_max_c
                            label.Layout.preferredWidth: labelW
                        }

                        BoolParamField {
                            id: doPresLinesInput
                            objectName: "accumPressureLinesEnabled"
                            param: do_p_lines_c
                            Layout.topMargin: Globals.spaceXl
                            label.Layout.preferredWidth: labelW
                        }
                        NumListEntriesParamField {
                            param: line_ps_c
                            id: linePsInput
                            objectName: "accumPressureLines"
                            labelWidth: labelW
                            enabled: do_p_lines_c.value
                            opacity: enabled ? 1 : fadeVal
                            labelText: "Pressures to mark"
                            afterText: "kPa"
                            tipText: "Horizontal pressure levels to mark. Add or remove individual levels."
                        }

                        BoolParamField {
                            id: doPresTimesInput
                            objectName: "accumIntersectionsEnabled"
                            param: do_p_ts_c
                            Layout.topMargin: Globals.spaceXl
                            label.Layout.preferredWidth: labelW
                        }
                        NumListEntriesParamField {
                            id: pairTsInput
                            param: pair_ts_c
                            objectName: "accumIntersectionTimes"
                            labelWidth: labelW
                            enabled: do_p_ts_c.value
                            opacity: enabled ? 1 : fadeVal
                            labelText: "Intersection times"
                            afterText: "s"
                            tipText: "Times for marked pressure/time intersections. Keep one time for each pressure below."
                        }
                        NumListEntriesParamField {
                            param: pair_ps_c
                            id: pairPsInput
                            objectName: "accumIntersectionPressures"
                            labelWidth: labelW
                            enabled: do_p_ts_c.value
                            opacity: enabled ? 1 : fadeVal
                            Layout.topMargin: Globals.spaceLg
                            labelText: "Intersection pressures"
                            afterText: "kPa"
                            tipText: "Pressures for marked pressure/time intersections. Keep one pressure for each time above."
                        }

                    }
                    Item {
                        Layout.fillHeight: true
                    }

                }
            }
        }

        Rectangle {
            height: 1
            Layout.fillWidth: true
            Layout.leftMargin: 16
            Layout.rightMargin: 4
            color: Globals.color_accent
        }

        RowLayout {

            // =========================
            // ==== Analysis Button ====
            PrimaryButton {
                id: submitBtn
                Layout.preferredWidth: 110
                Layout.alignment: Qt.AlignCenter
                Layout.leftMargin: 40
                Layout.bottomMargin: 8
                btnText: "Analyze"

                onClicked: {
                    forceActiveFocus();
                    app_form.request_analysis("accum");
                }
            }

            AlertPill {
                id: alert;
                Layout.bottomMargin: 5
                Layout.preferredWidth: 640
            }
        }
    }
}
