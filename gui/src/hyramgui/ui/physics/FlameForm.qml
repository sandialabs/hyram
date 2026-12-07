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
        heatXLimInput.visible = !autoLimits;
        heatYLimInput.visible = !autoLimits;
        heatZLimInput.visible = !autoLimits;
        tempXLimInput.visible = !autoLimits;
        tempYLimInput.visible = !autoLimits;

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
            text: "Jet Flame"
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
            text: "Calculate behavior of a jet flame including flame temperature, direction, and heat flux"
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

                    // Top padding so the first row isn't clipped by the flickable's top edge
                    Item { Layout.preferredHeight: 8 }

                    PhysicsPositionTable {
                        objectName: "flamePositions"
                        controller: app_form.flame_positions
                        onPositionRemoved: function(index) { app_form.remove_jet_flame_point(index); }
                        onPositionAdded: app_form.add_jet_flame_point()
                    }

                    FloatParamField {
                        Layout.topMargin: Globals.spaceXl
                        param: plume_mass_flow_c
                        // Only relevant for unchoked flow; hidden otherwise (matches result pages)
                        visible: app_form.is_unchoked
                        enabled: app_form.is_unchoked
                        tipText: "Optional mass flow rate of fuel out of orifice (unchoked)"
                    }

                    FloatParamField {
                        param: leak_d_c
                        tipText: "Diameter of leaking orifice"
                    }

                    Section {
                        id: section2
                        title: "Plotting"
                        iconSrc: 'chart-simple-solid'
                        w: paramContainer.width - 20

                        NumListEntriesParamField {
                            objectName: "flameContours"
                            param: flame_contours_c
                            labelText: "Heat flux contours"
                            afterText: "kW/m²"
                            tipText: "Heat flux levels to mark on plot. Add or remove individual levels."
                        }

                        BoolParamField {
                            id: autoPlotLimits
                            param: flame_auto_limits_c
                            label.visible: false
                            Layout.leftMargin: Globals.spaceSm
                            Layout.topMargin: Globals.spaceSm
                        }
                        NumPairParamField {
                            id: heatXLimInput
                            labelText: "Heat flux plot X limits"
                            param1: heat_xmin_c
                            param2: heat_xmax_c
                        }
                        NumPairParamField {
                            id: heatYLimInput
                            labelText: "Heat flux plot Y limits"
                            param1: heat_ymin_c
                            param2: heat_ymax_c
                        }
                        NumPairParamField {
                            id: heatZLimInput
                            labelText: "Heat flux plot Z limits"
                            param1: heat_zmin_c
                            param2: heat_zmax_c
                        }

                        NumPairParamField {
                            id: tempXLimInput
                            labelText: "Temperature plot X limits"
                            param1: temp_xmin_c
                            param2: temp_xmax_c
                        }
                        NumPairParamField {
                            id: tempYLimInput
                            labelText: "Temperature plot Y limits"
                            param1: temp_ymin_c
                            param2: temp_ymax_c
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
                    app_form.request_analysis("flame");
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
