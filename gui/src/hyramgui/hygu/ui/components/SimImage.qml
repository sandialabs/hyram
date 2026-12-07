/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import QtQuick.Dialogs
import QtQuick.Layouts
import QtQuick.Controls
import QtQuick.Window
import QtQuick.Controls.Material


// An analysis plot/diagram: right-click to copy or save, left-click to open a full-size
// preview. Copying is delegated to the host via `copyRequested` -- hygu never reaches
// for the app's own objects (see the HyUncertainField adapter rule).
Image {
    property string filename
    property bool useHeight: true;
    property int w: 0;
    // Left-click opens a preview of the image at its natural size (clamped to the window).
    property bool zoomable: true;

    // Emitted when the user picks "Copy". The host wires this to its clipboard support;
    // hygu's own AppForm provides `copy_image_to_clipboard`, which the default handler
    // below uses when an `app_form` context property happens to be present.
    signal copyRequested(string filename)

    id: thisImage
    // Filepath to image; if not using resource system, can't use relative paths
    source: ""
    fillMode:Image.PreserveAspectFit

    // Decode the visible image synchronously to stabilize its layout dimensions.

    // Two sizing modes. Default (`useHeight`): the caller drives the height (450 if it
    // doesn't) and the image fits inside it. Width-driven (`useHeight: false`, `w` set):
    // the image scales to `w` and takes the height its aspect ratio implies -- so a wide
    // diagram in a narrow container scales down instead of overflowing it.
    height: useHeight ? 450 : implicitHeight;
    sourceSize.height: useHeight ? height : 0;

    width: w > 0 ? w : implicitWidth;
    sourceSize.width: useHeight ? width : w;

    onCopyRequested: (fname) => {
        if (typeof app_form !== 'undefined' && app_form) app_form.copy_image_to_clipboard(fname);
    }

    function handleClick(mouse)
    {
        if (mouse.button === Qt.LeftButton)
        {
            if (zoomable && source != "") zoomPopup.open();
        }
        else if (mouse.button === Qt.RightButton)
        {
            contextMenu.popup();
        }
    }

    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        cursorShape: thisImage.zoomable ? Qt.PointingHandCursor : Qt.ArrowCursor
        onClicked: (mouse) => handleClick(mouse)

        Menu {
            id: contextMenu
            Action {
                text: "Copy"
                onTriggered: thisImage.copyRequested(thisImage.filename)
            }
            Action {
                text: "Save As..."
                onTriggered: {
                    dialog.title = "Save image to file"
                    dialog.nameFilters = [ "PNG files (*.png)" ]
                    dialog.open()
                }
            }
        }
    }

    // Full-size preview on the shared modal surface; scrolls if the image is taller
    // than the window.
    //
    // Load preview images on first open and retain them for subsequent opens.
    ModalCard {
        id: zoomPopup
        scrollable: true
        property bool everOpened: false
        onAboutToShow: everOpened = true
        // `parent` is Overlay.overlay (set by ModalCard).
        width: Math.min(naturalSize.implicitWidth + 32, parent ? parent.width - 40 : 900)
        height: Math.min(zoomImg.implicitHeight + chromeHeight, parent ? parent.height - 40 : 700)

        // Loads at the image's natural size purely so the card can ask how wide it is.
        // Synchronous on purpose (unlike the thumbnail): the card sizes itself from this
        // as it opens, and an async load would open it at ~nothing and snap wider.
        Image { id: naturalSize; source: zoomPopup.everOpened ? thisImage.source : ""
                visible: false; width: 0; height: 0 }

        Image {
            id: zoomImg
            width: parent.width
            height: implicitHeight
            source: zoomPopup.everOpened ? thisImage.source : ""
            fillMode: Image.PreserveAspectFit
            // Scale to the card's content width; implicitHeight then follows the aspect.
            sourceSize.width: Math.max(1, zoomPopup.width - 32)
        }
    }

    FileDialog {
        id: dialog
//        currentFolder: shortcuts.home
        fileMode: FileDialog.SaveFile
        onAccepted: {
            thisImage.grabToImage(function(result) {
                result.saveToFile(dialog.selectedFile);
            });
        }
    }

}
