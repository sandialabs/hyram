/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import QtQuick.Controls


// A Menu that grows to fit its widest item instead of eliding long labels.
//
// The Material Menu defaults to a fixed ~200px and does not size to its content
// (implicitContentWidth stays 0 until the popup is laid out), so a long entry such as
// "Load Sensitivity (Sobol) Demo" was cut off with an ellipsis. This measures the items
// itself and keeps the default width as a floor, so short menus are unchanged.
Menu {
    id: root
    property int minContentWidth: 200

    contentWidth: {
        let widest = 0;
        for (let i = 0; i < count; ++i) {
            let item = itemAt(i);
            if (item) widest = Math.max(widest, item.implicitWidth);
        }
        return Math.max(widest, minContentWidth);
    }
}
