/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 *
 * Component gallery window: every hygu component in its states, grouped by category.
 * Launched via `python -m hygu.gallery` (see __main__.py, which supplies the style-token
 * context properties and the g_* stub form fields).
 */
import QtQuick
import QtQuick.Controls 2.12
import QtQuick.Layouts
import QtQuick.Controls.Material 2.12
import Qt.labs.qmlmodels

import "../ui/components"
import "../ui/components/buttons"
import "../ui/parameters"
import "../ui/pages"
import "../ui"
import hygu.classes


ApplicationWindow {
    id: win
    visible: true
    width: 1280
    height: 920
    title: "hygu component gallery"
    Material.theme: Material.Light
    Material.accent: Material.Blue

    header: TabBar {
        id: bar
        TabButton { text: "Parameters" }
        TabButton { text: "Text && Headers" }
        TabButton { text: "Buttons" }
        TabButton { text: "Misc && Popups" }
    }

    // One gallery entry: dim monospace caption above the live component(s).
    component Demo: ColumnLayout {
        property string label
        default property alias content: inner.data
        spacing: 2
        Layout.fillWidth: true
        Text { text: label; font.pixelSize: 10; opacity: 0.55; font.family: "Courier" }
        ColumnLayout { id: inner; spacing: 4 }
        Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: "#e0e0e0"; opacity: 0.6 }
    }

    component GalleryPage: Flickable {
        default property alias content: pageCol.data
        contentHeight: pageCol.height + 40
        clip: true
        ScrollBar.vertical: ScrollBar {}
        ColumnLayout {
            id: pageCol
            x: 24
            y: 16
            width: 960
            spacing: 12
        }
    }

    StackLayout {
        anchors.fill: parent
        currentIndex: bar.currentIndex

        // ==================== Parameters ====================
        GalleryPage {
            Demo { label: "FloatParamField — normal"
                FloatParamField { param: g_num; tipText: "A float parameter with unit selector" } }
            Demo { label: "FloatParamField — error"
                FloatParamField { param: g_num; hasError: true; errorMsg: "Value must be between 0 and 100" } }
            Demo { label: "FloatParamField — disabled"
                FloatParamField { param: g_num; enabled: false; opacity: 0.5 } }
            Demo { label: "FloatParamField — long label, long value (label overflows its fixed row height)"
                // Extra-tall host so the overflow stays inside this entry.
                Item { implicitWidth: 700; implicitHeight: 130
                    FloatParamField { param: g_num_long; anchors.verticalCenter: parent.verticalCenter } } }
            Demo { label: "FloatParamField { nullable: true } — null value"
                FloatParamField { param: g_num_null; nullable: true } }
            Demo { label: "NumPairParamField"
                NumPairParamField { param1: g_num; param2: g_num2; labelText: "Value pair" } }
            Demo { label: "NumListParamField"
                NumListParamField { param: g_numlist } }
            Demo { label: "IntParamField"
                IntParamField { param: g_int } }
            Demo { label: "StringParamField — normal / long value"
                StringParamField { param: g_string }
                StringParamField { param: g_string_long } }
            Demo { label: "BoolParamField"
                BoolParamField { param: g_bool } }
            Demo { label: "ChoiceParamField"
                ChoiceParamField { param: g_choice } }
            Demo { label: "UncertainParamField — deterministic / normal / lognormal"
                UncertainParamField { param: g_unc_det }
                UncertainParamField { param: g_unc_nor }
                UncertainParamField { param: g_unc_log } }
            Demo { label: "ReadOnlyParamField"
                ReadOnlyParamField { param: g_readonly } }
            Demo { label: "FileSelector"
                FileSelector { param: g_file } }
            Demo { label: "DirectorySelector"
                DirectorySelector { param: g_dir } }
            Demo { label: "DenseComboBox"
                DenseComboBox { model: ["m", "mm", "in"] } }
            Demo { label: "Inner inputs — DoubleTextInput (plain / nullable) / StringTextField / IntNullableParamInput"
                RowLayout {
                    spacing: 8
                    DoubleTextInput { field: 'value' }
                    DoubleTextInput { field: 'value'; nullable: true }
                    StringTextField { field: 'value' }
                    IntNullableParamInput { }
                } }
            Demo { label: "Input states (shared InputBackground) — normal / error / read-only"
                RowLayout {
                    spacing: 8
                    DoubleTextInput { field: 'value' }
                    DoubleTextInput { field: 'value'; hasError: true }
                    StringTextField { field: 'value'; readOnly: true }
                } }
            Demo { label: "NumInput — standalone float / int / nullable"
                RowLayout {
                    spacing: 8
                    NumInput { val: 12.5; tipText: "Float value" }
                    NumInput { isInt: true; val: 3; min: 1; tipText: "Integer value" }
                    NumInput { nullable: true; min: 0; tipText: "Nullable — blank is allowed" }
                } }
            Demo { label: "PointVerticalField"
                PointVerticalField { } }
        }

        // ==================== Text & Headers ====================
        GalleryPage {
            Demo { label: "SectionHeader — level 1 / 2 / 3 + SubSectionHeader (H4)"
                SectionHeader { title: "Section header (level 1)"; level: 1; rWidth: 600 }
                SectionHeader { title: "Section header (level 2)"; level: 2; rWidth: 600 }
                SectionHeader { title: "Section header (level 3)"; level: 3; rWidth: 600 }
                SubSectionHeader { title: "Subsection header (H4)" } }
            Demo { label: "Section — plain / card / collapsible (closed) / collapsible + card"
                Section {
                    title: "Plain section"; w: 600; level: 2
                    Text { text: "Rows are the section's children" }
                }
                Section {
                    title: "Card section"; w: 600; level: 2; card: true
                    Text { text: "Grouped in a subtle surface" }
                }
                Section { title: "Collapsible section"; w: 600; level: 2; collapsible: true; iconSrc: 'gear-solid'
                    Text { text: "Hidden until the chevron is clicked" }
                }
                Section {
                    title: "Collapsible card"; w: 600; level: 2; collapsible: true; card: true; startOpen: true
                    Text { text: "Open, carded, and collapsible" }
                } }
            Demo { label: "AlertPill (Alert, pill) — level 0 (error) / 2 (info) / 3 (warning); long text wraps"
                AlertPill { msg: "Something went wrong"; level: 0 }
                AlertPill { msg: "For your information"; level: 2 }
                AlertPill { msg: "Proceed with caution"; level: 3 }
                AlertPill { level: 0
                    msg: "A long validation message that used to be truncated at two lines and is now wrapped in full so the user can read every word of it." } }
            Demo { label: "InlineAlert (Alert, inline) — param validation alert, indented past the label"
                InlineAlert { message: "Value must be between 0 and 100" } }
            Demo { label: "Alert — pill, no indent (selector / banner dress)"
                Alert { level: 3; message: "Directory is not writable" } }
            Demo { label: "BodyText — caption (italic) / paragraph (rich, wrapped) — and LeadText"
                BodyText { italic: true; text: "A caption" }
                LeadText { text: "Lead text introducing a section of the page." }
                BodyText { rich: true; w: 600; text: "A paragraph of <b>body text</b>, wrapped inside the width it is given." }
                BodyText { italic: true; text: "Description text that accompanies an H3 header." } }
            Demo { label: "InputLabel / InputTopLabel"
                InputLabel { text: "Input label"; w: 140 }
                InputTopLabel { text: "Top label" } }
            Demo { label: "ParamLabel — hover to show the tooltip (used for every parameter label)"
                ParamLabel { text: "Parameter label"; tipText: "Help text shown while hovering the label" } }
            Demo { label: "ReadOnlyText / ResultParamText"
                ReadOnlyText { field: 'value' }
                ResultParamText { text: "Result: 42.0 m"; tipText: "A computed result" } }
        }

        // ==================== Buttons ====================
        // BasicButton, IconButton, and IconTextButton size from parent.height, and TextButton
        // is fixed 40x50, so each gets a fixed-size host the way app rows provide one.
        GalleryPage {
            Demo { label: "IconTextButton (text-only, minWidth) — normal / disabled"
                Row {
                    spacing: 12
                    Item { width: 110; height: 42
                        IconTextButton { btnText: "Basic"; minWidth: 100; tooltip: "Text-only button" } }
                    Item { width: 110; height: 42
                        IconTextButton { btnText: "Disabled"; minWidth: 100; enabled: false } }
                } }
            Demo { label: "IconTextButton (text-only) / ScrollButton (flat icon, section jump)"
                Row {
                    spacing: 12
                    Item { width: 130; height: 50
                        IconTextButton { anchors.centerIn: parent; btnText: "Text only"; tooltip: "A text-only button" } }
                    Item { width: 130; height: 50
                        ScrollButton { anchors.centerIn: parent; iconSrc: "arrow-down-solid" } }
                } }
            Demo { label: "IconButton — raised / flat, normal / disabled"
                Row {
                    spacing: 12
                    Item { width: 48; height: 42
                        IconButton { img: 'gear-solid'; tooltip: "Icon button" } }
                    Item { width: 48; height: 42
                        IconButton { img: 'gear-solid'; enabled: false } }
                    Item { width: 48; height: 42
                        IconButton { flat: true; anchors.centerIn: parent; img: 'gear-solid'; tooltip: "Flat icon button" } }
                    Item { width: 48; height: 42
                        IconButton { flat: true; anchors.centerIn: parent; img: 'gear-solid'; enabled: false } }
                } }
            Demo { label: "IconTextButton — normal / disabled"
                Row {
                    spacing: 12
                    Item { width: 140; height: 42
                        IconTextButton { btnText: "Icon + text"; img: 'arrow-right-solid'; tooltip: "Icon-and-text button" } }
                    Item { width: 140; height: 42
                        IconTextButton { btnText: "Disabled"; img: 'arrow-right-solid'; enabled: false } }
                } }
            Demo { label: "PrimaryButton — accent CTA (blue / blue-grey)"
                Row {
                    spacing: 12
                    Item { width: 140; height: 48
                        PrimaryButton { anchors.centerIn: parent; btnText: "Analyze" } }
                    Item { width: 140; height: 48
                        PrimaryButton { anchors.centerIn: parent; btnText: "Calculate"; accent: Material.color(Material.BlueGrey) } }
                } }
            Demo { label: "SideMenuButton — item / active (accent bar + tint) / compact sub-item (hyram left-nav; size from parent.width)"
                Row {
                    spacing: 12
                    Item { width: 170; height: 72
                        SideMenuButton { btnText: "Analysis"; img: 'gear-solid' } }
                    Item { width: 170; height: 72
                        SideMenuButton { btnText: "Results"; img: 'chart-simple-solid'; active: true } }
                    Item { width: 150; height: 26
                        SideMenuButton { btnText: "Sub-item"; img: 'chevron-right-solid'; compact: true } }
                } }
        }

        // ==================== Misc & Popups ====================
        GalleryPage {
            Demo { label: "AppIcon"
                RowLayout {
                    AppIcon { source: 'circle-exclamation-solid'; iconColor: Globals.color_danger }
                    AppIcon { source: 'gear-solid'; iconColor: Globals.color_primary }
                    AppIcon { source: 'check-solid'; iconColor: Globals.color_success }
                } }
            Demo { label: "DataTable"
                DataTable {
                    objectName: "galleryDataTable"
                    tableW: 460; tableH: 220; nCols: 3
                    headers: ["Alpha", "Beta", "Gamma"]
                    keys: ["a", "b", "c"]
                    // How many times the table has gone back to its source. Sorting must
                    // not: the rows have not changed, only their order.
                    property int sourceReads: 0
                    property string sourceRowsJson: ""
                    // Deliberately out of order in every column, so clicking a header
                    // visibly reorders the rows (and so the table's regression test can
                    // tell a sort that ran from one that was skipped).
                    dataSourceCallback: function() {
                        sourceReads++;
                        if (sourceRowsJson !== "") return sourceRowsJson;
                        return JSON.stringify([{a: "7", b: 2.0, c: 6.0},
                                               {a: "1", b: 8.0, c: 3.0},
                                               {a: "4", b: 5.0, c: 9.0}]);
                    }
                    tableModelRef: galleryTableModel
                    tableViewRef.model: TableModel {
                        id: galleryTableModel
                        TableModelColumn { display: "a" }
                        TableModelColumn { display: "b" }
                        TableModelColumn { display: "c" }
                    }
                } }
            Demo { label: "QueueItem"
                QueueItem { fm: g_queue_fm; width: 700; height: 60 } }
            Demo { label: "DevBorder — debug overlay"
                Item {
                    implicitWidth: 200; implicitHeight: 40
                    DevBorder { anchors.fill: parent } } }
            Demo { label: "Popups — MessageDialog / ImagePopup / AboutPage / HelpPopup"
                Row {
                    spacing: 12
                    Item { width: 150; height: 50
                        IconTextButton { anchors.centerIn: parent; btnText: "Message popup"; onClicked: msgPopup.open() } }
                    Item { width: 130; height: 50
                        IconTextButton { anchors.centerIn: parent; btnText: "About page"; onClicked: aboutPopup.open() } }
                    Item { width: 130; height: 50
                        IconTextButton { anchors.centerIn: parent; btnText: "Modal card"; onClicked: gModalCard.open() } }
                    HelpPopup {
                        id: gbtnPopup
                        img: 'circle-question-solid'
                        tipText: "HelpPopup: click to open its content popup"
                        Text { parent: gbtnPopup.contentRef; text: "HelpPopup content" }
                    }
                } }
        }
    }

    MessageDialog {
        id: msgPopup
        header: "A small message popup"
        content: "Body text of the message popup."
        isCentered: true
    }

    AboutPage {
        id: aboutPopup
        heading: "hygu component gallery"
        urlDescrip: "hygu on Sandia GitLab"
        url: "https://gitlab.sandia.gov/casims/hygu"
    }

    ModalCard {
        id: gModalCard
        title: "Modal card"
        width: 420
        height: 220
        ColumnLayout {
            anchors.fill: parent
            spacing: 8
            Text {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                font.pixelSize: Globals.contentFontSize
                text: "Shared dialog surface: overlay-centered, rounded, elevated, with an "
                      + "optional title and close button. Content fills the padded region."
            }
            Item { Layout.fillHeight: true }
            PrimaryButton {
                Layout.alignment: Qt.AlignRight
                btnText: "Close"
                onClicked: gModalCard.close()
            }
        }
    }
}
