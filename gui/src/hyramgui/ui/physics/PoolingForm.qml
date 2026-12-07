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
        // Add any dynamic form updates here if needed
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
            text: "Cryogenic Pooling"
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
            text: "Calculate cryogenic liquid pool spreading and vaporization"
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

                    Section {
                        id: section1
                        title: "Pool Parameters"
                        iconSrc: 'droplet-solid'
                        w: paramContainer.width - 20

                        FloatParamField {
                            objectName: "poolMassFlowField"
                            input.objectName: "poolMassFlowInput"
                            param: pool_flow_c
                            tipText: "Mass flow rate of cryogenic liquid"
                        }

                        FloatParamField {
                            objectName: "poolInflowRadiusField"
                            input.objectName: "poolInflowRadiusInput"
                            param: pool_r_inflow_c
                            tipText: "Radius of inflow area"
                        }

                        FloatParamField {
                            objectName: "poolSimulationTimeField"
                            input.objectName: "poolSimulationTimeInput"
                            param: pool_t_sim_c
                            tipText: "Total simulation time"
                        }

                        ChoiceParamField {
                            objectName: "poolModelField"
                            selector.objectName: "poolModelSelector"
                            param: pool_model_c
                            tipText: "Pool spreading model to use"
                        }
                    }

                    Section {
                        id: section2
                        title: "Surface Properties"
                        iconSrc: 'fill-solid'
                        w: paramContainer.width - 20

                        FloatParamField {
                            objectName: "poolConductivityField"
                            param: pool_conductivity_c
                            tipText: "Thermal conductivity of surface material"
                        }

                        FloatParamField {
                            objectName: "poolDiffusivityField"
                            param: pool_diffusivity_c
                            tipText: "Thermal diffusivity of surface material"
                        }

                        FloatParamField {
                            objectName: "poolSurfaceTemperatureField"
                            param: pool_t_init_c
                            tipText: "Initial temperature of surface"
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
                objectName: "poolAnalyzeButton"
                Layout.preferredWidth: 110
                Layout.alignment: Qt.AlignCenter
                Layout.leftMargin: 40
                Layout.bottomMargin: 8
                btnText: "Analyze"

                onClicked: {
                    forceActiveFocus();
                    app_form.request_analysis("pooling");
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
