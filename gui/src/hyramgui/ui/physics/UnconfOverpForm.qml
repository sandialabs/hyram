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
    property alias alertRef: alert;

    function refreshForm()
    {
        let autoLimits = autoPlotLimits.checked();
        overpXLimInput.visible = !autoLimits;
        overpYLimInput.visible = !autoLimits;
        overpZLimInput.visible = !autoLimits;
        impulseXLimInput.visible = !autoLimits;
        impulseYLimInput.visible = !autoLimits;
        impulseZLimInput.visible = !autoLimits;

    }

    Component.onCompleted: refreshForm()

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
            text: "Unconfined Overpressure"
        }

        Rectangle {
            height: 2
            Layout.fillWidth: true
            Layout.leftMargin: 16
            Layout.rightMargin: 4
            color: Globals.color_accent
        }
        Text {
            color: Globals.color_primary
            font.pixelSize: Globals.contentFontSize + 1
            id: formDescrip
            font.italic: true
            Layout.leftMargin: 14
            text: "Calculate unconfined overpressure and impulse behavior for delayed ignition of gaseous hydrogen jets"
        }

        Item {
            id: inputSpacer2
            Layout.preferredHeight: 4
        }

        FlickableForm
        {
            id: paramContainer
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

                    ChoiceParamField {
                        objectName: "overpressureMethod"
                        param: overp_method_c;
                    }

                    ChoiceParamField {
                        objectName: "overpressureMachSpeed"
                        param: mach_speed_c;
                        tipText: "Speed of the flame front. Only applicable for BST method."
                        enabled: overp_method_c.value === "bst"
                        opacity: overp_method_c.value === "bst" ? 1 : fadeVal
                    }

                    FloatParamField {
                        objectName: "overpressureTntFactor"
                        param: tnt_factor_c;
                        tipText: "Only applicable for TNT method"
                        input.Layout.preferredWidth: Globals.defaultSelectorW;
                        input.Layout.maximumWidth: Globals.defaultSelectorW;
                        enabled: overp_method_c.value === "tnt"
                        opacity: overp_method_c.value === "tnt" ? 1 : fadeVal
                    }

                    PhysicsPositionTable {
                        objectName: "overpressurePositions"
                        Layout.topMargin: Globals.spaceXl
                        controller: app_form.overpressure_positions
                        onPositionRemoved: function(index) { app_form.remove_uo_point(index); }
                        onPositionAdded: app_form.add_uo_point()
                    }

                    NumListEntriesParamField {
                        objectName: "overpressureContours"
                        Layout.topMargin: Globals.spaceXl
                        param: uo_overp_contours_c
                        afterText: "kPa"
                        tipText: "Overpressure contours to plot. Add or remove individual levels."
                    }

                    NumListEntriesParamField {
                        objectName: "impulseContours"
                        Layout.topMargin: Globals.spaceXl
                        param: uo_impulse_contours_c
                        afterText: "kPa·s"
                        tipText: "Impulse contours to plot. Add or remove individual levels."
                    }

                    FloatParamField {
                        objectName: "overpressureMassFlow"
                        Layout.topMargin: Globals.spaceXl
                        param: plume_mass_flow_c
                        enabled: app_form.is_unchoked
                        tipText: "Optional unchoked flux mass flow rate"
                    }

                    FloatParamField {
                        objectName: "overpressureLeakDiameter"
                        param: leak_d_c
                        tipText: "Diameter of leaking orifice"
                    }

                    Section {
                        id: section2
                        title: "Plotting"
                        iconSrc: 'chart-simple-solid'
                        w: paramContainer.width - 20

                        BoolParamField {
                            id: autoPlotLimits
                            objectName: "overpressureAutoPlotLimits"
                            label.visible: false
                            Layout.leftMargin: Globals.spaceSm
                            param: uo_auto_limits_c
                        }

                        NumPairParamField {
                            id: overpXLimInput
                            labelText: "Overpressure X limits"
                            param1: uo_overp_xmin_c
                            param2: uo_overp_xmax_c
                            tipText: "Overpressure plot X bounds"
                        }
                        NumPairParamField {
                            id: overpYLimInput
                            labelText: "Overpressure Y limits"
                            param1: uo_overp_ymin_c
                            param2: uo_overp_ymax_c
                            tipText: "Overpressure plot Y bounds"
                        }
                        NumPairParamField {
                            id: overpZLimInput
                            labelText: "Overpressure Z limits"
                            param1: uo_overp_zmin_c
                            param2: uo_overp_zmax_c
                            tipText: "Overpressure plot Z bounds"
                        }

                        NumPairParamField {
                            id: impulseXLimInput
                            labelText: "Impulse X limits"
                            param1: uo_impulse_xmin_c
                            param2: uo_impulse_xmax_c
                            tipText: "Impulse plot X bounds"
                        }
                        NumPairParamField {
                            id: impulseYLimInput
                            labelText: "Impulse Y limits"
                            param1: uo_impulse_ymin_c
                            param2: uo_impulse_ymax_c
                            tipText: "Impulse plot Y bounds"
                        }
                        NumPairParamField {
                            id: impulseZLimInput
                            labelText: "Impulse Z limits"
                            param1: uo_impulse_zmin_c
                            param2: uo_impulse_zmax_c
                            tipText: "Impulse plot Z bounds"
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
                Layout.leftMargin: 20
                Layout.bottomMargin: 8
                btnText: "Analyze"

                onClicked: {
                    forceActiveFocus();
                    app_form.request_analysis("uo");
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
