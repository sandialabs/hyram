/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import "../"


// Inline validation alert shown beneath a parameter input: the inline dress of the
// shared Alert (danger icon + italic message), indented to clear the parameter label.
// The caller positions it (e.g. anchors.top: paramInputRow.bottom); it hides itself
// when there is no message.
Alert {
    pill: false
    level: 0
}
