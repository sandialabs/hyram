/* Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 */

import QtQuick 2.12
import QtQuick.Layouts
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Window
import QtQuick.Controls.Material 2.12

import hygu.ui
import hygu.ui.components
import hygu.ui.components.buttons
import hygu.ui.parameters
import hygu.ui.pages
import "components"
import "parameters"
import hyram.classes

FormPage {
    objectName: "qraFormRoot"  // findChild target for GUI flow tests
    property int componentFieldW: 320;
    // Accommodates the longest dispenser-failure label across platform fonts.
    property int failureLabelW: 270;
    property int occGroupPk: 0;
    property int alertStatus: 1;
    property string alertMsg: "";
    property bool hasAlert: alertStatus !== 1;

    Connections {
        target: app_form

        function onAlertChanged(genMsg, genLevel) {
            updateAlerts();
        }
    }

    // Monitor override parameter changes
    Connections {
        target: override_d01_c
        function onValueChanged() { refreshForm(); }
    }
    Connections {
        target: override_d1_c
        function onValueChanged() { refreshForm(); }
    }
    Connections {
        target: override_1_c
        function onValueChanged() { refreshForm(); }
    }
    Connections {
        target: override_10_c
        function onValueChanged() { refreshForm(); }
    }
    Connections {
        target: override_100_c
        function onValueChanged() { refreshForm(); }
    }

    function updateAlerts() {
        // Get shared-state and QRA ValidationResponses separately
        var resp = app_form.check_valid_shared_state();
        alertStatus = parseInt(resp[0]);
        alertMsg = "" + resp[1];

        // update status/msg for QRA if shared state is valid
        if (!hasAlert)
        {
            resp = app_form.check_valid_qra();
            alertStatus = parseInt(resp[0]);
            alertMsg = "" + resp[1];
        }
    }

    function scrollToSection1()
    {
        paramContainer.contentY = sectionSystemDescrip.y;
    }

    function scrollToSection2()
    {
        paramContainer.contentY = sectionFreqs.y;
    }

    function scrollToSection3()
    {
        paramContainer.contentY = sectionConseqModels.y;
    }

    function refreshForm()
    {
        var diffKeys = app_form.get_diff_keys;
        if (diffKeys.indexOf('occupant_positions') > -1)
        {
            setUiOccupantPositions();
        }
        if (diffKeys.indexOf('ignition_data') > -1)
        {
            setUiIgnitionData();
        }

        // conditionally display either pipe inner diam or pipe outer diam + thickness
        pipeDInput.enabled = pipe_od_c.is_null && pipe_thick_c.is_null;
        pipeDInput.opacity = pipe_od_c.is_null && pipe_thick_c.is_null ? 1 : fadeVal;

        pipeThickInput.enabled = pipe_d_c.is_null;
        pipeThickInput.opacity = pipe_d_c.is_null ? 1 : fadeVal;
        pipeOdInput.enabled = pipe_d_c.is_null;
        pipeOdInput.opacity = pipe_d_c.is_null ? 1 : fadeVal;

        var isUnchoked = app_form.is_unchoked;
        massFlowLeakSelector.enabled = isUnchoked;
        massFlowLeakSelector.opacity = isUnchoked ? 1 : fadeVal;
        massFlowInput.enabled = isUnchoked;
        massFlowInput.opacity = isUnchoked ? 1 : fadeVal;

        updateAlerts();
    }

    //
    // --- OCCUPANT FUNCTIONS ---
    //

    property var occupantPositions: []

    /** Adds an occupant at the model's default position, in the table's units. */
    function addOccupantPosition() {
        app_form.add_occupant_position(occupantHeader.unitsIndex);
        setUiOccupantPositions();
    }

    /** Removes one occupant; the model keeps the last one. */
    function removeOccupantPosition(index) {
        app_form.remove_occupant_position(index);
        setUiOccupantPositions();
    }

    /** Applies the table's unit selection to every row, model-side. */
    function setOccupantUnits(unitsIndex) {
        app_form.set_occupant_position_units(unitsIndex);
        setUiOccupantPositions();
    }

    /** Updates UI display of occupant positions based on model data */
    function setUiOccupantPositions()
    {
        occupantPositions = JSON.parse(app_form.occupant_positions);
        // One selector for the table, so it shows what the rows are actually in.
        if (occupantPositions.length > 0)
        {
            occupantHeader.unitsIndex = occupantPositions[0].units;
        }
    }

    /** Updates backend model data of occupant positions */
    function setModelOccupantPositions()
    {
        var arr = [];
        for (let i = 0; i < occupantRepeater.count; i++)
        {
            arr.push(occupantRepeater.itemAt(i).getData());
        }
        app_form.set_occupant_positions(JSON.stringify(arr));
    }

    //
    // --- IGNITION FUNCTIONS ---
    //
    function addIgnition() {
        if (newIgnitionInput.isNull) return;

        var threshold = parseFloat(newIgnitionInput.value);
        if (!isNaN(threshold))
        {
            app_form.add_ignition(threshold);
        }
    }

    /**
     * Removes selected Ignition and persists to db.
     * @param index
     */
    function removeIgnition(index) {
        if (ignitionRepeater.count <= 1) return;

        app_form.remove_ignition(index)
    }

    // Same shape as occupantPositions: the list the ignition Repeater renders.
    property var ignitionBands: []

    /** Updates UI display of ignition bands based on model data. */
    function setUiIgnitionData()
    {
        ignitionBands = JSON.parse(app_form.ignition_data);
    }

    /**
     * Updates backend model data of single ignition entry.
     */
    function setModelIgnitionData(index)
    {
        var row = ignitionRepeater.itemAt(index);
        if (row !== null)
        {
            app_form.set_ignition_data(index, JSON.stringify(row.getData()));
        }
    }

    Component.onCompleted:
    {
        refreshForm();
        setUiOccupantPositions();
        setUiIgnitionData();
    }

    ColumnLayout {
        width: parent.width;
        anchors.fill: parent  // expand height when window expands

        // Form header
        Text {
            color: Globals.color_primary
            font.pixelSize: Globals.header1FontSize
            id: formHeader
            font.weight: 600
            Layout.leftMargin: 10
            text: "Quantitative Risk Assessment"
        }

        Rectangle {
            height: 2
            Layout.fillWidth: true
            Layout.leftMargin: 10
            Layout.rightMargin: 4
            color: Globals.color_accent
        }
        Text {
            color: Globals.color_primary
            font.pixelSize: Globals.contentFontSize + 1
            id: formDescrip
            font.italic: true
            Layout.leftMargin: 10
            text: ("Estimate system risk for hydrogen and other alternative fuels.
            Includes consequences and fatality risk of jet flames and overpressures for different release sizes, each
            of which can be predicted to occur with different frequencies.")
            wrapMode: Text.WordWrap
            textFormat: Text.RichText
            Layout.preferredWidth: 750
            Layout.maximumWidth: 750
        }

        Item {
            id: inputSpacer2
            Layout.preferredHeight: 4
        }

        FlickableForm
        {
            id: paramContainer
            objectName: "qraParamContainer"  // findChild target for offscreen renders
            contentHeight: paramCols.height + 20
            // Follows the sections, which size themselves to their widest row.
            contentW: paramCols.implicitWidth + 20
            h: 540

            // ==========================
            // ==== Parameter Inputs ====
            Item {
                id: paramColContainer
                Layout.fillHeight: true
                height: paramCols.height

                ColumnLayout {
                    id: paramCols

                    Section {
                        id: sectionSystemDescrip
                        title: "System Description"
                        iconSrc: 'building-user-solid'
                        w: paramContainer.width - 20

                        SectionHeader {level: 2; title: "Components"; }
                        BodyText {
                            italic: true
                            text: "Number of each type of component in system"
                            Layout.bottomMargin: 5
                        }

                        GridLayout {
                            id: paramLayout2
                            columns: 2
                            rows: 7
                            columnSpacing: 8
                            flow: GridLayout.TopToBottom

                            IntParamField {
                                param: n_compressors_c
                                tipText: "Number of compressor/pump components in system"
                                Layout.preferredWidth: componentFieldW
                            }
                            IntParamField {
                                param: n_vessels_c
                                tipText: "Number of vessel components (cylinders, tanks, etc.) in system"
                                Layout.preferredWidth: componentFieldW
                            }
                            IntParamField {
                                param: n_valves_c
                                tipText: "Number of valve components in system"
                                Layout.preferredWidth: componentFieldW
                            }
                            IntParamField {
                                param: n_instruments_c
                                tipText: "Number of instrument components in system"
                                Layout.preferredWidth: componentFieldW
                            }
                            IntParamField {
                                param: n_joints_c
                                tipText: "Number of joints in system"
                                Layout.preferredWidth: componentFieldW
                            }
                            IntParamField {
                                param: n_hoses_c
                                tipText: "Number of hoses in system"
                                Layout.preferredWidth: componentFieldW
                            }
                            IntParamField {
                                param: n_filters_c
                                tipText: "Number of filter components in system"
                                Layout.preferredWidth: componentFieldW
                            }

                            IntParamField {
                                param: n_flanges_c
                                tipText: "Number of flange components in system"
                                Layout.preferredWidth: componentFieldW
                            }
                            IntParamField {
                                param: n_exchangers_c
                                tipText: "Number of heat exchangers in system"
                                Layout.preferredWidth: componentFieldW
                            }
                            IntParamField {
                                param: n_vaporizers_c
                                tipText: "Number of vaporizers components in system"
                                Layout.preferredWidth: componentFieldW
                            }
                            IntParamField {
                                param: n_arms_c
                                tipText: "Number of loading arms in system"
                                Layout.preferredWidth: componentFieldW
                            }
                            IntParamField {
                                param: n_extra1_c
                                tipText: "Additional components of an unspecified type"
                                Layout.preferredWidth: componentFieldW
                            }
                            IntParamField {
                                param: n_extra2_c
                                tipText: "Second set of additional components of an unspecified type"
                                Layout.preferredWidth: componentFieldW
                            }
                        }

                        SectionHeader {level: 3; title: "Interconnecting Piping" }

                        FloatParamField {
                            param: pipe_l_c
                            Layout.preferredWidth: componentFieldW
                        }
                        FloatParamField {
                            nullable: true
                            id: pipeDInput
                            param: pipe_d_c
                            Layout.preferredWidth: componentFieldW
                            input.tooltip.text: "Enter a positive value. Leave blank to calculate inner diameter."
                        }
                        FloatParamField {
                            nullable: true
                            id: pipeOdInput
                            param: pipe_od_c
                            Layout.preferredWidth: componentFieldW
                            input.tooltip.text: "Enter a positive value. Leave blank to enter inner diameter."
                        }
                        FloatParamField {
                            nullable: true
                            id: pipeThickInput
                            param: pipe_thick_c
                            Layout.preferredWidth: componentFieldW
                            input.tooltip.text: "Enter a positive value. Leave blank to enter inner diameter."
                        }

                        Item { Layout.preferredHeight: 5 }

                        Rectangle {
                            Layout.preferredHeight: unchokedInputs.height + 10
                            Layout.preferredWidth: unchokedInputs.width + 10
                            radius: 3
                            border.width: 1
                            border.color: Globals.color_divider
                            color: Globals.formBgColor

                            ColumnLayout {
                                id: unchokedInputs
                                anchors.centerIn: parent
                                width: 400
                                anchors.margins: 10

                                Text {
                                    color: Globals.color_primary
                                    text: "Release mass flow rate (if unchoked):"
                                    font.italic: true
                                    horizontalAlignment: Text.AlignLeft
                                    Layout.alignment: Qt.AlignVCenter
                                    font.pixelSize: Globals.labelFontSize
                                }
                                ChoiceParamField {
                                    id: massFlowLeakSelector
                                    param: mass_flow_leak_c
                                    Layout.preferredWidth: componentFieldW
                                    enabled: app_form.is_unchoked
                                }
                                FloatParamField {
                                    id: massFlowInput
                                    param: mass_flow_c
                                    Layout.preferredWidth: componentFieldW
                                    enabled: app_form.is_unchoked
                                }

                            }
                        }

                        SectionHeader {level: 3; title: "Refueling Demands" }

                        IntParamField {
                            param: n_vehicles_c
                            Layout.preferredWidth: componentFieldW
                            // input.tooltip.text: "Enter a non-negative value"
                        }
                        FloatParamField {
                            param: n_fuelings_c
                            Layout.preferredWidth: componentFieldW
                            showUnitSelector: false
                            // input.tooltip.text: "Enter a non-negative value"
                        }
                        FloatParamField {
                            param: n_vehicle_days_c
                            Layout.preferredWidth: componentFieldW
                            showUnitSelector: false
                            // input.tooltip.text: "Enter a non-negative value"
                        }

                        Item { height: 5}

                        RowLayout
                        {
                            // A ParamLabel, like every other label in this column: it
                            // wraps at the shared label width. A plain Text does not
                            // wrap, so this one ran past its column and printed on top
                            // of the figure beside it.
                            ParamLabel {
                                text: "Number of refuelings per year"
                                Layout.preferredWidth: Globals.paramLabelWidth
                                font.pixelSize: Globals.labelFontSize
                            }

                            Text {
                                id: annualDemandVal
                                color: Globals.color_primary
                                text: (n_vehicles_c && n_fuelings_c && n_vehicle_days_c) ? (n_vehicles_c.value * n_fuelings_c.value * n_vehicle_days_c.value).toLocaleString() : ""
                                font.italic: true
                                font.pixelSize: Globals.labelFontSize
                                horizontalAlignment: Text.AlignHCenter
                                Layout.preferredWidth: 120
                            }

                        }

                        SectionHeader {
                            level: 2
                            id: subSectionFacility
                            title: "Occupants";
                        }
                        LeadText {
                            text: ("Place each occupant, and say how many hours a year they spend there. " +
                             "The leak is at the origin and extends in the " +
                             "+x direction.")
                        }

                        Item {height: 10; }

                        // Occupant positions
                        Rectangle {
                            Layout.preferredWidth: 730
                            // Layout.preferredHeight, not an animated implicitHeight: this
                            // sits in a ColumnLayout, which reads the preferred size to
                            // place what follows, so animating it leaves the layout acting
                            // on a half-grown value and overlapping what comes next.
                            Layout.preferredHeight: occupantColumn.implicitHeight + 14
                            color: Globals.color_surface_alt
                            radius: 3
                            border.width: 1
                            border.color: Globals.color_divider

                            Column {
                                id: occupantColumn
                                x: 8
                                y: 6
                                spacing: 0

                                // States the unit and the row columns once, above them all.
                                OccupantPositionHeader {
                                    id: occupantHeader
                                    onUnitsPicked: setOccupantUnits(occupantHeader.unitsIndex)
                                }

                                // The rows are created into this from the model.
                                Column {
                                    id: occupantContainer
                                    spacing: 2

                                    Repeater {
                                        id: occupantRepeater
                                        objectName: "qraOccupantRepeater"
                                        model: occupantPositions
                                        delegate: OccupantPositionRow {
                                            canDelete: occupantRepeater.count > 1
                                        }
                                    }
                                }
                            }
                        }

                        IconButton {
                            id: newOccupantBtn
                            img: 'plus-solid'
                            tooltip: "Add occupant"
                            onClicked: function() {
                                addOccupantPosition();
                            }
                        }
                        Item {height: 10; }

                        //
                        // --- DATA / PROBABILITIES ---
                        //
                    }
                    Section {
                        id: sectionFreqs
                        title: "Frequencies / Probabilities"
                        iconSrc: 'scroll-solid'
                        w: paramContainer.width - 20

                        SectionHeader {
                            level: 2
                            id: subSectionAnnualLeakFreqs
                            title: "Annual Leak Frequencies";
                        }
                        LeadText {
                            text: "Leak frequency parameters and fault trees for each leak size"
                            Layout.bottomMargin: 5
                        }

                        Rectangle {
                            height: leakSection.implicitHeight
                            implicitHeight: leakSection.implicitHeight
                            Behavior on implicitHeight { NumberAnimation { duration: 100 } }

                            Item {
                                anchors.fill: parent
                                height: leakSection.height
                                anchors.topMargin: 5

                                ColumnLayout {
                                    id: leakSection
                                    spacing: 15

                                    // Component leak frequencies: one value per component x leak size.
                                    // Set a leak size override to disable that column of component inputs.
                                    GridLayout {
                                        id: leakFreqTable
                                        columns: 6
                                        columnSpacing: 12
                                        rowSpacing: 3

                                        // --- header row: component + each leak size (with its fault-tree diagram) ---
                                        Text { text: "Component"; font.bold: true; Layout.preferredWidth: Globals.paramLabelWidth; Layout.alignment: Qt.AlignVCenter }
                                        RowLayout {
                                            spacing: 4
                                            Layout.preferredWidth: Globals.defaultInputW
                                            Text { text: "0.01%"; font.bold: true; Layout.alignment: Qt.AlignVCenter }
                                            DiagramHelp {
                                                objectName: "faultTreeHelp001"
                                                popupWidth: 1500
                                                tipText: "View the 0.01% leak size fault tree"
                                                diagramSource: appDir + "ui/resources/FaultTree_0p01pct.png"
                                            }
                                        }
                                        RowLayout {
                                            spacing: 4
                                            Layout.preferredWidth: Globals.defaultInputW
                                            Text { text: "0.1%"; font.bold: true; Layout.alignment: Qt.AlignVCenter }
                                            DiagramHelp {
                                                objectName: "faultTreeHelp01"
                                                popupWidth: 1500
                                                tipText: "View the 0.1% leak size fault tree"
                                                diagramSource: appDir + "ui/resources/FaultTree_0p1pct.png"
                                            }
                                        }
                                        RowLayout {
                                            spacing: 4
                                            Layout.preferredWidth: Globals.defaultInputW
                                            Text { text: "1%"; font.bold: true; Layout.alignment: Qt.AlignVCenter }
                                            DiagramHelp {
                                                objectName: "faultTreeHelp1"
                                                popupWidth: 1500
                                                tipText: "View the 1% leak size fault tree"
                                                diagramSource: appDir + "ui/resources/FaultTree_1pct.png"
                                            }
                                        }
                                        RowLayout {
                                            spacing: 4
                                            Layout.preferredWidth: Globals.defaultInputW
                                            Text { text: "10%"; font.bold: true; Layout.alignment: Qt.AlignVCenter }
                                            DiagramHelp {
                                                objectName: "faultTreeHelp10"
                                                popupWidth: 1500
                                                tipText: "View the 10% leak size fault tree"
                                                diagramSource: appDir + "ui/resources/FaultTree_10pct.png"
                                            }
                                        }
                                        RowLayout {
                                            spacing: 4
                                            Layout.preferredWidth: Globals.defaultInputW
                                            Text { text: "100%"; font.bold: true; Layout.alignment: Qt.AlignVCenter }
                                            DiagramHelp {
                                                objectName: "faultTreeHelp100"
                                                popupWidth: 1500
                                                tipText: "View the 100% leak size fault tree"
                                                diagramSource: appDir + "ui/resources/FaultTree_100pct.png"
                                            }
                                        }

                                        // --- release override row: set a value to disable that leak size column ---
                                        Text { text: "Release override"; font.italic: true; Layout.preferredWidth: Globals.paramLabelWidth; Layout.alignment: Qt.AlignVCenter }
                                        FloatParamField {
                                            nullable: true
                                            param: override_d01_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            input.tooltip.text: "If set, overrides the fault-tree-calculated annual leak frequency for the 0.01% leak size and disables this column. Leave blank to use the component leak frequencies below."
                                        }
                                        FloatParamField {
                                            nullable: true
                                            param: override_d1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            input.tooltip.text: "If set, overrides the fault-tree-calculated annual leak frequency for the 0.1% leak size and disables this column. Leave blank to use the component leak frequencies below."
                                        }
                                        FloatParamField {
                                            nullable: true
                                            param: override_1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            input.tooltip.text: "If set, overrides the fault-tree-calculated annual leak frequency for the 1% leak size and disables this column. Leave blank to use the component leak frequencies below."
                                        }
                                        FloatParamField {
                                            nullable: true
                                            param: override_10_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            input.tooltip.text: "If set, overrides the fault-tree-calculated annual leak frequency for the 10% leak size and disables this column. Leave blank to use the component leak frequencies below."
                                        }
                                        FloatParamField {
                                            nullable: true
                                            param: override_100_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            input.tooltip.text: "If set, overrides the fault-tree-calculated annual leak frequency for the 100% leak size and disables this column. Leave blank to use the component leak frequencies below."
                                        }

                                        // --- one row per component ---
                                        Text { text: "Compressor"; font.pixelSize: Globals.labelFontSize; Layout.preferredWidth: Globals.paramLabelWidth; Layout.alignment: Qt.AlignVCenter }
                                        FloatParamField {
                                            param: compressor_d01_c
                                            objectName: "compressorD01Cell"  // findChild target for GUI flow tests
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d01_c.is_null
                                            opacity: override_d01_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: compressor_d1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d1_c.is_null
                                            opacity: override_d1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: compressor_1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_1_c.is_null
                                            opacity: override_1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: compressor_10_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_10_c.is_null
                                            opacity: override_10_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: compressor_100_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_100_c.is_null
                                            opacity: override_100_c.is_null ? 1 : fadeVal
                                        }
                                        Text { text: "Vessel"; font.pixelSize: Globals.labelFontSize; Layout.preferredWidth: Globals.paramLabelWidth; Layout.alignment: Qt.AlignVCenter }
                                        FloatParamField {
                                            param: vessel_d01_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d01_c.is_null
                                            opacity: override_d01_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: vessel_d1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d1_c.is_null
                                            opacity: override_d1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: vessel_1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_1_c.is_null
                                            opacity: override_1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: vessel_10_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_10_c.is_null
                                            opacity: override_10_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: vessel_100_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_100_c.is_null
                                            opacity: override_100_c.is_null ? 1 : fadeVal
                                        }
                                        Text { text: "Filter"; font.pixelSize: Globals.labelFontSize; Layout.preferredWidth: Globals.paramLabelWidth; Layout.alignment: Qt.AlignVCenter }
                                        FloatParamField {
                                            param: filter_d01_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d01_c.is_null
                                            opacity: override_d01_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: filter_d1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d1_c.is_null
                                            opacity: override_d1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: filter_1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_1_c.is_null
                                            opacity: override_1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: filter_10_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_10_c.is_null
                                            opacity: override_10_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: filter_100_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_100_c.is_null
                                            opacity: override_100_c.is_null ? 1 : fadeVal
                                        }
                                        Text { text: "Flange"; font.pixelSize: Globals.labelFontSize; Layout.preferredWidth: Globals.paramLabelWidth; Layout.alignment: Qt.AlignVCenter }
                                        FloatParamField {
                                            param: flange_d01_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d01_c.is_null
                                            opacity: override_d01_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: flange_d1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d1_c.is_null
                                            opacity: override_d1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: flange_1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_1_c.is_null
                                            opacity: override_1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: flange_10_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_10_c.is_null
                                            opacity: override_10_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: flange_100_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_100_c.is_null
                                            opacity: override_100_c.is_null ? 1 : fadeVal
                                        }
                                        Text { text: "Hose"; font.pixelSize: Globals.labelFontSize; Layout.preferredWidth: Globals.paramLabelWidth; Layout.alignment: Qt.AlignVCenter }
                                        FloatParamField {
                                            param: hose_d01_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d01_c.is_null
                                            opacity: override_d01_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: hose_d1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d1_c.is_null
                                            opacity: override_d1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: hose_1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_1_c.is_null
                                            opacity: override_1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: hose_10_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_10_c.is_null
                                            opacity: override_10_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: hose_100_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_100_c.is_null
                                            opacity: override_100_c.is_null ? 1 : fadeVal
                                        }
                                        Text { text: "Joint"; font.pixelSize: Globals.labelFontSize; Layout.preferredWidth: Globals.paramLabelWidth; Layout.alignment: Qt.AlignVCenter }
                                        FloatParamField {
                                            param: joint_d01_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d01_c.is_null
                                            opacity: override_d01_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: joint_d1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d1_c.is_null
                                            opacity: override_d1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: joint_1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_1_c.is_null
                                            opacity: override_1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: joint_10_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_10_c.is_null
                                            opacity: override_10_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: joint_100_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_100_c.is_null
                                            opacity: override_100_c.is_null ? 1 : fadeVal
                                        }
                                        Text { text: "Pipe"; font.pixelSize: Globals.labelFontSize; Layout.preferredWidth: Globals.paramLabelWidth; Layout.alignment: Qt.AlignVCenter }
                                        FloatParamField {
                                            param: pipe_d01_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d01_c.is_null
                                            opacity: override_d01_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: pipe_d1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d1_c.is_null
                                            opacity: override_d1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: pipe_1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_1_c.is_null
                                            opacity: override_1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: pipe_10_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_10_c.is_null
                                            opacity: override_10_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: pipe_100_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_100_c.is_null
                                            opacity: override_100_c.is_null ? 1 : fadeVal
                                        }
                                        Text { text: "Valve"; font.pixelSize: Globals.labelFontSize; Layout.preferredWidth: Globals.paramLabelWidth; Layout.alignment: Qt.AlignVCenter }
                                        FloatParamField {
                                            param: valve_d01_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d01_c.is_null
                                            opacity: override_d01_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: valve_d1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d1_c.is_null
                                            opacity: override_d1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: valve_1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_1_c.is_null
                                            opacity: override_1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: valve_10_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_10_c.is_null
                                            opacity: override_10_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: valve_100_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_100_c.is_null
                                            opacity: override_100_c.is_null ? 1 : fadeVal
                                        }
                                        Text { text: "Instrument"; font.pixelSize: Globals.labelFontSize; Layout.preferredWidth: Globals.paramLabelWidth; Layout.alignment: Qt.AlignVCenter }
                                        FloatParamField {
                                            param: instrument_d01_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d01_c.is_null
                                            opacity: override_d01_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: instrument_d1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d1_c.is_null
                                            opacity: override_d1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: instrument_1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_1_c.is_null
                                            opacity: override_1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: instrument_10_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_10_c.is_null
                                            opacity: override_10_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: instrument_100_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_100_c.is_null
                                            opacity: override_100_c.is_null ? 1 : fadeVal
                                        }
                                        Text { text: "Heat Exchanger"; font.pixelSize: Globals.labelFontSize; Layout.preferredWidth: Globals.paramLabelWidth; Layout.alignment: Qt.AlignVCenter }
                                        FloatParamField {
                                            param: exchanger_d01_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d01_c.is_null
                                            opacity: override_d01_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: exchanger_d1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d1_c.is_null
                                            opacity: override_d1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: exchanger_1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_1_c.is_null
                                            opacity: override_1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: exchanger_10_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_10_c.is_null
                                            opacity: override_10_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: exchanger_100_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_100_c.is_null
                                            opacity: override_100_c.is_null ? 1 : fadeVal
                                        }
                                        Text { text: "Vaporizer"; font.pixelSize: Globals.labelFontSize; Layout.preferredWidth: Globals.paramLabelWidth; Layout.alignment: Qt.AlignVCenter }
                                        FloatParamField {
                                            param: vaporizer_d01_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d01_c.is_null
                                            opacity: override_d01_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: vaporizer_d1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d1_c.is_null
                                            opacity: override_d1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: vaporizer_1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_1_c.is_null
                                            opacity: override_1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: vaporizer_10_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_10_c.is_null
                                            opacity: override_10_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: vaporizer_100_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_100_c.is_null
                                            opacity: override_100_c.is_null ? 1 : fadeVal
                                        }
                                        Text { text: "Loading Arm"; font.pixelSize: Globals.labelFontSize; Layout.preferredWidth: Globals.paramLabelWidth; Layout.alignment: Qt.AlignVCenter }
                                        FloatParamField {
                                            param: arm_d01_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d01_c.is_null
                                            opacity: override_d01_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: arm_d1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d1_c.is_null
                                            opacity: override_d1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: arm_1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_1_c.is_null
                                            opacity: override_1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: arm_10_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_10_c.is_null
                                            opacity: override_10_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: arm_100_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_100_c.is_null
                                            opacity: override_100_c.is_null ? 1 : fadeVal
                                        }
                                        Text { text: "Extra Component #1"; font.pixelSize: Globals.labelFontSize; Layout.preferredWidth: Globals.paramLabelWidth; Layout.alignment: Qt.AlignVCenter }
                                        FloatParamField {
                                            param: extra1_d01_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d01_c.is_null
                                            opacity: override_d01_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: extra1_d1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d1_c.is_null
                                            opacity: override_d1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: extra1_1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_1_c.is_null
                                            opacity: override_1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: extra1_10_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_10_c.is_null
                                            opacity: override_10_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: extra1_100_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_100_c.is_null
                                            opacity: override_100_c.is_null ? 1 : fadeVal
                                        }
                                        Text { text: "Extra Component #2"; font.pixelSize: Globals.labelFontSize; Layout.preferredWidth: Globals.paramLabelWidth; Layout.alignment: Qt.AlignVCenter }
                                        FloatParamField {
                                            param: extra2_d01_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d01_c.is_null
                                            opacity: override_d01_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: extra2_d1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_d1_c.is_null
                                            opacity: override_d1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: extra2_1_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_1_c.is_null
                                            opacity: override_1_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: extra2_10_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_10_c.is_null
                                            opacity: override_10_c.is_null ? 1 : fadeVal
                                        }
                                        FloatParamField {
                                            param: extra2_100_c
                                            showUnitSelector: false
                                            label.visible: false
                                            rowHeight: 26
                                            Layout.preferredWidth: Globals.defaultInputW
                                            enabled: override_100_c.is_null
                                            opacity: override_100_c.is_null ? 1 : fadeVal
                                        }
                                    }

                                    // Dispenser failure probabilities (independent of leak size)
                                    SectionHeader {
                                        level: 2
                                        title: "Dispenser Failure Probabilities";
                                    }
                                    LeadText {
                                        // One probability each, not a distribution each: a
                                        // distribution is only of use where it is sampled,
                                        // which is the probabilistic form.
                                        text: "Probability of each annual accident and shutdown failure for refueling dispensers"
                                        font.italic: true
                                    }

                                    SectionHeader {
                                        level: 3
                                        title: "Component Failures";
                                    }

                                    Repeater {
                                        model: [p_nozzle_po_c, p_nozzle_ftc_c, p_mvalve_ftc_c,
                                                p_svalve_ftc_c, p_svalve_ccf_c, p_pvalve_fto_c,
                                                p_coupling_ftc_c]

                                        FloatParamField {
                                            required property var modelData
                                            param: modelData
                                            showUnitSelector: false
                                            label.Layout.preferredWidth: failureLabelW
                                        }
                                    }

                                    SectionHeader {
                                        level: 3
                                        title: "Accidents";
                                    }
                                    Repeater {
                                        model: [p_acc_fuel_overp_c, p_acc_driveoff_c]

                                        FloatParamField {
                                            required property var modelData
                                            param: modelData
                                            showUnitSelector: false
                                            label.Layout.preferredWidth: failureLabelW
                                        }
                                    }


                                }
                            }
                        }

                        //
                        // --- OUTCOME PROBABILITIES ---
                        //
                        SectionHeader {
                            level: 2
                            id: subSectionOutcomeProb
                            title: "Outcome Probabilities";
                        }
                        LeadText {
                            text: "Event tree and probabilities for ignition and detection"
                            font.italic: true
                        }

                        Item { Layout.preferredHeight: 10 }

                        DiagramHelp {
                            objectName: "eventTreeHelp"
                            title: "Event Tree"
                            tipText: "View the event-sequence diagram"
                            diagramSource: appDir + "ui/resources/EventSequenceDiagram.png"
                        }

                        Item { Layout.preferredHeight: 15 }

                        SectionHeader {level: 3; title: "Detection Credit"; }
                        FloatParamField {
                            param: detection_c
                            label.Layout.preferredWidth: 210
                            label.wrapMode: Text.WordWrap
                            tipText: "Probability of detection and isolation of leak before any consequential outcomes."
                        }

                        Item { Layout.preferredHeight: 15 }

                        //
                        // --- IGNITION PROBABILITIES ---
                        //
                        SectionHeader {
                            level: 3
                            id: subSectionIgnitions
                            title: "Ignition Probabilities";
                        }
                        LeadText {
                            text: "Add/remove flow rate thresholds and modify corresponding ignition probabilities"
                            font.italic: true
                        }

                        RowLayout {
                            Text {
                                color: Globals.color_primary
                                text: "Add ignition flow rate threshold"
                                horizontalAlignment: Text.AlignLeft
                                Layout.alignment: Qt.AlignVCenter | Qt.AlignHCenter
                                font.pixelSize: Globals.labelFontSize
                                Layout.preferredWidth: 198
                                wrapMode: Text.WordWrap
                            }
                            NumInput {
                                id: newIgnitionInput
                                nullable: true
                                w: 100
                                Layout.preferredWidth: 100
                                min: 0
                                isNull: true
                                tipText: "Enter a positive value to add a new threshold"
                            }
                            Text {
                                color: Globals.color_primary
                                text: "kg/s"
                                horizontalAlignment: Text.AlignLeft
                                Layout.alignment: Qt.AlignVCenter | Qt.AlignHCenter
                                font.pixelSize: Globals.labelFontSize
                                Layout.preferredWidth: 40
                                wrapMode: Text.WordWrap
                            }
                            IconButton {
                                id: newIgnitionBtn
                                img: 'plus-solid'
                                tooltip: "Add ignition flow rate threshold"
                                onClicked: function() {
                                    newIgnitionBtn.forceActiveFocus();
                                    addIgnition();
                                }
                            }
                        }

                        IgnitionHeader {
                            id: ignitionHeader
                        }

                        Rectangle {
                            Layout.preferredWidth: 790
                            color: Globals.formBgColor

                            // Layout.preferredHeight, not an animated implicitHeight: this
                            // sits in a ColumnLayout, which reads the preferred size to
                            // place what follows, so animating it leaves the layout acting
                            // on a half-grown value and overlapping what comes next.
                            Layout.preferredHeight: ignitionContainer.implicitHeight

                            Column {
                                id: ignitionContainer
                                anchors.left: parent.left
                                anchors.top: parent.top
                                // Table rows sit flush against each other.
                                spacing: 0

                                Repeater {
                                    id: ignitionRepeater
                                    objectName: "qraIgnitionRepeater"
                                    model: ignitionBands
                                    delegate: IgnitionField {
                                        // The header owns the pooling-column decision;
                                        // every row follows it.
                                        showPooling: ignitionHeader.showPooling
                                        // The final band and a two-band table keep
                                        // their rows.
                                        hideDelete: index === ignitionRepeater.count - 1
                                                    || ignitionRepeater.count <= 2
                                    }
                                }
                            }
                        }

                        //
                        // --- CONSEQUENCE MODELS ---
                        //
                    }
                    Section {
                        id: sectionConseqModels
                        title: "Consequence Models"
                        iconSrc: 'fire-solid'
                        w: paramContainer.width - 20

                        SectionHeader {level: 3; title: "Physical Consequence Model Options"; }

                        ChoiceParamField {
                            param: overp_method_c;
                            tipText: "Unconfined overpressure model"
                        }

                        ChoiceParamField {
                            param: mach_speed_c;
                            enabled: overp_method_c.value === "bst"
                            opacity: overp_method_c.value === "bst" ? 1 : 0.3
                            tipText: "Flame front speed for the BST overpressure method"
                        }

                        FloatParamField {
                            param: tnt_factor_c;
                            enabled: overp_method_c.value === "tnt"
                            opacity: overp_method_c.value === "tnt" ? 1 : 0.3
                            input.Layout.preferredWidth: Globals.defaultSelectorW;
                            input.Layout.maximumWidth: Globals.defaultSelectorW;
                        }

                        // Pooling only applies to a cryogenic liquid release, so the pool
                        // surface inputs are shown only for the saturated-liquid phase.
                        SectionHeader {
                            visible: rel_phase_c.value === "liquid"
                            level: 3; title: "Liquid Pool Surface";
                        }
                        LeadText {
                            visible: rel_phase_c.value === "liquid"
                            text: "Surface a cryogenic release pools on. Used only when a pooling ignition probability above is nonzero."
                            font.italic: true
                        }
                        FloatParamField {
                            visible: rel_phase_c.value === "liquid"
                            param: qra_pool_conductivity_c;
                            input.Layout.preferredWidth: Globals.defaultSelectorW;
                            input.Layout.maximumWidth: Globals.defaultSelectorW;
                            tipText: "Thermal conductivity of the surface the pool forms on"
                        }
                        FloatParamField {
                            visible: rel_phase_c.value === "liquid"
                            param: qra_pool_diffusivity_c;
                            input.Layout.preferredWidth: Globals.defaultSelectorW;
                            input.Layout.maximumWidth: Globals.defaultSelectorW;
                            tipText: "Thermal diffusivity of the surface the pool forms on"
                        }
                        FloatParamField {
                            visible: rel_phase_c.value === "liquid"
                            param: qra_pool_t_init_c;
                            input.Layout.preferredWidth: Globals.defaultSelectorW;
                            input.Layout.maximumWidth: Globals.defaultSelectorW;
                            tipText: "Initial temperature of the surface the pool forms on"
                        }

                        SectionHeader {level: 3; title: "Harm Model Options"; }

                        ChoiceParamField {
                            param: thermal_probit_c;
                            tipText: "Model calculating individual probability of fatality due to heat flux from a jet fire"
                        }

                        FloatParamField {
                            param: exposure_time_c;
                            input.Layout.preferredWidth: Globals.defaultSelectorW;
                            input.Layout.maximumWidth: Globals.defaultSelectorW;
                            tipText: "Amount of time individual is exposed to jet fire heat flux"
                        }

                        ChoiceParamField {
                            param: overp_probit_c;
                            label.wrapMode: Text.WordWrap;
                            tipText: "Model calculating individual probability of fatality due to overpressure from an explosion"
                        }

                        // Rectangle {
                        //     visible: overp_method_c.value === 'bauwens' && (overp_probit_c.value === 'head' || overp_probit_c.value === 'coll')
                        //     Layout.preferredWidth: 550
                        //     Layout.preferredHeight: 48
                        //     radius: 5
                        //     color: color_danger
                        //
                        //     Text {
                        //         id: bauwensAlertText
                        //         anchors.margins: 5
                        //         anchors.fill: parent
                        //         horizontalAlignment: Text.AlignLeft
                        //         text: ("Overpressure method 'Bauwens' does not produce impulse values and cannot be used with " +
                        //             "overpressure probit models 'TNO - Head Impact' or 'TNO - Structural Collapse'")
                        //         font.pixelSize: labelFontSize
                        //         font.bold: true
                        //         color: color_text_danger
                        //         wrapMode: Text.WordWrap
                        //     }
                        // }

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

            //
            // --- Analysis Button ---
            //
            PrimaryButton {
                id: submitBtn
                Layout.preferredWidth: 110
                Layout.alignment: Qt.AlignCenter
                Layout.leftMargin: 40
                Layout.bottomMargin: 8
                btnText: "Analyze"

                onClicked: {
                    forceActiveFocus();
                    app_form.request_analysis("qra");
                }
            }

            // The QRA forms raise their own alerts (see refreshAlerts in main.qml), but they
            // wear the same dress as every other form's: one alert, sized and colored in
            // one place.
            AlertPill {
                id: alert
                level: alertStatus
                msg: alertMsg
                maxWidth: 650
                Layout.bottomMargin: 5
            }
        }

    }
}
