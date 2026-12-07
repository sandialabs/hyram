/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import QtQuick.Window
import QtQuick.Controls.Material

import hygu.classes
import "buttons"
import "../"


// A titled group of rows: the one section component.
//
// A section is a real container - its rows are its children, not siblings that happen to
// follow a heading - so it can carry a surface (`card`), collapse (`collapsible`), and own
// the vertical rhythm around itself instead of leaving it to each call site.
//
//   Section { title: "Fuel"; card: true;  FloatParamField {...} FloatParamField {...} }
//   Section { title: "Advanced..."; collapsible: true; ... }
//
// The title is a plain SectionHeader, so a collapsible section and a flat one of the same
// `level` read identically. Use SectionHeader on its own only for a heading with no rows to
// group under it.
Item {
    id: root

    // Rows go here: they are the section's children.
    default property alias content: container.data
    // Lazily build expensive rows on first expansion and retain them afterward.
    //
    //   Section { collapsible: true; title: "..."; deferredContent: Component { ColumnLayout {...} } }
    //
    // Ids and functions from the enclosing file remain in scope in the Component.
    property Component deferredContent: null;
    property alias containerRef: container;
    property alias btnRef: toggleBtn;
    property alias headerRef: header;
    property alias surfaceRef: surface;

    property string title;
    property int level: 1;  // 1 = title, 2 = subsection, 3 = uppercase label
    property string iconSrc: "";
    // The width the section wants. It is a FLOOR, not a cap: a section grows to whatever its
    // widest row needs, so carding a group of rows can never clip them. Give it the room the
    // page has (`w: paramContainer.width - 20`) and let it take more only if a row demands it;
    // the form scrolls sideways if the page cannot give it.
    property int w: 400;
    // A ceiling on that growth, for a section whose content is wider than any page can show
    // (a wide diagram, a many-column table). 0 means no ceiling. The content is clipped at
    // the ceiling, so prefer letting the form scroll sideways over setting one.
    property int maxW: 0;
    // What the rows actually need, borders and padding included. This is the section's
    // implicit width, so a form can ask its column what its widest section needs (and hand
    // that to FlickableForm.contentW) without anyone measuring a row by hand.
    // NOTE: a row inside a section must not bind its width to the section (no
    // `Layout.preferredWidth: parent.width`) -- the section's width now derives from its
    // rows, so that is a binding loop. Use `Layout.fillWidth: true`.
    readonly property int _naturalW: container.implicitWidth + 2 * contentPad;
    readonly property int _wantedW: Math.max(w, _naturalW);

    // A card is a filled, bordered surface that groups the rows so the section reads as one
    // unit. Off by default: a bare section is transparent and the page ground shows through.
    property bool card: false;
    // The rule under the title. A card is already bounded by its border and does not need
    // one; anything else takes its level's underline.
    property bool showRule: !card;
    property color borderColor: Globals.color_divider;
    // Rows clear the card's border rather than sitting on it.
    property int contentPad: card ? Globals.spaceSm : 0;

    // The gap above the section, by rank - the same scale SectionHeader uses. A bare section
    // carries it as the header's own top padding (what a flat section did). A card carries it
    // as real space above its surface: an empty band inside the border would read as a
    // mistake, and Layout.topMargin would be inert in the plain Columns some forms use.
    property int topGap: level === 1 ? Globals.sectionGap
                                     : (level === 2 ? Globals.sectionGap / 2
                                                    : Globals.sectionGap / 4);
    readonly property int _outerGap: card ? topGap : 0;

    // Collapsible sections start closed unless told otherwise; a plain one is always open and
    // shows no chevron.
    property bool collapsible: false;
    property bool startOpen: false;
    property bool expanded: collapsible ? startOpen : true;
    // Latch after first expansion so deferred rows retain their state.
    property bool _wasExpanded: false;
    Component.onCompleted: if (expanded) _wasExpanded = true;
    onExpandedChanged: if (expanded) _wasExpanded = true;

    // Clearance under the title, before the first row.
    property int bottomPad: 6;
    property int btmMargin: Globals.spaceSm;
    // Collapsed, a section shows its header and nothing else.
    property int closedH: headerRow.implicitHeight;

    implicitWidth: maxW > 0 ? Math.min(_wantedW, maxW) : _wantedW
    width: implicitWidth
    implicitHeight: surface.implicitHeight + _outerGap
    height: implicitHeight
    Layout.preferredHeight: implicitHeight
    Layout.preferredWidth: implicitWidth
    Layout.bottomMargin: btmMargin;
    anchors.bottomMargin: btmMargin;

    function toggleDisplay()
    {
        if (collapsible) expanded = !expanded;
    }

    Rectangle {
        id: surface
        y: root._outerGap
        width: root.width
        // The natural size lives on implicitHeight; height reads it. Driving `height`
        // directly loops inside a layout (the layout writes height from preferredHeight),
        // printing "Binding loop detected for property height".
        implicitHeight: root.expanded ? container.implicitHeight + root.btmMargin + root.contentPad
                                      : root.closedH
        height: implicitHeight

        radius: 3
        border.width: root.card ? 1 : 0;
        border.color: root.card ? root.borderColor : "transparent";
        color: root.card ? Globals.color_surface_alt : "transparent"

        // Animate the natural size, not the laid-out one: in a layout, `height` is written by
        // the parent and an animation on it would fight the layout rather than drive it.
        Behavior on implicitHeight { NumberAnimation { duration: 100 }}
        clip: true

        ColumnLayout {
            id: container
            // Reads the section's own width, not `w`: the section may have grown past it.
            width: root.width - 2 * root.contentPad
            x: root.contentPad

            // The header and its chevron share a row so the button can sit on the title's
            // centre line whatever the level's padding is.
            Item {
                id: headerRow
                visible: root.title !== ""
                implicitHeight: header.implicitHeight
                Layout.preferredHeight: visible ? header.implicitHeight : 0
                // Fills the column rather than asking for its width: the column's width now
                // derives from what its rows need, so a row that measured itself against the
                // column would be a binding loop.
                Layout.fillWidth: true

                SectionHeader {
                    id: header
                    title: root.title
                    level: root.level
                    iconSrc: root.iconSrc
                    rWidth: container.width
                    rectRef.visible: root.showRule
                    bottomPad: root.bottomPad
                    // A card holds its gap outside the surface, so the title sits near the top
                    // of the card rather than a full section-gap down from its own border.
                    topPad: root.card ? Globals.spaceXs : root.topGap
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.top: parent.top
                }

                MouseArea {
                    anchors.fill: parent
                    enabled: root.collapsible
                    onClicked: root.toggleDisplay()
                }

                IconButton {
                    id: toggleBtn
                    flat: true
                    visible: root.collapsible
                    enabled: root.collapsible
                    anchors.right: parent.right
                    // On the title's centre line whatever the level's top padding is.
                    // Anchoring to the title row itself is not allowed: it lives inside the
                    // header's own column, so it is neither this button's parent nor sibling.
                    y: header.topPad + (header.titleRowRef.height - height) / 2
                    img: root.expanded ? 'chevron-down-solid' : 'chevron-left-solid'
                    onClicked: root.toggleDisplay()
                }
            }

            // Place deferred and declared rows in the same column.
            Loader {
                id: deferredLoader
                sourceComponent: root.deferredContent
                active: root.deferredContent !== null && root._wasExpanded
                Layout.fillWidth: true
            }
        }
    }
}
