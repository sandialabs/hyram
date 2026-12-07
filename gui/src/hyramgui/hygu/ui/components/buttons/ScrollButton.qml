/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material

import "../"
import "../../"   // Globals lives at ui/, two levels up from ui/components/buttons/


// Flat icon button used to jump between a form's sections.
IconButton {
    id: root
    flat: true
    property alias iconSrc: root.img
    property alias tipText: root.tooltip

    btnIconColor: Globals.color_text_muted
    iconSize: 24
    width: 40
    height: 50
}
