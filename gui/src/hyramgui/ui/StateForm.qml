/* Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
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
import "parameters"
import "components"
import hyram.classes

FormPage {
    property alias alertRef: alert;

    function updateConcTotal()
    {
        let totalConc = (conc_h2_c.value +
                         conc_ch4_c.value +
                         conc_pro_c.value +
                         conc_n2_c.value +
                         conc_co2_c.value +
                         conc_eth_c.value +
                         conc_nbu_c.value +
                         conc_isb_c.value +
                         conc_npe_c.value +
                         conc_isp_c.value +
                         conc_nhx_c.value);
        totalConc = Math.round((totalConc + Number.EPSILON) * 1000) / 1000;
        totalConcDisp.text = totalConc;
    }

    function refreshForm()
    {
        updateConcTotal();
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
            text: "Welcome to HyRAM+"
        }

        Rectangle {
            height: 2
            Layout.fillWidth: true
            Layout.leftMargin: 16
            Layout.rightMargin: 4
            color: Globals.color_accent
        }
        Text {
            id: formDescrip
            color: Globals.color_primary
            text: "Describe fuel and system state, then select an analysis form using the side-menu."
            font.pixelSize: Globals.contentFontSize + 2
            Layout.leftMargin: 14
            Layout.bottomMargin: 0
        }

        FlickableForm
        {
            id: paramContainer
            contentHeight: paramCols.height + 20 + 120
            // The form scrolls sideways rather than cutting a section off: its sections size
            // themselves to their widest row, so this follows them instead of being measured.
            // The 20 is the margin the sections are already inset by (`width - 20` below), so
            // a form whose rows fit asks for exactly its viewport and shows no scrollbar.
            contentW: paramCols.implicitWidth + 20

            // ==========================
            // ==== Parameter Inputs ====
            Item {
                id: paramColContainer
                Layout.fillHeight: true
                Layout.fillWidth: true
                height: paramCols.height

                ColumnLayout {
                    id: paramCols
                    // spacing: 0

                    Section {
                        id: fuelSection
                        title: "Fuel Specification"
                        iconSrc: 'chart-pie-solid'
                        w: paramContainer.width - 20

                        Text {
                            color: Globals.color_primary
                            font.italic: true
                            font.pixelSize: Globals.contentFontSize + 1
                            text: "Specify single fuel or fuel blend by adjusting concentrations"
                            Layout.topMargin: 0
                            Layout.bottomMargin: 5
                            Layout.leftMargin: 10
                        }

                        ChoiceParamField {
                            objectName: "fuelMixField"
                            selector.objectName: "fuelMixSelector"
                            param: fuel_mix_c
                            tipText: "Select a preset fuel mixture"
                            label.horizontalAlignment: Text.AlignLeft
                            Layout.leftMargin: 10

                            selector.onActivated: {
                                app_form.set_fuel_mix(selector.currentIndex);
                            }
                        }
                        Item {
                            height: 2
                        }

                        RowLayout {
                            id: concRow

                            ColumnLayout {
                                id: concInputs
                                spacing: 0

                                FuelConcentrationField {
                                    objectName: "fuelHydrogenField"
                                    valueInputRef.objectName: "fuelHydrogenInput"
                                    param: conc_h2_c
                                    formula: "H<sub>2</sub>"
                                    doShade: true
                                }
                                FuelConcentrationField {
                                    objectName: "fuelMethaneField"
                                    valueInputRef.objectName: "fuelMethaneInput"
                                    param: conc_ch4_c
                                    formula: "CH<sub>4</sub>"
                                }
                                FuelConcentrationField {
                                    objectName: "fuelPropaneField"
                                    valueInputRef.objectName: "fuelPropaneInput"
                                    param: conc_pro_c
                                    formula: "C<sub>3</sub>H<sub>8</sub>"
                                    doShade: true
                                }
                                FuelConcentrationField {
                                    objectName: "fuelNitrogenField"
                                    param: conc_n2_c
                                    formula: "N<sub>2</sub>"
                                }
                                FuelConcentrationField {
                                    objectName: "fuelCarbonDioxideField"
                                    param: conc_co2_c
                                    formula: "CO<sub>2</sub>"
                                    doShade: true
                                }
                                FuelConcentrationField {
                                    objectName: "fuelEthaneField"
                                    param: conc_eth_c
                                    formula: "C<sub>2</sub>H<sub>6</sub>"
                                }
                                FuelConcentrationField {
                                    objectName: "fuelButaneField"
                                    param: conc_nbu_c
                                    formula: "N-C<sub>4</sub>H<sub>10</sub>"
                                    doShade: true
                                }
                                FuelConcentrationField {
                                    objectName: "fuelIsobutaneField"
                                    param: conc_isb_c
                                    formula: "HC(CH<sub>3</sub>)<sub>3</sub>"
                                }
                                FuelConcentrationField {
                                    objectName: "fuelPentaneField"
                                    param: conc_npe_c
                                    formula: "N-C<sub>5</sub>H<sub>12</sub>"
                                    doShade: true
                                }
                                FuelConcentrationField {
                                    objectName: "fuelIsopentaneField"
                                    param: conc_isp_c
                                    formula: "CH(CH<sub>3</sub>)<sub>2</sub>(C<sub>2</sub>H<sub>5</sub>)"
                                }
                                FuelConcentrationField {
                                    objectName: "fuelHexaneField"
                                    param: conc_nhx_c
                                    formula: "N-C<sub>6</sub>H<sub>14</sub>"
                                    doShade: true
                                }

                            }
                            ColumnLayout {
                                Layout.fillWidth: true
                                Text {
                                    color: Globals.color_primary
                                    text: "Concentration Total"
                                    font.italic: true
                                    font.pixelSize: Globals.labelFontSize + 1
                                    horizontalAlignment: Text.AlignHCenter
                                    verticalAlignment: Text.AlignVCenter
                                    Layout.leftMargin: 40
                                }
                                RowLayout {
                                    Layout.leftMargin: 40
                                    Layout.alignment: Qt.AlignVCenter | Qt.AlignHCenter
                                    Text {
                                        id: totalConcDisp
                                        color: Globals.color_primary
                                        text: "100"
                                        font.italic: true
                                        font.pixelSize: Globals.labelFontSize + 1
                                        horizontalAlignment: Text.AlignHCenter
                                    }
                                    Text {
                                        color: Globals.color_primary
                                        text: "%"
                                        font.bold: true
                                    }
                                }
                            }
                        }
                        Text {
                            color: Globals.color_primary
                            text:  ("Note: blends capabilities have not been validated due to limited availability of blends data.\n" +
                                    "Analysis of blends may fail to solve or require additional time (>10 min).")
                            font.pixelSize: Globals.contentFontSize
                            font.italic: true
                            Layout.topMargin: 8
                        }
                    }

                    Section {
                        id: sectionInputs
                        title: "Common Inputs"
                        iconSrc: 'gauge-solid'
                        w: paramContainer.width - 20

                        RowLayout {
                            spacing: 5
                            ChoiceParamField {
                                objectName: "releasePhaseField"
                                selector.objectName: "releasePhaseSelector"
                                param: rel_phase_c
                                label.horizontalAlignment: Text.AlignLeft
                                tipText: "Phase of release fluid"
                            }

                            HelpPopup {
                                id: phasePopup
                                h: phaseCol.height + 30
                                tipText: "Click to view descriptions of fluid phases"

                                Column {
                                    id: phaseCol
                                    parent: phasePopup.contentRef
                                    width: 680
                                    spacing: 8

                                    SectionHeader {
                                        level: 3
                                        title: "Fluid Phases"
                                    }
                                    BodyText {
                                        rich: true
                                        w: parent.width
                                        text: ("<b>Fluid</b>: state specified using temperature and pressure")
                                    }
                                    BodyText {
                                        rich: true
                                        w: parent.width
                                        text: ("<b>Saturated Vapor</b>: state specified with pressure, fuel is at its boiling
                                        point and 100% vapor (i.e., vapor above liquid)")
                                    }
                                    BodyText {
                                        rich: true
                                        w: parent.width
                                        text: ("<b>Saturated Liquid</b>: state specified with pressure, fuel is at its boiling
                                        point and 100% liquid (i.e., liquid below vapor)")
                                    }
                                }
                            }
                        }

                        RowLayout {
                            spacing: 5
                            ChoiceParamField {
                                objectName: "nozzleModelField"
                                param: nozzle_c
                                label.horizontalAlignment: Text.AlignLeft
                                tipText: "Model for calculating diameter, velocity, and thermodynamic state after complex shock structure of an under-expanded jet"
                            }

                            HelpPopup {
                                id: nozzlePopup
                                objectName: "notionalNozzleHelp"
                                h: nozzleCol.height + 30
                                tipText: "Click to view descriptions of notional nozzle models"

                                Column {
                                    id: nozzleCol
                                    parent: nozzlePopup.contentRef
                                    width: 680
                                    spacing: 8

                                    SectionHeader {
                                        level: 3
                                        title: "Notional nozzle models"
                                    }
                                    BodyText {
                                        id: notionalNozzleHelpText
                                        objectName: "notionalNozzleHelpText"
                                        rich: true
                                        w: parent.width
                                        onLinkActivated: function(link) { Qt.openUrlExternally(link); }
                                        text: ("Used to calculate effective diameter, velocity, and thermodynamic state
                                         (e.g., temperature, pressure, density) for an atmospheric pressure jet behaving like
                                         an under-expanded jet. See the <a href='%1' style='color: %2'>HyRAM+ Technical Reference Manual</a> for
                                         more information.").arg(app_form.notional_nozzle_documentation_url).arg(Globals.color_accent)

                                        HoverHandler { id: nozzleLinkHover }

                                        Tip {
                                            objectName: "notionalNozzleLinkTip"
                                            // Popup edge flipping uses the whole paragraph as its anchor.
                                            x: Math.min(nozzleLinkHover.point.position.x + Globals.spaceSm,
                                                        (notionalNozzleHelpText.Window.window?.width ?? notionalNozzleHelpText.width)
                                                        - width - Globals.spaceSm
                                                        - notionalNozzleHelpText.mapToItem(null, 0, 0).x)
                                            y: nozzleLinkHover.point.position.y + Globals.spaceMd
                                            margins: Globals.spaceSm
                                            visible: notionalNozzleHelpText.hoveredLink !== ""
                                            text: notionalNozzleHelpText.hoveredLink
                                        }
                                    }
                                    BodyText {
                                        rich: true
                                        w: parent.width
                                        text: ("<b>Yüceil/Ötügen</b>: conserves mass, momentum, and energy")
                                    }
                                    BodyText {
                                        rich: true
                                        w: parent.width
                                        text: ("<b>Birch</b>: conserves mass and momentum, notional nozzle gas is at ambient
                                         pressure and has same temperature as fuel upstream of orifice")
                                    }
                                    BodyText {
                                        rich: true
                                        w: parent.width
                                        text: ("<b>Birch2</b>: conserves mass, gas is at ambient pressure and has same
                                         temperature as fuel upstream of orifice, and velocity is the speed of sound")
                                    }
                                    BodyText {
                                        rich: true
                                        w: parent.width
                                        text: ("<b>Ewan/Moodie</b>: conserves mass, gas is at ambient pressure and has same
                                         temperature as fuel at orifice, and velocity is the speed of sound")
                                    }
                                    BodyText {
                                        rich: true
                                        w: parent.width
                                        text: ("<b>Molkov</b>: conserves mass and energy, and velocity is the speed of sound for
                                        the expanded conditions")
                                    }

                                }
                            }
                        }

                        FloatParamField {
                            objectName: "releaseTemperatureField"
                            input.objectName: "releaseTemperatureInput"
                            param: rel_t_c
                            tipText: "Release temperature of fluid"
                            label.horizontalAlignment: Text.AlignLeft
                            enabled: rel_phase_c ? rel_phase_c.value === 'fluid' : false
                            opacity: (rel_phase_c && rel_phase_c.value === 'fluid') ? 1 : fadeVal
                        }
                        RowLayout {
                            spacing: Globals.spaceSm

                            FloatParamField {
                                objectName: "releasePressureField"
                                input.objectName: "releasePressureInput"
                                param: rel_p_c
                                tipText: "Release pressure"
                                label.horizontalAlignment: Text.AlignLeft
                                extraText.visible: false
                            }

                            Row {
                                objectName: "releasePressureTypeField"
                                Layout.alignment: Qt.AlignVCenter
                                spacing: Globals.spaceXxs

                                ButtonGroup { id: pressureReferenceGroup }

                                Repeater {
                                    model: ["Absolute", "Gauge"]
                                    Button {
                                        id: referenceButton
                                        required property int index
                                        required property string modelData
                                        objectName: index === 0 ? "absolutePressureButton" : "gaugePressureButton"
                                        text: modelData
                                        checkable: true
                                        ButtonGroup.group: pressureReferenceGroup
                                        checked: index === 0 ? rel_p_abs_c.value : !rel_p_abs_c.value
                                        onClicked: rel_p_abs_c.value = index === 0
                                        width: 96
                                        height: Globals.inputFieldHeight
                                        topInset: 0
                                        bottomInset: 0
                                        hoverEnabled: true
                                        Accessible.name: "Tank fluid pressure: " + text
                                        Accessible.description: referenceTip.text

                                        background: Rectangle {
                                            radius: Globals.spaceXs
                                            color: referenceButton.checked ? Globals.color_accent : Globals.color_surface_alt
                                            border.color: referenceButton.checked || referenceButton.visualFocus
                                                          ? Globals.color_accent : Globals.color_divider
                                            border.width: referenceButton.visualFocus ? 2 : 1
                                        }
                                        contentItem: Text {
                                            text: referenceButton.text
                                            color: referenceButton.checked ? Globals.color_on_accent : Globals.color_primary
                                            font.pixelSize: Globals.labelFontSize
                                            font.bold: referenceButton.checked
                                            horizontalAlignment: Text.AlignHCenter
                                            verticalAlignment: Text.AlignVCenter
                                        }
                                        Tip {
                                            id: referenceTip
                                            visible: referenceButton.hovered
                                            text: "Absolute pressure is measured from vacuum. Gauge pressure is relative to the ambient pressure below."
                                        }
                                    }
                                }
                            }
                        }
                        FloatParamField {
                            objectName: "ambientTemperatureField"
                            input.objectName: "ambientTemperatureInput"
                            param: amb_t_c
                            tipText: "Ambient temperature"
                            label.horizontalAlignment: Text.AlignLeft
                        }
                        FloatParamField {
                            objectName: "ambientPressureField"
                            input.objectName: "ambientPressureInput"
                            param: amb_p_c
                            tipText: "Ambient pressure"
                            label.horizontalAlignment: Text.AlignLeft
                        }
                        FloatParamField {
                            param: rel_angle_c
                            tipText: ("Angle between centerline of jet near leak and the x-axis (horizontal).\n" +
                                "Centerline of jet is always on x-y plane.")
                        }

                        FloatParamField {
                            param: discharge_c
                            tipText: "Discharge coefficient"
                            label.horizontalAlignment: Text.AlignLeft
                        }
                        FloatParamField {
                            param: humidity_c
                            tipText: "Relative humidity"
                            label.horizontalAlignment: Text.AlignLeft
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

        AlertPill {
            id: alert;
            Layout.bottomMargin: 5
            Layout.preferredWidth: 640
        }

    }
}
