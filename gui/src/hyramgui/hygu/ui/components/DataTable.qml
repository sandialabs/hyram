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
import Qt.labs.qmlmodels

import "../utils.js" as Utils
import "../parameters"
import "buttons"

import hygu.classes
import "../"


Rectangle {
    id: root

    property alias tableViewRef: tableView

    property int tableW: 400;
    property int tableH: 400;
    property int maxH: 500;
    property int headerH: 35;
    property int rowH: 25;
    property int nCols: 4;
    property int nRows: 10;
    // Evenly divide the current table width. Override columnWidthProvider for custom widths.
    readonly property int colW: nCols > 0 ? tableW / nCols : 100;
    property var tableModelRef;
    property bool allowSort: true;
    // disable autosizing if cell heights vary (i.e. wordwrap is likely)
    property bool autoSizeHeight: true;
    property bool showVScrollbar: true;
    property bool showHScrollbar: false;

    // array of strings defining RTF column header text.
    property var headers: [];

    // array of strings defining column key accessors into dicts. Used for sorting.
    property var keys: [];

    property var columnAlignments: [];

    // function that returns table data as list of dicts. NOTE: use function to allow dynamic sorting.
    property var dataSourceCallback;

    // Active sort; an empty key preserves source order.
    property string sortKey: '';
    property bool sortDescending: false;

    // Cached source rows. Sorting reorders a copy; refresh() invalidates the cache.
    property var _sourceRows: null;

    function copySelection() {
        var copiedText = "";
        var indexes = tableView.selectionModel.selectedIndexes;
        for (let i = 0; i < indexes.length; ++i) {
            var idx = indexes[i];
            var nextIdx = i < indexes.length-1 ? indexes[i+1] : idx;
            var txt = tableView.model.data(idx, 'display');
            copiedText += txt;
            if (i === indexes.length-1) {
                // avoid adding dangling tab or newline
                break;
            }
            if (nextIdx.row !== idx.row) {
                copiedText += "\n";
            } else {
                copiedText += "\t";
            }
        }
        // don't have direct access to clipboard from QML so use TextEdit as workaround.
        clipboardAccessor.text = copiedText;
        clipboardAccessor.selectAll();
        clipboardAccessor.copy();
    }

    function pasteSelection() {
        var pastedText = "";  // TODO: load clipboard text
        var pastedRows = pastedText.split("\n");
        var startIndex = tableView.selectionModel.currentIndex;

        for (let row = 0; row < pastedRows.length; ++row) {
            var cells = pastedRows[row].split("\t");
            for (let col = 0; col < cells.length; ++col) {
                var index = model.index(startIndex.row + row, startIndex.column + col);
                model.setData(index, cells[col]);
            }
        }
    }

    // Content height capped by the configured table and maximum heights.
    readonly property int _fittedH: Math.min(maxH, Math.min(tableH, (nRows + 1) * rowH + headerH))

    Layout.topMargin: 0
    Layout.preferredWidth: tableW
    Layout.preferredHeight: autoSizeHeight ? _fittedH : tableH
    // The background color will show through the cell spacing and therefore be grid line color.
    color: Globals.color_grid_line

    /**
     * Re-reads the rows from the source, keeping whatever order the table is in.
     * Call this when the data behind the table has changed.
     */
    function refresh() {
        _sourceRows = null;
        _rebuild();
    }

    /**
     * Orders the table by a column key. Called again with the same key, it reverses.
     * @param key
     */
    function sortBy(key) {
        if (!allowSort || Utils.isNullish(key)) return;
        if (key === sortKey) {
            sortDescending = !sortDescending;
        } else {
            sortKey = key;
            sortDescending = false;
        }
        _rebuild();
    }

    /**
     * Updates table and sorts by selected column index/key
     * @param key
     */
    function updateTable(key) {
        if (Utils.isNullish(key)) refresh();
        else sortBy(key);
    }

    // Cells arrive as JSON numbers or as text written the way the locale writes it.
    function _asNumber(cell) {
        return typeof cell === 'number' ? cell : Utils.parseNum(cell);
    }

    // Empty cells are ignored when deciding whether a column is numeric.
    function _isNumericColumn(rows, key) {
        for (let i = 0; i < rows.length; i++) {
            var text = rows[i][key];
            if (text === null || text === undefined || text.toString().trim() === '')
                continue;
            if (!Number.isFinite(_asNumber(text))) return false;
        }
        return true;
    }

    function _rebuild() {
        // Hosts bind tableModelRef and dataSourceCallback declaratively; until both are
        // present (e.g. a bare instantiation) there is nothing to update.
        if (Utils.isNullish(tableModelRef) || Utils.isNullish(dataSourceCallback)) return;

        // Selection indexes are invalid after rows are reordered.
        if (tableView.selectionModel) tableView.selectionModel.clearSelection();

        tableModelRef.clear();

        if (Utils.isNullish(_sourceRows))
            _sourceRows = JSON.parse(dataSourceCallback());

        // Preserve source order for later sorts and refreshes.
        var data = _sourceRows.slice();

        if (sortKey !== '' && allowSort && data.length)
        {
            var numeric = _isNumericColumn(data, sortKey);
            var direction = sortDescending ? -1 : 1;
            data.sort(function (a, b) {
                var left = numeric ? _asNumber(a[sortKey]) : String(a[sortKey]);
                var right = numeric ? _asNumber(b[sortKey]) : String(b[sortKey]);
                if (left > right) return direction;
                if (right > left) return -direction;
                return 0;
            });
        }

        nRows = data.length;
        tableModelRef.rows = data;
    }

    Component.onCompleted:
    {
        updateTable(null);
    }

    // TableView caches measured widths.
    onColWChanged: tableView.forceLayout();
    onTableWChanged: tableView.forceLayout();

    HorizontalHeaderView {
        id: dataHeader
        anchors.left: tableView.left
        anchors.top: parent.top
        width: parent.width
        syncView: tableView
        clip: true

        model: headers

        delegate: Rectangle {
            implicitWidth: colW
            implicitHeight: headerH
            color: Globals.color_surface_alt

            // `row` rather than `column` for the column index (Qt bug?), as below.
            readonly property bool sortedByThis: allowSort && keys[row] !== undefined
                                                 && keys[row] === root.sortKey

            MouseArea {
                anchors.fill: parent
                // Ignore header clicks when sorting is disabled.
                enabled: allowSort
                onClicked: (mouse) => {
                    var sortKey = keys[row];  // must pass row instead of column for correct column index (Qt bug?)
                    root.sortBy(sortKey);
                }
            }

            Text {
                color: Globals.color_primary
                text: modelData
                anchors.centerIn: parent
                font.pixelSize: Globals.labelFontSize
                font.bold: true
                wrapMode: Text.WordWrap
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                textFormat: Text.RichText
            }

            // Show the active direction on the sorted column.
            Text {
                text: root.sortDescending ? '▾' : '▴'
                visible: parent.sortedByThis
                color: Globals.color_text_muted
                font.pixelSize: Globals.fontSizeMd
                anchors.right: parent.right
                anchors.rightMargin: Globals.spaceXs
                anchors.verticalCenter: parent.verticalCenter
            }
        }
    }

    TableView {
        id: tableView
        height: (root.autoSizeHeight ? root._fittedH : tableH) - headerH
        width: parent.width
        anchors.top: dataHeader.bottom
        columnSpacing: 1
        rowSpacing: 1
        // State widths explicitly because TableView caches delegate measurements.
        columnWidthProvider: function (column) { return root.colW; }
        clip: true
        interactive: false
        boundsBehavior: Flickable.StopAtBounds
        selectionBehavior: TableView.SelectCells
        selectionMode: TableView.ContiguousSelection
        selectionModel: ItemSelectionModel { model: tableView.model }
        ScrollBar.vertical: ScrollBar { id: vbar; active: showVScrollbar; }
        ScrollBar.horizontal: ScrollBar { id: hbar; active: showHScrollbar; }

        MouseArea
        {
            id: mousearea
            anchors.fill: parent
            //When flickable is flicking and interactive is true,
            //this will have no effect until current flicking ends and interactive set to false
            //so we need to keep interactive false and scroll only with flick()
            preventStealing: true

            onWheel: function(wheel)
                {
                    wheel.accepted = true
                    // Both axes: a wide table (more columns than fit) needs horizontal
                    // wheel/trackpad scrolling, not just vertical.
                    tableView.flick(15 * wheel.angleDelta.x, 15 * wheel.angleDelta.y)
                }

            //make sure items can only be clicked when view is not scrolling
            onPressed: function(mouse) { mouse.accepted = tableView.moving}
            onReleased: function(mouse) { mouse.accepted = tableView.moving}
            onClicked: function(mouse) { mouse.accepted = tableView.moving}
        }


        focus: true

        // The view is interactive:false (so a drag selects cells to copy rather than
        // scrolling the table), which also means it does not scroll on its own from the
        // keyboard. Wire copy and keyboard scrolling explicitly.
        Keys.onPressed: (event) => {
            // The platform Copy chord: Ctrl+C on Windows/Linux, Cmd+C on macOS. The old
            // hand-rolled ControlModifier check missed Cmd+C on a Mac, where Ctrl is Meta.
            if (event.matches(StandardKey.Copy)) {
                if (tableView.selectionModel.hasSelection) copySelection();
                event.accepted = true;
            }
            else if (event.key === Qt.Key_PageDown) {
                tableView.contentY = Math.min(tableView.contentY + tableView.height,
                                              Math.max(0, tableView.contentHeight - tableView.height));
                event.accepted = true;
            }
            else if (event.key === Qt.Key_PageUp) {
                tableView.contentY = Math.max(tableView.contentY - tableView.height, 0);
                event.accepted = true;
            }
            else if (event.key === Qt.Key_Home) {
                tableView.contentY = 0;
                event.accepted = true;
            }
            else if (event.key === Qt.Key_End) {
                tableView.contentY = Math.max(0, tableView.contentHeight - tableView.height);
                event.accepted = true;
            }
        }

        delegate: Rectangle {
            implicitWidth: colW
            // dynamically increase cell row height to match contents, with some padding
            implicitHeight: textElement.contentHeight+8 > rowH ? textElement.contentHeight+8 : rowH
            height: textElement.contentHeight + 8
            color: selected ? Globals.color_accent_tint : Globals.color_input_bg

            required property bool selected

            Text {
                id: textElement
                color: Globals.color_primary
                text: display
                anchors.fill: parent
                font.pixelSize: Globals.labelFontSize
                wrapMode: Text.WordWrap
                verticalAlignment: Text.AlignVCenter
                horizontalAlignment: {
                    // Fall back when no alignment exists for this column.
                    if (columnAlignments.length === 0 || columnAlignments.length <= column) {
                        return Text.AlignHCenter;
                    }
                    else {
                        return columnAlignments[column];
                    }
                }
                leftPadding: Globals.spaceXs
                rightPadding: Globals.spaceXs
            }
        }
    }

    // The selection rectangle belongs to the stable view, not pooled cell delegates.
    SelectionRectangle {
        target: tableView
        topLeftHandle: Rectangle {
            width: 12
            height: 12
            color: Globals.color_accent_tint
            visible: SelectionRectangle.control.active
        }
        bottomRightHandle: Rectangle {
            width: 12
            height: 12
            color: Globals.color_accent_tint
            visible: SelectionRectangle.control.active
        }
    }
    TextEdit {
        id: clipboardAccessor
        textFormat: TextEdit.PlainText
        visible: false
    }
}
