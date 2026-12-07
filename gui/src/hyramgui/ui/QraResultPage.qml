/* Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 */

import QtQuick
import QtQuick.Dialogs
import QtQuick.Layouts
import QtQuick.Controls
import QtQuick.Window
import QtQuick.Controls.Material
import Qt.labs.qmlmodels

import "../hygu/ui/utils.js" as Utils
import hygu.ui
import hygu.ui.components
import hygu.ui.components.buttons
import hygu.ui.pages
import "components"
import "charts"
import hygu.classes

ResultPage
{
    id: resultPage

    property ResultsForm pyform
    property int sectionWCalc: resultContainer.width * 0.94;
    property int sectionW: 1130 > sectionWCalc ? 1130 : sectionWCalc;
    property int datatableW: 1120;

    // Interactive Chart.js plots (see ui/charts).
    property int plotW: 760;
    property int plotH: 360;
    // Avoid redrawing every chart while the modal opens.
    property int plotAnimDuration: 0;
    property var scenarioRankingData;
    property var leakFrequencyData;
    property var outcomeProbabilityData;
    property var componentLeakData;

    function parsePlotData(data) {
        return (!data) ? null : JSON.parse(data);
    }

    /**
     * Primes the Effects tab, which is built on first view rather than on open (see
     * effectsLoader). Called both from updateContent, for a tab that is already there,
     * and by the loader itself when the tab is opened for the first time afterwards.
     */
    function refreshEffects() {
        if (!effectsLoader.item) return;
        effectsLoader.item.clearEffectPlots();
        if (pyform && pyform.finished && !pyform.has_error && !pyform.was_canceled) {
            effectsLoader.item.updateEffectPlots();
        }
    }

    /**
     * Updates result data conditionally, based on analysis type. Also displays error/warning if found.
     */
    function updateContent()
    {
        // Effects are populated only after their lazy-loaded tab exists.
        refreshEffects();

        errorSection.visible = false;
        cancellationSection.visible = false;

        descrip.text = "";

        if (pyform === null)
        {
            title.text = "Submit an analysis";
            return;
        }

        title.text = "" + pyform.name_str;
        if (!pyform.finished)
        {
            status.text = "in-progress";
            status.color = Globals.color_progress;
            return;
        }

        // Analysis complete
        Utils.showChoiceParam(fuel_mix, pyform.fuel_mix);
        Utils.showChoiceParam(rel_phase, pyform.rel_phase);
        Utils.showParam(amb_t, pyform.amb_t);
        Utils.showParam(amb_p, pyform.amb_p);
        Utils.showParam(rel_t, pyform.rel_t);
        Utils.showReleasePressureParam(rel_p, pyform.rel_p, pyform.rel_p_abs);

        pipe_d.visible = !pyform.pipe_d.is_null;
        pipe_od.visible = pyform.pipe_d.is_null;
        pipe_thick.visible = pyform.pipe_d.is_null;
        if (pyform.pipe_d.is_null)
        {
            Utils.showParam(pipe_od, pyform.pipe_od);
            Utils.showParam(pipe_thick, pyform.pipe_thick);
        }
        else
        {
            Utils.showParam(pipe_d, pyform.pipe_d);
        }
        Utils.showParam(pipe_l, pyform.pipe_l);

        Utils.showParam(leak_d, pyform.leak_d);
        Utils.showParam(rel_angle, pyform.rel_angle);
        Utils.showParam(humid, pyform.humid);
        Utils.showChoiceParam(nozzle, pyform.nozzle);

        Utils.showChoiceParam(overp_method, pyform.overp_method);
        Utils.showChoiceParam(overp_probit, pyform.overp_probit);
        Utils.showParam(tnt_factor, pyform.tnt_factor);
        Utils.showChoiceParam(mach_speed, pyform.mach_speed);
        Utils.showChoiceParam(thermal_probit, pyform.thermal_probit);
        Utils.showParam(exposure_t, pyform.exposure_t);

        Utils.showParam(discharge, pyform.discharge);
        Utils.showParam(detection, pyform.detection);
        Utils.showChoiceParam(mass_flow_leak, pyform.mass_flow_leak);
        Utils.showParam(mass_flow, pyform.mass_flow);

        Utils.showBasicParam(n_vehicles, pyform.n_vehicles);
        Utils.showParam(n_fuelings, pyform.n_fuelings);
        Utils.showParam(n_vehicle_days, pyform.n_vehicle_days);

        Utils.showBasicParam(n_compressors, pyform.n_compressors);
        Utils.showBasicParam(n_vessels, pyform.n_vessels);
        Utils.showBasicParam(n_valves, pyform.n_valves);
        Utils.showBasicParam(n_instruments, pyform.n_instruments);
        Utils.showBasicParam(n_joints, pyform.n_joints);
        Utils.showBasicParam(n_hoses, pyform.n_hoses);
        Utils.showBasicParam(n_filters, pyform.n_filters);
        Utils.showBasicParam(n_flanges, pyform.n_flanges);
        Utils.showBasicParam(n_exchangers, pyform.n_exchangers);
        Utils.showBasicParam(n_vaporizers, pyform.n_vaporizers);
        Utils.showBasicParam(n_arms, pyform.n_arms);
        Utils.showBasicParam(n_extra1, pyform.n_extra1);
        Utils.showBasicParam(n_extra2, pyform.n_extra2);

        mach_speed.visible = pyform.overp_method.value === 'bst';
        tnt_factor.visible = pyform.overp_method.value === 'tnt';

        mass_flow.visible = pyform.is_unchoked;
        mass_flow_leak.visible = pyform.is_unchoked;

        Utils.showStrValue(air, "Individual risk (AIR)", pyform.qra_air, "fatalities / exposure-year");
        Utils.showStrValue(pll, "Potential loss of life (PLL)", pyform.qra_pll, "fatalities / year");
        Utils.showStrValue(far, "Fatal accident rate (FAR)", pyform.qra_far, "fatalities in 10<sup>8</sup> person-hours");

        // Read once; bindings to analysis-thread properties are unsafe.
        Utils.showChoiceParam(sum_fuel, pyform.fuel_mix);
        Utils.showChoiceParam(sum_phase, pyform.rel_phase);
        Utils.showParam(sum_leak_d, pyform.leak_d);
        Utils.showParam(sum_rel_angle, pyform.rel_angle);
        Utils.showReleasePressureParam(sum_rel_p, pyform.rel_p, pyform.rel_p_abs);
        Utils.showParam(sum_rel_t, pyform.rel_t);
        Utils.showParam(sum_detection, pyform.detection);
        Utils.showParam(sum_exposure, pyform.exposure_t);
        Utils.showChoiceParam(sum_overp_method, pyform.overp_method);
        Utils.showChoiceParam(sum_thermal_probit, pyform.thermal_probit);
        Utils.showChoiceParam(sum_overp_probit, pyform.overp_probit);

        Utils.showParam(qra_pool_conductivity, pyform.qra_pool_conductivity);
        Utils.showParam(qra_pool_diffusivity, pyform.qra_pool_diffusivity);
        Utils.showParam(qra_pool_t_init, pyform.qra_pool_t_init);

        // The tabbed results area binds its own visibility to finished/!error/!canceled.

        if (pyform.has_error)
        {
            status.text = "error";
            status.color = Globals.color_danger;
            errorMessage.text = pyform.error_message;
            errorSection.visible = true;
            return;
        }

        if (pyform.was_canceled)
        {
            cancellationSection.visible = true;
            return;
        }

        status.text = "complete";
        status.color = Globals.color_success;

        scenarioRankingData = parsePlotData(pyform.qra_scenario_ranking_chart_data);
        leakFrequencyData = parsePlotData(pyform.qra_leak_frequency_chart_data);
        outcomeProbabilityData = parsePlotData(pyform.qra_scenario_outcome_chart_data);
        componentLeakData = parsePlotData(pyform.qra_component_leak_chart_data);

    }

    Pane {
        anchors.fill: parent

        Column {  // main positioner
            anchors.fill: parent
            spacing: 10

            // Top section with title, buttons
            Item {
                width: parent.width
                height: title.height

                Text {
                    id: title
                    color: Globals.color_primary
                    font.pixelSize: Globals.fontDisplay
                    text: ""
                    elide: Text.ElideRight
                }
                Text {
                    id: status
                    color: Globals.color_primary
                    font.pixelSize: Globals.labelFontSize
                    font.italic: true
                    text: ""
                    anchors.left: title.right
                    anchors.leftMargin: 5
                }

                Row {
                    id: buttonBar
                    visible: pyform && pyform.finished && !pyform.has_error
                    height: 40
                    anchors.right: parent.right
                    anchors.top: parent.top
                    anchors.rightMargin: 100
                    spacing: 4

                    IconButton {
                        id: restoreParamsBtn
                        img: 'tent-arrows-down-solid'
                        tooltip: ("Overwrites form parameter values to match this analysis")
                        onClicked: pyform.overwrite_form_data()
                    }

                    IconButton {
                        id: openOutputBtn
                        img: 'folder-open-solid'
                        tooltip: ("Open directory containing analysis results")
                        onClicked: pyform.open_output_directory()
                    }

                    IconButton {
                        id: deleteBtn
                        img: 'trash-solid'
                        tooltip: ("Delete analysis results")
                        bgColor: Globals.color_danger_soft
                        onClicked: function() {
                            queueListView.removeItem(qIndex);
                            resultContainer.close();
                        }
                    }
                }

                AppIcon {
                    source: 'xmark-solid'
                    anchors.right: parent.right
                    anchors.top: parent.top

                    MouseArea {
                        anchors.fill: parent
                        onClicked: resultContainer.close()
                    }
                }
            }

            Text {
                id: descrip
                color: Globals.color_primary
                font.pixelSize: Globals.fontH1
                font.italic: true
                text: ""
            }
            Text {
                id: inProgressMessage
                color: Globals.color_primary
                visible: pyform && !pyform.finished
                font.pixelSize: Globals.fontH1
                font.italic: true
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                text: "Analysis in-progress - reopen once analysis is complete"
            }

            VSpacer { height: 5 }

            Column {
                id: errorSection

                Text {
                    id: errorHeader
                    font.pixelSize: Globals.fontH1
                    font.italic: true
                    color: Globals.color_danger
                    text: "Error during analysis"
                }
                SelectableText {
                    id: errorMessage
                    color: Globals.color_danger
                    text: ""
                }
                VSpacer { height: 10 }
            }

            // Note: this section rarely visible since queue item removed immediately.
            Column {
                id: cancellationSection

                Row {
                    spacing: 2

                    AppIcon {
                        anchors.verticalCenter: parent.verticalCenter
                        source: 'circle-exclamation-solid'
                        iconColor: Globals.color_text_warning
                    }

                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        id: cancellationHeader
                        font.pixelSize: Globals.fontH1
                        font.italic: true
                        color: Globals.color_text_warning
                        text: " Analysis canceled"
                    }
                }

                Text {
                    id: cancelMessage
                    font.pixelSize: Globals.labelFontSize
                    color: Globals.color_text_warning
                    text: "Analysis successfully canceled"
                }
                VSpacer { height: 10 }
            }

            // Tabbed results display
            ColumnLayout {
                id: resultTabsContainer
                width: parent.width
                height: parent.height - y
                visible: pyform && pyform.finished && !pyform.has_error && !pyform.was_canceled
                spacing: 8

                TabBar {
                    id: resultTabs
                    objectName: "resultTabs"
                    currentIndex: 1
                    Layout.fillWidth: false
                    TabButton { text: "Inputs"; width: 160 }
                    TabButton { text: "Risk"; width: 160 }
                    TabButton { text: "Effects"; width: 160 }
                }

                StackLayout {
                    id: resultStack
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    currentIndex: resultTabs.currentIndex

                    // ===== Tab 0: Inputs =====
                    Flickable {
                        id: inputsScroll
                        clip: true
                        contentHeight: inputsCol.height + 15
                        contentWidth: width
                        boundsBehavior: Flickable.StopAtBounds
                        boundsMovement: Flickable.FollowBoundsBehavior
                        flickDeceleration: 15000
                        ScrollMouseArea { container: inputsScroll }
                        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                        Column {
                            id: inputsCol
                            width: inputsScroll.width
                            spacing: 10

                            Section {
                                id: paramSection
                                title: "Analysis Parameters"
                                iconSrc: "list-solid"
                                bottomPad: 8
                                w: barWidth

                                VSpacer {
                                    height: 5
                                }

                                SectionHeader {
                                    level: 2
                                    title: "Summary"
                                    rWidth: barWidth
                                    bottomPad: 5
                                }
                            Row {
                                spacing: 40
                                Column {
                                    width: 300
                                    spacing: 2
                                    ResultParamText { id: sum_fuel; width: parent.width }
                                    ResultParamText { id: sum_phase; width: parent.width }
                                    ResultParamText { id: sum_leak_d; width: parent.width }
                                    ResultParamText { id: sum_rel_angle; width: parent.width }
                                }
                                Column {
                                    width: 300
                                    spacing: 2
                                    ResultParamText { id: sum_rel_p; width: parent.width }
                                    ResultParamText { id: sum_rel_t; width: parent.width }
                                    ResultParamText { id: sum_detection; width: parent.width }
                                    ResultParamText { id: sum_exposure; width: parent.width }
                                }
                                Column {
                                    width: 300
                                    spacing: 2
                                    ResultParamText { id: sum_overp_method; width: parent.width }
                                    ResultParamText { id: sum_thermal_probit; width: parent.width }
                                    ResultParamText { id: sum_overp_probit; width: parent.width }
                                }
                            }
                                VSpacer { height: 15 }

                                SectionHeader {
                                    level: 2
                                    title: "System Description"
                                    rWidth: barWidth
                                    bottomPad: 5
                                }

                                Row {
                                    spacing: 20
                                    Column {
                                        width: 275
                                        ResultParamText { id: fuel_mix; width: parent.width }
                                        ResultParamText { id: rel_phase; width: parent.width }
                                        ResultParamText { id: amb_t; width: parent.width }
                                        ResultParamText { id: amb_p; width: parent.width }
                                        ResultParamText { id: rel_t; width: parent.width }
                                        ResultParamText { id: rel_p; width: parent.width }
                                        ResultParamText { id: nozzle; width: parent.width }
                                        ResultParamText { id: leak_d; width: parent.width }
                                        ResultParamText { id: rel_angle; width: parent.width }
                                    }
                                    Column {
                                        width: 275
                                        ResultParamText { id: discharge; width: parent.width }
                                        ResultParamText { id: humid; width: parent.width }
                                        ResultParamText { id: n_vehicles; width: parent.width }
                                        ResultParamText { id: n_fuelings; width: parent.width }
                                        ResultParamText { id: n_vehicle_days; width: parent.width }
                                        ResultParamText { id: mass_flow_leak; width: parent.width }
                                        ResultParamText { id: mass_flow; width: parent.width }
                                        ResultParamText { id: detection; width: parent.width }
                                    }
                                    Column {
                                        width: 275

                                        ResultParamText { id: n_compressors; width: parent.width }
                                        ResultParamText { id: n_vessels; width: parent.width }
                                        ResultParamText { id: n_valves; width: parent.width }
                                        ResultParamText { id: n_instruments; width: parent.width }
                                        ResultParamText { id: n_joints; width: parent.width }
                                        ResultParamText { id: pipe_l; width: parent.width }
                                        ResultParamText { id: pipe_d; width: parent.width }
                                        ResultParamText { id: pipe_od; width: parent.width }
                                        ResultParamText { id: pipe_thick; width: parent.width }
                                    }
                                    Column {
                                        width: 275
                                        ResultParamText { id: n_hoses; width: parent.width }
                                        ResultParamText { id: n_filters; width: parent.width }
                                        ResultParamText { id: n_flanges; width: parent.width }
                                        ResultParamText { id: n_exchangers; width: parent.width }
                                        ResultParamText { id: n_vaporizers; width: parent.width }
                                        ResultParamText { id: n_arms; width: parent.width }
                                        ResultParamText { id: n_extra1; width: parent.width }
                                        ResultParamText { id: n_extra2; width: parent.width }
                                    }
                                }
                                VSpacer {
                                    height: 5
                                }

                                // A blend is described by its species, and naming only the
                                // mixture would leave the reader unable to tell one blend
                                // run from another. A pure fuel is already named above.
                                SectionHeader {
                                    level: 2
                                    title: "Fuel Composition"
                                    rWidth: barWidth
                                    bottomPad: 5
                                    visible: fuelCompositionTable.visible
                                }
                                DataTable {
                                    id: fuelCompositionTable
                                    visible: rowCount > 0
                                    property int rowCount: pyform ? JSON.parse(pyform.qra_fuel_composition).length : 0
                                    tableW: 380
                                    tableH: 40 + Math.max(rowCount, 1) * 25
                                    nCols: 2
                                    allowSort: false
                                    tableViewRef.columnWidthProvider: function (column) { return column === 0 ? 220 : 160; }
                                    headers: ["Species", "Concentration (%)"]
                                    keys: ['species', 'percent']
                                    dataSourceCallback: function() { return pyform.qra_fuel_composition; }
                                    tableModelRef: fuelCompositionModel
                                    tableViewRef.model: TableModel {
                                        id: fuelCompositionModel
                                        TableModelColumn { display: "species" }
                                        TableModelColumn { display: "percent" }
                                    }
                                }
                                VSpacer { height: fuelCompositionTable.visible ? 15 : 0 }

                                SectionHeader {
                                    level: 2
                                    title: "Occupants"
                                    rWidth: barWidth
                                    bottomPad: 5
                                }
                                BodyText {
                                    text: {
                                        var n = pyform ? pyform.qra_occupant_count : 0;
                                        return n + (n === 1 ? " occupant, positioned as follows."
                                                            : " occupants, positioned as follows.");
                                    }
                                    italic: true
                                    color: Globals.color_text_secondary
                                    bottomPadding: 6
                                }
                                DataTable {
                                    id: occupantTable
                                    property int rowCount: pyform ? pyform.qra_occupant_count : 0
                                    tableW: 620
                                    tableH: 40 + Math.min(Math.max(rowCount, 1), 12) * 25
                                    nCols: 5
                                    allowSort: true
                                    tableViewRef.columnWidthProvider: function (column) {
                                        if (column === 0) return 200;
                                        if (column === 4) return 120;
                                        return 100;
                                    }
                                    headers: ["Group", "X (m)", "Y (m)", "Z (m)", "Hours / yr"]
                                    keys: ['descrip', 'x', 'y', 'z', 'hours']
                                    dataSourceCallback: function() { return pyform.qra_occupant_data; }
                                    tableModelRef: occupantModel
                                    tableViewRef.model: TableModel {
                                        id: occupantModel
                                        TableModelColumn { display: "descrip" }
                                        TableModelColumn { display: "x" }
                                        TableModelColumn { display: "y" }
                                        TableModelColumn { display: "z" }
                                        TableModelColumn { display: "hours" }
                                    }
                                }

                                VSpacer {height: 15}
                                SectionHeader {
                                    level: 2
                                    title: "Annual Leak Frequencies"
                                    rWidth: barWidth
                                    bottomPad: 5
                                }
                                DataTable {
                                    id: componentLeakTable
                                    tableW: 800
                                    tableH: 40 + 14 * 25
                                    nCols: 7
                                    allowSort: true
                                    tableViewRef.columnWidthProvider: function (column) {
                                        if (column === 0) return 180;
                                        if (column === 1) return 80;
                                        return 108;
                                    }
                                    headers: ["Component", "Quantity", "0.01%", "0.1%", "1%", "10%", "100%"]
                                    keys: ['name', 'quantity', 'd01', 'd1', '1', '10', '100']
                                    dataSourceCallback: function() { return pyform.qra_component_leak_data; }
                                    tableModelRef: componentLeakModel
                                    tableViewRef.model: TableModel {
                                        id: componentLeakModel
                                        TableModelColumn { display: "name" }
                                        TableModelColumn { display: "quantity" }
                                        TableModelColumn { display: "d01" }
                                        TableModelColumn { display: "d1" }
                                        TableModelColumn { display: "1" }
                                        TableModelColumn { display: "10" }
                                        TableModelColumn { display: "100" }
                                    }
                                }

                                // Only shown when a release frequency was entered directly.
                                // Left out entirely otherwise, rather than printing five
                                // rows that all say the fault tree supplied the number.
                                VSpacer { height: leakOverrideTable.visible ? 15 : 0 }
                                SectionHeader {
                                    level: 2
                                    title: "Release Frequency Overrides"
                                    rWidth: barWidth
                                    bottomPad: 5
                                    visible: leakOverrideTable.visible
                                }
                                DataTable {
                                    id: leakOverrideTable
                                    visible: rowCount > 0
                                    property int rowCount: pyform ? JSON.parse(pyform.qra_leak_override_data).length : 0
                                    tableW: 400
                                    tableH: 40 + Math.max(rowCount, 1) * 25
                                    nCols: 2
                                    allowSort: false
                                    tableViewRef.columnWidthProvider: function (column) { return column === 0 ? 140 : 260; }
                                    headers: ["Leak Size", "Annual Frequency"]
                                    keys: ['size', 'frequency']
                                    dataSourceCallback: function() { return pyform.qra_leak_override_data; }
                                    tableModelRef: leakOverrideModel
                                    tableViewRef.model: TableModel {
                                        id: leakOverrideModel
                                        TableModelColumn { display: "size" }
                                        TableModelColumn { display: "frequency" }
                                    }
                                }

                                VSpacer {height: 15}
                                SectionHeader {
                                    level: 2
                                    title: "Dispenser Failure Probabilities"
                                    rWidth: barWidth
                                    bottomPad: 5
                                }
                                DataTable {
                                    id: failureTable
                                    tableW: 560
                                    tableH: 40 + 9 * 25
                                    nCols: 2
                                    allowSort: true
                                    tableViewRef.columnWidthProvider: function (column) { return column === 0 ? 340 : 220; }
                                    headers: ["Failure", "Probability"]
                                    keys: ['name', 'probability']
                                    dataSourceCallback: function() { return pyform.qra_failure_data; }
                                    tableModelRef: failureModel
                                    tableViewRef.model: TableModel {
                                        id: failureModel
                                        TableModelColumn { display: "name" }
                                        TableModelColumn { display: "probability" }
                                    }
                                }

                                VSpacer {height: 15}
                                SectionHeader {
                                    level: 2
                                    title: "Consequence Models"
                                    rWidth: barWidth
                                    bottomPad: 5
                                }
                                Row {
                                    spacing: 20
                                    Column {
                                        width: 275
                                        ResultParamText { id: overp_method; width: parent.width }
                                        ResultParamText { id: tnt_factor; width: parent.width }
                                        ResultParamText { id: mach_speed; width: parent.width }
                                    }
                                    Column {
                                        width: 275
                                        ResultParamText { id: thermal_probit; width: parent.width }
                                        ResultParamText { id: exposure_t; width: parent.width }
                                    }
                                    Column {
                                        width: 275
                                        ResultParamText { id: overp_probit; width: parent.width }
                                    }
                                }

                                // The surface a cryogenic release pools on. The backend
                                // reads it only when a pooling ignition probability is
                                // nonzero, so it is stated only where it applies.
                                VSpacer { height: poolSurfaceRow.visible ? 12 : 0 }
                                SectionHeader {
                                    level: 2
                                    title: "Pool Surface"
                                    rWidth: barWidth
                                    bottomPad: 5
                                    visible: poolSurfaceRow.visible
                                }
                                Row {
                                    id: poolSurfaceRow
                                    visible: pyform ? pyform.qra_pooling_relevant : false
                                    spacing: 20
                                    Column {
                                        width: 275
                                        ResultParamText { id: qra_pool_conductivity; width: parent.width }
                                    }
                                    Column {
                                        width: 275
                                        ResultParamText { id: qra_pool_diffusivity; width: parent.width }
                                    }
                                    Column {
                                        width: 275
                                        ResultParamText { id: qra_pool_t_init; width: parent.width }
                                    }
                                }

                                VSpacer {
                                    height: 15
                                }

                                SectionHeader {
                                    level: 2
                                    title: "Ignition Probabilities"
                                    rWidth: barWidth
                                    bottomPad: 5
                                }
                                DataTable {
                                    id: ignitionTable
                                    // The pooling column only applies to a liquid-phase analysis; it
                                    // collapses to zero width otherwise.
                                    property bool poolingRelevant: pyform ? pyform.qra_pooling_relevant : false
                                    // Sized to the bands the analysis had rather than to
                                    // a fixed eight rows: the form lets a user add or
                                    // remove them, so three is a starting point, not a
                                    // count to lay out against.
                                    property int bandCount: nRows
                                    tableW: poolingRelevant ? 640 : 480;
                                    tableH: 40 + Math.max(bandCount, 1) * 25;
                                    nCols: poolingRelevant ? 4 : 3;
                                    allowSort: false
                                    tableViewRef.columnWidthProvider: function (column) {
                                        if (column === 3) return poolingRelevant ? 160 : 0;
                                        return 160;
                                    }
                                    headers: [
                                        "Release Rate (kg/s)",
                                        "Immediate Ignition Probability",
                                        "Delayed Ignition Probability",
                                        poolingRelevant ? "Pooling Ignition Probability" : "",
                                    ]
                                    keys: ['rate', 'immed', 'delay', 'pooling']
                                    dataSourceCallback: function() { return pyform.qra_ignition_data; };
                                    tableModelRef: ignitionModel
                                    tableViewRef.model: TableModel {
                                        id: ignitionModel
                                        TableModelColumn { display: "rate" }
                                        TableModelColumn { display: "immed" }
                                        TableModelColumn { display: "delay" }
                                        TableModelColumn { display: "pooling" }
                                    }
                                }

                                VSpacer {
                                    height: 15
                                }
                            }

                        }
                    }

                    // ===== Tab 1: Risk =====
                    Flickable {
                        id: riskScroll
                        clip: true
                        contentHeight: riskCol.height + 15
                        contentWidth: width
                        boundsBehavior: Flickable.StopAtBounds
                        boundsMovement: Flickable.FollowBoundsBehavior
                        flickDeceleration: 15000
                        ScrollMouseArea { container: riskScroll }
                        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                        Column {
                            id: riskCol
                            width: riskScroll.width
                            spacing: 10

                                ResultParamText { id: pll; width: parent.width }
                                ResultParamText { id: far; width: parent.width }
                                ResultParamText { id: air; objectName: "qraIndividualRisk"; width: parent.width }

                                Item {
                                    height: 20; width: 1
                                }

                                QraRiskContent {
                                    eventFrequencyHeader: "Annual Event Frequency"
                                    width: parent.width
                                    pyform: resultPage.pyform
                                    sectionW: resultPage.sectionW
                                    scenarioRankingData: resultPage.scenarioRankingData
                                    leakFrequencyData: resultPage.leakFrequencyData
                                    outcomeProbabilityData: resultPage.outcomeProbabilityData
                                    componentLeakData: resultPage.componentLeakData
                                }

                        }
                    }

                    // ===== Tab 2: Effects =====
                    Flickable {
                        id: effectsScroll
                        clip: true
                        contentHeight: effectsLoader.height + 15
                        contentWidth: width
                        boundsBehavior: Flickable.StopAtBounds
                        boundsMovement: Flickable.FollowBoundsBehavior
                        flickDeceleration: 15000
                        ScrollMouseArea { container: effectsScroll }
                        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                        // This tab is the expensive half of the page: five sections, ten
                        // charts, and twenty-five plot images that each have to be decoded,
                        // while the modal opens on Risk. Building it eagerly would spend
                        // all of that on a tab nobody is looking at and land the wait on
                        // the click that opened the results, so it is built the first time
                        // the tab is actually opened, and kept from then on.
                        onVisibleChanged: if (visible) effectsLoader.active = true;

                        Loader {
                            id: effectsLoader
                            active: false
                            // The Loader is the sole owner of the loaded item's width.
                            width: effectsScroll.width
                            sourceComponent: effectsTab
                            onLoaded: refreshEffects()
                        }
                    }
                }
            }
        }
    }

    Component {
        id: effectsTab

        QraEffectsContent {
            pyform: resultPage.pyform
            sectionW: resultPage.sectionW
        }
    }

}
