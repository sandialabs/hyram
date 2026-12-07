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
        let autoLimits = autoPlumePlotLimits.checked();
        xLimInput.visible = !autoLimits;
        yLimInput.visible = !autoLimits;
        moleLimInput.visible = !autoLimits;
    }

    Component.onCompleted:
    {
        refreshForm();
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
            text: "Plume Dispersion"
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
            text: "Calculate characteristics of a plume"
        }

        Item {
            id: inputSpacer2
            Layout.preferredHeight: 4
        }

        FlickableForm
        {
            id: paramContainer
            contentHeight: paramCols.height + 120
            // Follows the sections, which size themselves to their widest row: the form scrolls
            // sideways only when a row really does not fit, and nobody measures one by hand.
            contentW: paramCols.implicitWidth + 20

            // ==========================
            // ==== Parameter Inputs ====
            Item {
                id: paramColContainer
                // Layout.fillHeight: true
                height: paramCols.height

                ColumnLayout {
                    id: paramCols
                    spacing: Globals.spaceSm

                    // Top padding so the first row's unit dropdown isn't clipped by the flickable's top edge
                    Item { Layout.preferredHeight: 8 }

                    FloatParamField {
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

                        StringParamField {
                            param: plume_plot_title_c
                            inputLength: 240
                            tipText: "Optional descriptive title for output plot"
                        }

                        NumListEntriesParamField {
                            objectName: "moleContours"
                            param: mole_contours_c
                            labelText: "Mole fraction contours"
                            tipText: "Optional mole fraction levels to plot. Add or remove individual levels."
                        }

                        BoolParamField {
                            id: autoPlumePlotLimits
                            param: plume_auto_limits_c
                        }
                        NumPairParamField {
                            id: xLimInput
                            labelText: "Plot X limits"
                            param1: plume_xmin_c
                            param2: plume_xmax_c
                            // tipText: "Plot X bounds"
                        }
                        NumPairParamField {
                            id: yLimInput
                            labelText: "Plot Y limits"
                            param1: plume_ymin_c
                            param2: plume_ymax_c
                            // tipText: "Plot Y bounds"
                        }
                        NumPairParamField {
                            id: moleLimInput
                            labelText: "Mole fraction scale limits"
                            param1: plume_mole_min_c
                            param2: plume_mole_max_c
                            tipText: "Plot mole fraction scale bounds. Fractions outside this range will appear as single color."
                        }
                    }

                    // Item {
                    //     Layout.fillHeight: true
                    // }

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
                    app_form.request_analysis("plume");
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
