/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 *
 * Interaction tests for DenseComboBox, NumPairParamField, and Section.
 *
 * Run with: python run_qml_tests.py --test test_misc_components.qml
 */
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material 2.12
import QtQuick.Layouts
import QtQuick.Window

import "../../ui/components"
import "../../ui/parameters"
import "."  // For Globals singleton

ApplicationWindow {
    id: root
    width: 900
    height: 700
    visible: true
    title: "Misc Components Test Suite"
    color: "#f0f0f0"

    // ==================== Global Properties (from Globals singleton) ====================
    property string color_primary: Globals.color_primary
    property color color_danger: Globals.color_danger
    property color color_danger_bg: Globals.color_danger_bg
    property color color_info: Globals.color_info
    property color color_warning: Globals.color_warning
    property string color_disabled: "#BDBDBD"
    property color headerColor: "#919191"

    property int labelFontSize: Globals.labelFontSize
    property int inputTopLabelFontSize: Globals.inputTopLabelFontSize

    property int paramLabelWidth: Globals.paramLabelWidth
    property int shortInputW: Globals.shortInputW
    property int medInputW: Globals.medInputW
    property int longInputW: Globals.longInputW
    property int defaultSelectorW: Globals.defaultSelectorW
    property int defaultInputW: Globals.defaultInputW
    property int uncertaintyInputW: Globals.uncertaintyInputW
    property int distributionInputW: Globals.distributionInputW

    property int inputFieldHeight: 32
    property int inputFieldPadding: 5
    property int paramRowHeight: 34
    property int paramRowErrorHeight: 60
    property int choiceRowHeight: 34

    // ==================== Test State ====================
    property int testsRun: 0
    property int testsPassed: 0
    property int testsFailed: 0
    property bool testsComplete: false
    property var testLog: []
    property int currentTestIndex: 0
    property var testFunctions: []

    // ==================== Components Under Test ====================
    ColumnLayout {
        id: fieldsContainer
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.margins: 20
        spacing: 10

        DenseComboBox {
            id: denseCombo
            // Production-shaped model: a Python list of unit strings (plain JS arrays do not
            // expose the "display" role DenseComboBox's textRole relies on).
            model: tester && tester.num_field ? tester.num_field.unit_choices : null
        }

        DenseComboBox {
            id: denseComboStr
            // Regression fixture: a plain JS string-array model. textRole "display" yields
            // an empty displayText for bare strings, so the contentItem must fall back to
            // indexing the model. This is the model shape the app distribution selectors use.
            model: ["alpha", "bravo", "charlie"]
            currentIndex: 1
        }

        // Standalone numeric input (not param-bound); exercises its value API directly.
        NumInput { id: bnfFloat; val: 12.5 }
        NumInput { id: bnfInt; isInt: true; min: 1; val: 3 }
        NumInput { id: bnfNull; nullable: true; min: 0 }

        Loader {
            id: pairFieldLoader
            active: tester !== null && tester.num_field !== null && tester.num_field2 !== null
            sourceComponent: NumPairParamField {
                param1: tester ? tester.num_field : null
                param2: tester ? tester.num_field2 : null
                labelText: "Pressure range"
            }
        }

        Section {
            id: closedSection
            title: "Closed section"
            w: 500
            collapsible: true
        }

        Section {
            id: openSection
            title: "Open section"
            w: 500
            collapsible: true
            startOpen: true

            Text {
                id: sectionContent
                text: "Section body content"
            }
        }

        Section {
            id: plainSection
            title: "Plain section"
            w: 500

            Text {
                id: plainContent
                text: "Always visible"
            }
        }

        Section {
            id: cardSection
            title: "Card section"
            w: 500
            card: true
        }
    }

    // ==================== Test Utilities ====================

    function log(msg) {
        testLog.push(msg);
        testLog = testLog;
        console.log(msg);
    }

    function assert(condition, message) {
        testsRun++;
        if (condition) {
            testsPassed++;
            log("  PASS: " + message);
            return true;
        } else {
            testsFailed++;
            log("  FAIL: " + message);
            return false;
        }
    }

    function assertEqual(actual, expected, message) {
        let pass = actual === expected;
        if (!pass) {
            return assert(false, message + " (expected: " + expected + ", got: " + actual + ")");
        }
        return assert(true, message);
    }

    // ==================== Test Runner ====================

    Timer {
        id: testRunner
        interval: 150
        repeat: true
        onTriggered: runNextTest()
    }

    function startTests() {
        testsRun = 0;
        testsPassed = 0;
        testsFailed = 0;
        testLog = [];
        currentTestIndex = 0;

        testFunctions = [
            test_combo_01_creation,
            test_combo_02_selection,
            test_combo_03_error_flag,
            test_combo_04_string_array_renders,
            test_bnf_01_float_binding,
            test_bnf_02_int_binding,
            test_bnf_03_nullable_commit,
            test_pair_01_creation,
            test_pair_02_params_bound,
            test_pair_03_value_change,
            test_pair_04_refresh,
            test_section_01_closed_by_default,
            test_section_02_toggle_expands,
            test_section_03_expanded_height,
            test_section_04_start_open,
            test_section_05_content_is_a_child,
            test_section_06_plain_is_always_open,
            test_section_07_card_surface,
        ];

        testRunner.start();
    }

    function runNextTest() {
        if (currentTestIndex >= testFunctions.length) {
            testRunner.stop();
            finishTests();
            return;
        }

        try {
            testFunctions[currentTestIndex]();
        } catch (e) {
            log("  EXCEPTION: " + e);
            testsFailed++;
            testsRun++;
        }

        currentTestIndex++;
    }

    function finishTests() {
        log("");
        log("========================================");
        log("Final Results: " + testsPassed + "/" + testsRun + " tests passed");
        if (testsFailed > 0) {
            log("FAILURES: " + testsFailed);
        }
        log("========================================");
        testsComplete = true;
    }

    Component.onCompleted: {
        tester.create_pressure_field_pair();
        startTestsTimer.start();
    }

    Timer {
        id: startTestsTimer
        interval: 500
        repeat: false
        onTriggered: startTests()
    }

    // ==================== DenseComboBox Tests ====================

    function test_combo_01_creation() {
        log("Test: DenseComboBox creation");
        assert(denseCombo.count >= 2, "Has at least 2 unit entries");
        assertEqual(denseCombo.currentIndex, 0, "Starts at index 0");
        assert(denseCombo.displayText.length > 0, "Displays first entry");
    }

    function test_combo_02_selection() {
        log("Test: DenseComboBox selection");
        let first = denseCombo.displayText;
        denseCombo.currentIndex = 1;
        assert(denseCombo.displayText.length > 0 && denseCombo.displayText !== first,
               "Display changes with selection");
        denseCombo.currentIndex = 0;
    }

    function test_combo_03_error_flag() {
        log("Test: DenseComboBox error flag");
        denseCombo.hasError = true;
        assertEqual(denseCombo.hasError, true, "hasError set");
        denseCombo.hasError = false;
        assertEqual(denseCombo.hasError, false, "hasError cleared");
    }

    function test_combo_04_string_array_renders() {
        log("Test: DenseComboBox renders a plain string-array model");
        // Regression guard: bare string arrays give an empty displayText, so the
        // selected label comes from the contentItem's model-indexing fallback.
        assertEqual(denseComboStr.contentItem.text, "bravo", "String-array item renders (index 1)");
        denseComboStr.currentIndex = 2;
        assertEqual(denseComboStr.contentItem.text, "charlie", "Renders after selection change");
        denseComboStr.currentIndex = 1;
    }

    // ==================== NumInput Tests ====================

    function test_bnf_01_float_binding() {
        log("Test: NumInput float value binds to text");
        assertEqual("" + bnfFloat.text, "12.5", "text reflects val");
        bnfFloat.val = 7;
        assertEqual("" + bnfFloat.text, "7", "text updates when val changes");
    }

    function test_bnf_02_int_binding() {
        log("Test: NumInput integer value binds to text");
        assertEqual("" + bnfInt.text, "3", "int text reflects val");
    }

    function test_bnf_03_nullable_commit() {
        log("Test: NumInput nullable value handling");
        bnfNull.text = "";
        bnfNull.commit();
        assert(bnfNull.isNull === true, "blank input -> isNull");

        bnfNull.text = "5.5";
        bnfNull.commit();
        assert(bnfNull.isNull === false, "valid input -> not null");
        assert(Math.abs(bnfNull.value - 5.5) < 0.001, "value stored (got " + bnfNull.value + ")");

        bnfNull.text = "-3";   // below min 0 with useLimits (default true)
        bnfNull.commit();
        assert(bnfNull.isNull === false, "out-of-range input rejected -> previous value kept");
        assert(Math.abs(bnfNull.value - 5.5) < 0.001, "previous value intact (got " + bnfNull.value + ")");
        assertEqual("" + bnfNull.text, "5.5", "box shows the value it kept");
    }

    // ==================== NumPairParamField Tests ====================

    function test_pair_01_creation() {
        log("Test: NumPairParamField creation");
        assert(pairFieldLoader.item !== null, "Field created with both params");
        assertEqual(pairFieldLoader.item.labelText, "Pressure range", "Label text set");
    }

    function test_pair_02_params_bound() {
        log("Test: NumPairParamField params bound");
        assertEqual(pairFieldLoader.item.param1.value, 50.0, "param1 value bound");
        assertEqual(pairFieldLoader.item.param2.value, 75.0, "param2 value bound");
    }

    function test_pair_03_value_change() {
        log("Test: NumPairParamField model value change");
        tester.set_num_value("25.0");
        tester.set_num2_value("90.0");
        assertEqual(pairFieldLoader.item.param1.value, 25.0, "param1 follows model");
        assertEqual(pairFieldLoader.item.param2.value, 90.0, "param2 follows model");
    }

    function test_pair_04_refresh() {
        log("Test: NumPairParamField refresh");
        // Regression guard for the refreshLims/refreshLimits mismatch: refresh() re-reads
        // both inputs' limits and must not throw.
        pairFieldLoader.item.refresh();
        assert(true, "refresh() did not throw");
    }

    // ==================== Section Tests ====================

    function test_section_01_closed_by_default() {
        log("Test: collapsible Section closed by default");
        assertEqual(closedSection.expanded, false, "Starts collapsed");
        assertEqual(closedSection.height, closedSection.closedH, "Collapsed height is closedH");
    }

    function test_section_02_toggle_expands() {
        log("Test: Section toggle");
        closedSection.toggleDisplay();
        assertEqual(closedSection.expanded, true, "Expanded after toggle");
    }

    function test_section_03_expanded_height() {
        log("Test: Section expanded height");
        // Runs one timer tick (150 ms) after the toggle, past the 100 ms height Behavior.
        assert(closedSection.height > closedSection.closedH, "Height grew past closedH");
        closedSection.toggleDisplay();
    }

    function test_section_04_start_open() {
        log("Test: Section startOpen");
        assertEqual(openSection.expanded, true, "startOpen section is expanded");
    }

    function test_section_05_content_is_a_child() {
        log("Test: Section default content property");
        // Rows are the section's children now - no `parent: x.containerRef` reparenting.
        assertEqual(sectionContent.parent, openSection.containerRef, "Content lands in the column");
        assert(openSection.height > openSection.closedH, "Open section sized to content");
    }

    function test_section_06_plain_is_always_open() {
        log("Test: non-collapsible Section");
        // A plain section has no collapse state to get stuck in, and no chevron.
        assertEqual(plainSection.expanded, true, "Plain section is open");
        assertEqual(plainSection.btnRef.visible, false, "No chevron on a plain section");
        plainSection.toggleDisplay();
        assertEqual(plainSection.expanded, true, "toggleDisplay cannot collapse a plain section");
        assertEqual(plainContent.parent, plainSection.containerRef, "Content lands in the column");
    }

    function test_section_07_card_surface() {
        log("Test: Section card");
        // The card is what makes a section read as one unit: filled, bordered, no title rule.
        assertEqual(cardSection.card, true, "card set");
        assertEqual(cardSection.surfaceRef.border.width, 1, "Card draws a border");
        assertEqual(cardSection.showRule, false, "A card needs no rule under its title");
        assert(cardSection.contentPad > 0, "Card pads its rows off the border");
    }
}
