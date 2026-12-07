/*
 * Copyright 2023-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import "../"


// Selectable body copy for captions, notes, and help text.
//
//   BodyText { text: "..."; italic: true }              // a caption / a note
//   BodyText { text: "<b>Fluid</b>: ..."; rich: true; w: parent.width }   // a paragraph
// A lead paragraph introducing a section is LeadText. A parameter's value is ReadOnlyText.
SelectableText {
    property bool italic: false;
    property bool rich: false;

    font.italic: italic
    textFormat: rich ? TextEdit.RichText : TextEdit.PlainText
}
