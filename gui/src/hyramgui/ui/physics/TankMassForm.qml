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

    function refreshForm()
    {
    }

    function calculate()
    {
        var missing = 0;
        var saturated = rel_phase_c.value !== 'fluid';
        var pNull = etk_p_c.is_null;
        var mNull = etk_m_c.is_null;
        var vNull = etk_v_c.is_null;

        if (etk_t_c.is_null)
        {
            missing += 1;
        }
        if (pNull)
        {
            missing += 1;
        }
        if (vNull)
        {
            missing += 1;
        }
        if (mNull)
        {
            missing += 1;
        }

        alert.level = 1;
        alert.msg = "";

        if (missing === 0 || !saturated && missing > 1)
        {
            alert.level = 2;
            alert.msg = "Provide exactly three of temperature, pressure, volume, and mass";
        }
        else if (saturated && (pNull && vNull) || (pNull && mNull) || (mNull && vNull))
        {
            alert.level = 2;
            alert.msg = "Saturated fluid requires two of pressure, volume, and mass";
        }
        else
        {
            var msg = app_form.calc_tank_mass();
            if (msg !== "")
            {
                alert.level = 2;
                alert.msg = msg;
            }
        }
    }

    Component.onCompleted:
    {
        refreshForm();
    }


    ColumnLayout {
        width: parent.width

        // Form header
        Text {
            color: Globals.color_primary
            font.pixelSize: Globals.header1FontSize
            id: formHeader
            font.weight: 600
            Layout.leftMargin: 14
            text: "Tank Mass Calculations"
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
            text: "Calculate tank temperature, pressure, volume, or mass from parameters and shared fuel state"
        }

        Item {
            id: inputSpacer2
            Layout.preferredHeight: 4
        }

        FlickableForm {
            contentHeight: paramCols.height + 20 + 120

            // ==========================
            // ==== Parameter Inputs ====
            Item {
                id: paramColContainer
                Layout.fillHeight: true
                height: paramCols.height

                ColumnLayout {
                    id: paramCols

                    RowLayout {
                        spacing: 5
                        ChoiceParamField {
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

                    FloatParamField {
                        nullable: true
                        param: etk_t_c
                        input.tooltip.text: "Enter a value. Leave blank to calculate this value."
                        opacity: {
                            if (rel_phase_c.value === 'fluid')
                            {
                                if (!etk_t_c.is_null) input.text = etk_t_c.value;
                                return 1;
                            }
                            else
                            {
                                input.text = "";
                                return 0.3;
                            }
                        }
                    }
                    FloatParamField {
                        nullable: true
                        param: etk_p_c
                        input.tooltip.text: "Enter a positive value. Leave blank to calculate this value."
                    }
                    FloatParamField {
                        nullable: true
                        param: etk_v_c
                        input.tooltip.text: "Enter a positive value. Leave blank to calculate this value."
                    }
                    FloatParamField {
                        nullable: true
                        param: etk_m_c
                        input.tooltip.text: "Enter a positive value. Leave blank to calculate this value."
                    }

                    PrimaryButton {
                        Layout.preferredWidth: Globals.defaultInputW
                        Layout.leftMargin: 150
                        Layout.bottomMargin: 8
                        accent: Material.color(Material.BlueGrey)
                        btnText: "Calculate"

                        onClicked: {
                            forceActiveFocus();
                            calculate();
                        }
                    }

                    AlertPill {id: alert; }

                    Item {Layout.fillHeight: true; }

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

    }
}
