/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick 2.12
import QtQuick.Layouts

import "../"


// Form-level status message: the pill dress of the shared Alert, laid out inside a
// form's ColumnLayout. Wraps and grows with the message instead of truncating it at
// two lines. Level 1 means "nothing to report" and collapses the alert.
Alert {
    id: alert
    property alias msg: alert.message

    pill: true
    level: 1
    maxWidth: 500
    fontSizePx: Globals.labelFontSize

    Layout.leftMargin: Globals.spaceXl
    Layout.preferredWidth: implicitWidth
    Layout.preferredHeight: implicitHeight
    Behavior on Layout.preferredHeight { NumberAnimation { duration: 100 }}
}
