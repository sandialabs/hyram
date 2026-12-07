/*
 * Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 */
import QtQuick
import QtQuick.Window
import Qt.labs.platform as Platform

Item {
    required property Window appWindow

    Platform.MenuBar {
        objectName: "macMenuBar"
        window: appWindow

        Platform.Menu {
            objectName: "macFileMenu"
            title: "File"

            Platform.MenuItem {
                text: "New..."
                onTriggered: app_form.load_new_form()
            }
            Platform.MenuItem {
                text: "Open..."
                onTriggered: appWindow.openFileDialog()
            }
            Platform.MenuItem {
                text: "Save"
                onTriggered: appWindow.saveFile()
            }
            Platform.MenuItem {
                text: "Save As..."
                onTriggered: appWindow.openSaveFileDialog()
            }
            Platform.MenuSeparator { }
            Platform.MenuItem {
                text: "Open Settings"
                onTriggered: appWindow.openSettings()
            }
            Platform.MenuItem {
                text: "Open Data Directory"
                onTriggered: app_form.open_data_directory()
            }
            Platform.MenuItem {
                objectName: "documentationAction"
                text: "Documentation ↗"
                onTriggered: Qt.openUrlExternally(app_form.documentation_url)
            }
            Platform.MenuSeparator { }
            Platform.MenuItem {
                objectName: "aboutHyRAMAction"
                text: "About HyRAM+"
                // AboutRole replaces the label with "About Python" in a development run.
                role: Platform.MenuItem.ApplicationSpecificRole
                onTriggered: appWindow.openAbout()
            }
            Platform.MenuItem {
                text: "Quit"
                role: Platform.MenuItem.QuitRole
                onTriggered: appWindow.doShutdown()
            }
        }

        Platform.Menu {
            title: "Dev"
            visible: appWindow.isDebug
            Platform.MenuItem {
                text: "Print state"
                onTriggered: app_form.print_state()
            }
            Platform.MenuItem {
                text: "Print history"
                onTriggered: app_form.print_history()
            }
        }
    }
}
