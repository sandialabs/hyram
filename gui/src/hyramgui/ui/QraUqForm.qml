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
    objectName: "uqFormRoot"  // findChild target for GUI flow tests
    property int componentFieldW: 320;
    property int occGroupPk: 0;
    property int alertStatus: 1;
    property string alertMsg: "";
    property bool hasAlert: alertStatus !== 1;

    // A transient null override during construction leaves the fields enabled.
    function notOverridden(o) { return o ? o.is_null : true }

    // Shared component order; names also form each cell's objectName.
    readonly property var leakComponentNames: [
        'Compressor', 'Vessel', 'Filter', 'Flange', 'Hose', 'Joint', 'Pipe', 'Valve',
        'Instrument', 'Exchanger', 'Vaporizer', 'Arm', 'Extra1', 'Extra2'];

    readonly property var leakComponents001: [
        uq_compressor_d01_c, uq_vessel_d01_c, uq_filter_d01_c, uq_flange_d01_c,
        uq_hose_d01_c, uq_joint_d01_c, uq_pipe_d01_c, uq_valve_d01_c,
        uq_instrument_d01_c, uq_exchanger_d01_c, uq_vaporizer_d01_c, uq_arm_d01_c,
        uq_extra1_d01_c, uq_extra2_d01_c];
    readonly property var leakComponents01: [
        uq_compressor_d1_c, uq_vessel_d1_c, uq_filter_d1_c, uq_flange_d1_c,
        uq_hose_d1_c, uq_joint_d1_c, uq_pipe_d1_c, uq_valve_d1_c,
        uq_instrument_d1_c, uq_exchanger_d1_c, uq_vaporizer_d1_c, uq_arm_d1_c,
        uq_extra1_d1_c, uq_extra2_d1_c];
    readonly property var leakComponents1: [
        uq_compressor_1_c, uq_vessel_1_c, uq_filter_1_c, uq_flange_1_c,
        uq_hose_1_c, uq_joint_1_c, uq_pipe_1_c, uq_valve_1_c,
        uq_instrument_1_c, uq_exchanger_1_c, uq_vaporizer_1_c, uq_arm_1_c,
        uq_extra1_1_c, uq_extra2_1_c];
    readonly property var leakComponents10: [
        uq_compressor_10_c, uq_vessel_10_c, uq_filter_10_c, uq_flange_10_c,
        uq_hose_10_c, uq_joint_10_c, uq_pipe_10_c, uq_valve_10_c,
        uq_instrument_10_c, uq_exchanger_10_c, uq_vaporizer_10_c, uq_arm_10_c,
        uq_extra1_10_c, uq_extra2_10_c];
    readonly property var leakComponents100: [
        uq_compressor_100_c, uq_vessel_100_c, uq_filter_100_c, uq_flange_100_c,
        uq_hose_100_c, uq_joint_100_c, uq_pipe_100_c, uq_valve_100_c,
        uq_instrument_100_c, uq_exchanger_100_c, uq_vaporizer_100_c, uq_arm_100_c,
        uq_extra1_100_c, uq_extra2_100_c];

    // Dispenser failures apply only to the 100% leak size.
    Component {
        id: dispenserFailureRows

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 10

            SectionHeader {
                level: 3
                title: "Dispenser Failure Probabilities";
            }
            LeadText {
                text: "Specify distribution parameters describing annual accident and shutdown failure frequencies for refueling dispensers"
                font.italic: true
            }

            SectionHeader {
                level: 3
                title: "Component Failures";
            }

            Repeater {
                model: [fail_nozzle_po_c, fail_nozzle_ftc_c, fail_mvalve_ftc_c,
                        fail_svalve_ftc_c, fail_svalve_ccf_c, fail_pvalve_fto_c,
                        fail_coupling_ftc_c]

                DistributionParamField {
                    required property var modelData
                    param: modelData
                    tipText: ""
                }
            }

            SectionHeader {
                level: 3
                title: "Accidents";
            }

            Repeater {
                model: [acc_fuel_overp_c, acc_driveoff_c]

                DistributionParamField {
                    required property var modelData
                    param: modelData
                    tipText: ""
                }
            }
        }
    }

    readonly property var leakSizes: [
        {title: "0.01% Leak Size", tag: "001", image: "FaultTree_0p01pct.png",
         override: override_d01_c, components: leakComponents001},
        {title: "0.1% Leak Size", tag: "01", image: "FaultTree_0p1pct.png",
         override: override_d1_c, components: leakComponents01},
        {title: "1% Leak Size", tag: "1", image: "FaultTree_1pct.png",
         override: override_1_c, components: leakComponents1},
        {title: "10% Leak Size", tag: "10", image: "FaultTree_10pct.png",
         override: override_10_c, components: leakComponents10},
        {title: "100% Leak Size", tag: "100", image: "FaultTree_100pct.png",
         override: override_100_c, components: leakComponents100, dispenser: true},
    ];

    Connections {
        target: app_form

        function onAlertChanged(genMsg, genLevel) {
            updateAlerts();
        }
    }

    // Refresh when any leak-size override changes.
    Instantiator {
        model: leakSizes

        Connections {
            required property var modelData
            target: modelData.override
            function onValueChanged() { refreshForm(); }
        }
    }

    function updateAlerts() {
        // Get shared-state and QRA ValidationResponses separately
        var resp = app_form.check_valid_shared_state();
        alertStatus = parseInt(resp[0]);
        alertMsg = "" + resp[1];

        // update status/msg for QRA if shared state is valid
        if (!hasAlert)
        {
            resp = app_form.check_valid_qra_uq();
            alertStatus = parseInt(resp[0]);
            alertMsg = "" + resp[1];
        }
    }

    function scrollToSampling() { paramContainer.contentY = sectionSampling.y; }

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


    /** Adds a group at the model's default values and redraws from the echo. */
    function addOccupantGroup() {
        app_form.add_occupant_group();
    }

    /** Removes one group; the model keeps the last one. */
    function removeOccupantGroup(index) {
        app_form.remove_occupant_group(index);
    }

    /** Updates backend model data of occupant groups */
    function setModelOccupantData()
    {
        var arr = [];
        for (let i = 0; i < occupantRepeater.count; i++)
        {
            arr.push(occupantRepeater.itemAt(i).getData());
        }
        app_form.set_occupant_data(JSON.stringify(arr));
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

    // Same shape as occupantGroups: the list the ignition Repeater renders.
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
            text: "Quantitative Risk Assessment (Uncertainty Quantification)"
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
            text: ("Estimate system risk for hydrogen and other alternative fuels, over a range of inputs
            rather than a single set of them. Inputs given as distributions are sampled, one full risk
            analysis is run per sample, and the results are reported as the spread across that set:
            what the risk is, and how well the samples pin it down.")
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
            objectName: "uqParamContainer"  // findChild target for offscreen renders
            contentHeight: paramColContainer.implicitHeight + 20
            contentW: paramCols.implicitWidth + 20
            h: 540

            ColumnLayout {
                id: paramColContainer
                width: paramContainer.width
                spacing: 0

                ColumnLayout {
                    id: paramCols
                    Layout.fillWidth: true
                    Layout.rightMargin: 10

                    Section {
                        id: sectionSampling
                        objectName: "uqSamplingSection"
                        title: "Sampling"
                        iconSrc: 'dice-solid'
                        w: paramContainer.width - 20

                        IntParamField {
                            param: num_samples_c
                            objectName: "numSamplesField"  // findChild target for GUI flow tests
                            input.objectName: "numSamplesInput"
                            tipText: ("Number of uncertainty samples to evaluate. Each sample runs a full QRA; " +
                                      "higher values better characterize the output distribution but take longer.")
                        }

                        BodyText {
                            objectName: "uqSampleGuidance"
                            readonly property int minForPercentiles:
                                app_form ? app_form.min_uq_samples_for_percentiles : 0
                            readonly property int sampleCount:
                                num_samples_c ? num_samples_c.value : 0
                            readonly property bool tooFew: sampleCount > 0
                                                           && sampleCount < minForPercentiles

                            w: 620
                            italic: true
                            text: {
                                if (sampleCount < 1 || !app_form) return '';
                                var runtime = app_form.estimate_uq_runtime(sampleCount);
                                if (tooFew)
                                    return runtime + ". Fewer than " + minForPercentiles
                                           + " samples will not support the 5th and 95th percentiles:"
                                           + " they would be little more than the smallest and largest draw.";
                                return runtime + ".";
                            }
                            color: tooFew ? Globals.color_text_warning
                                          : Globals.color_text_secondary
                        }

                        ChoiceParamField {
                            param: uq_study_type_c
                            objectName: "uqStudyTypeField"  // findChild target for GUI flow tests
                            selector.objectName: "uqStudyTypeSelector"
                            selector.Layout.preferredWidth: 190
                            selector.Layout.maximumWidth: 190
                            tipText: ("How the sample set is drawn. Latin hypercube sampling (LHS) spreads each " +
                                      "input's draws evenly over its distribution, so it characterizes the same " +
                                      "distributions with fewer samples; random sampling draws each sample " +
                                      "independently.")
                        }

                        IntParamField {
                            objectName: "uqSeedField"
                            input.objectName: "uqSeedInput"
                            param: seed_c
                            tipText: ("Seeds the entire sample set: every uncertain input's draws and the " +
                                      "pseudo-random occupant positions. Re-running with the same seed and the " +
                                      "same inputs reproduces the run exactly; change it to draw a new set.")
                        }
                    }

                    Section {
                        id: sectionSystemDescrip
                        title: "System Description"
                        iconSrc: 'building-user-solid'
                        w: paramContainer.width - 20

                        UncertainParamField {
                            param: uq_rel_p_c
                            objectName: "uqReleasePressureField"
                            tipText: ""
                        }
                        UncertainParamField {
                            param: uq_rel_t_c
                            tipText: ""
                        }

                        UncertainParamField {
                            param: uq_amb_p_c
                            tipText: ""
                        }

                        UncertainParamField {
                            param: uq_amb_t_c
                            tipText: ""
                        }

                        UncertainParamField {
                            param: uq_rel_angle_c
                            tipText: ""
                        }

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
                            text: ("Specify distributions, locations, and number of hours each occupant group spends " +
                             "in location annually. " +
                             "Leak occurs at origin and extends in +x direction.")
                        }

                        Item {height: 10; }

                        // Occupant groups
                        Rectangle {
                            Layout.preferredWidth: 730
                            // The layout must track row height directly to avoid overlap.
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

                                OccupantHeader {}

                                Column {
                                    id: occupantContainer
                                    spacing: 2

                                    Repeater {
                                        id: occupantRepeater
                                        objectName: "uqOccupantRepeater"
                                        model: app_form.occupant_rows
                                        delegate: OccupantRow {
                                            required property var rowData
                                            modelData: rowData
                                            canDelete: occupantRepeater.count > 1
                                        }
                                    }
                                }
                            }
                        }

                        IconButton {
                            id: newOccupantBtn
                            img: 'plus-solid'
                            tooltip: "Add occupant group"
                            onClicked: function() {
                                addOccupantGroup();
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
                            height: leakSection.childrenRect.height
                            implicitHeight: leakSection.childrenRect.height
                            Behavior on implicitHeight { NumberAnimation { duration: 100 } }

                            Item {
                                anchors.fill: parent
                                height: leakSection.height
                                anchors.topMargin: 5

                                Column {
                                    id: leakSection
                                    spacing: 15

                                    Repeater {
                                        model: leakSizes

                                        Section {
                                            required property var modelData
                                            required property int index

                                            objectName: "leakSizeSection" + modelData.tag
                                            readonly property string sizeTag: modelData.tag
                                            level: 2
                                            collapsible: true
                                            title: modelData.title
                                            w: paramContainer.width - 10
                                            card: true

                                            deferredContent: Component {
                                                ColumnLayout {
                                                    Layout.leftMargin: 28
                                                    Layout.fillWidth: true
                                                    spacing: 10

                                                    DiagramHelp {
                                                        objectName: "faultTreeHelp" + modelData.tag
                                                        title: "Fault Tree"
                                                        popupWidth: 1500
                                                        tipText: "View the " + modelData.title.toLowerCase() + " fault tree"
                                                        diagramSource: appDir + "ui/resources/" + modelData.image
                                                    }

                                                    Item { Layout.preferredHeight: 10 }

                                                    SectionHeader {level: 3; title: "Release Override"; }
                                                    Text {
                                                        color: Globals.color_primary
                                                        text: "If provided, the release override value will be used instead of fault tree calculations"
                                                        font.italic: true
                                                        font.pixelSize: Globals.labelFontSize
                                                        wrapMode: Text.WordWrap
                                                        Layout.preferredWidth: 600
                                                    }
                                                    FloatParamField {
                                                        nullable: true
                                                        param: modelData.override
                                                        label.Layout.preferredWidth: 210
                                                        label.wrapMode: Text.WordWrap
                                                        input.tooltip.text: "Enter a non-negative value. Leave blank to not use this override, annual leak frequency will be calculated instead."
                                                    }

                                                    SectionHeader {level: 3; title: "Component Leak Frequencies"; }

                                                    ColumnLayout {
                                                        Layout.fillWidth: true
                                                        spacing: 10
                                                        enabled: notOverridden(modelData.override)
                                                        opacity: enabled ? 1 : fadeVal

                                                        Repeater {
                                                            model: modelData.components

                                                            UncertainParamField {
                                                                required property var modelData
                                                                required property int index
                                                                objectName: "uq" + leakComponentNames[index]
                                                                            + sizeTag + "Cell"
                                                                param: modelData
                                                                showUnits: false
                                                            }
                                                        }
                                                    }

                                                    Loader {
                                                        active: modelData.dispenser === true
                                                        visible: active
                                                        Layout.fillWidth: true
                                                        sourceComponent: dispenserFailureRows
                                                    }
                                                }
                                            }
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
                            color: Globals.color_surface_alt
                            radius: 3
                            border.width: 1
                            border.color: Globals.color_divider

                            // Track the rows directly so the surrounding layout cannot overlap.
                            Layout.preferredHeight: ignitionContainer.childrenRect.height + 10

                            Item {
                                anchors.fill: parent
                                height: ignitionContainer.height
                                anchors.topMargin: 5

                                Column {
                                    id: ignitionContainer
                                    spacing: 0

                                    Repeater {
                                        id: ignitionRepeater
                                        objectName: "uqIgnitionRepeater"
                                        model: ignitionBands
                                        delegate: IgnitionField {
                                            objectName: "ignitionRow" + index
                                            showPooling: ignitionHeader.showPooling
                                            hideDelete: index === ignitionRepeater.count - 1
                                                        || ignitionRepeater.count <= 2
                                        }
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
                objectName: "uqAnalyzeButton"
                Layout.preferredWidth: 110
                Layout.alignment: Qt.AlignCenter
                Layout.leftMargin: 40
                Layout.bottomMargin: 8
                btnText: "Analyze"

                onClicked: {
                    forceActiveFocus();
                    app_form.request_analysis("uq_qra");
                }
            }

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
