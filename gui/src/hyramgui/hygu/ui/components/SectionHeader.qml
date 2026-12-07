/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick 2.12
import QtQuick.Layouts
import QtQuick.Controls.Material 2.12
import "../"


// One section header for the H1-H3 scale, selected by `level` (1..3):
//   level 1 - page/section title: larger, 2px underline, optional leading icon
//   level 2 - subsection title: lighter, 1px underline
//   level 3 - small uppercase label, no underline
// The level sets the styling defaults; any individual property (fontSizePx, rWidth,
// topPad, ...) may still be overridden per instance.
Column {
    id: root
    property string title;
    property int level: 1;  // 1 = title, 2 = subsection, 3 = uppercase label
    property alias titleRef: titleRow.titleRef;
    property alias titleRowRef: titleRow;
    property alias rectRef: rectId;
    property int rWidth: Globals.sectionW;
    property int bottomPad: 6;
    // Full gap for a section, half for a sub-section, a quarter for a small label, so the
    // space above a heading tracks its rank.
    property int topPad: level === 1 ? Globals.sectionGap
                                     : (level === 2 ? Globals.sectionGap / 2
                                                    : Globals.sectionGap / 4);
    // PIXELS. Derived from the level; override only to leave the type scale on purpose.
    property int fontSizePx: level === 1 ? Globals.fontH1 : (level === 2 ? Globals.fontH2 : Globals.fontH3);
    property int hAlign: Text.AlignLeft;
    property string iconSrc: "";

    // Level 3 is an uppercase label with no rule; levels 1-2 carry an underline.
    readonly property bool _uppercase: level === 3;
    readonly property bool _showRule: level !== 3;

    // Padding works in both Layout and plain Column parents.
    topPadding: topPad
    // Clearance between the title row and its underline (a full-height leading icon
    // otherwise sits directly on the rule), and below the whole header.
    spacing: Globals.spaceXs
    bottomPadding: bottomPad

    SectionTitle {
        id: titleRow
        title: root.title
        iconSrc: root.iconSrc
        fontSizePx: root.fontSizePx
        hAlign: root.hAlign
        uppercase: root._uppercase
        textOpacity: root._uppercase ? 0.85 : 1.0
    }

    Rectangle {
        id: rectId
        visible: root._showRule
        width: rWidth
        height: root._showRule ? (level === 1 ? 2 : 1) : 0
        color: Globals.color_accent
        opacity: level === 1 ? 0.4 : 0.3
    }
}
