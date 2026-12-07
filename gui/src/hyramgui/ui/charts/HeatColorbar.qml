/*
 * Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 *
 */
import QtQuick
import "../../hygu/ui/utils.js" as Utils


/*
 * A vertical colorbar for the EffectPositionChart's magnitude coloring: the same
 * plasma ramp (high at top, low at bottom) with the current leak size's value
 * range labeled. The scale is logarithmic, so the midpoint label is the
 * geometric mean. valueMin/valueMax come from the paired EffectPositionChart.
 */
Item {
    id: root
    property real valueMin: 0
    property real valueMax: 0
    property string unitLabel: ""
    visible: valueMax > 0
    width: 116
    height: plotH

    function plainUnit() { return unitLabel.replace(/<[^>]*>/g, ""); }
    function fmt(v) { return Utils.localize(Number(v).toExponential(2)); }

    Text {
        id: caption
        anchors.top: parent.top
        anchors.horizontalCenter: parent.horizontalCenter
        width: parent.width
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        font.pixelSize: 12
        color: "#000"
        text: root.plainUnit()
    }

    Rectangle {
        id: bar
        x: 6
        anchors.top: caption.bottom
        anchors.topMargin: 14
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 14
        width: 20
        border.color: "#333333"
        border.width: 1
        gradient: Gradient {
            GradientStop { position: 0.0; color: "#f0f921" }
            GradientStop { position: 0.2; color: "#fca636" }
            GradientStop { position: 0.4; color: "#e16462" }
            GradientStop { position: 0.6; color: "#b12a90" }
            GradientStop { position: 0.8; color: "#6a00a8" }
            GradientStop { position: 1.0; color: "#0d0887" }
        }
    }

    Text {
        anchors.left: bar.right; anchors.leftMargin: 6
        anchors.verticalCenter: bar.top
        font.pixelSize: 11; color: "#000"
        text: root.fmt(root.valueMax)
    }
    Text {
        anchors.left: bar.right; anchors.leftMargin: 6
        anchors.verticalCenter: bar.verticalCenter
        font.pixelSize: 11; color: "#000"
        text: root.fmt(Math.sqrt(root.valueMin * root.valueMax))
    }
    Text {
        anchors.left: bar.right; anchors.leftMargin: 6
        anchors.verticalCenter: bar.bottom
        font.pixelSize: 11; color: "#000"
        text: root.fmt(root.valueMin)
    }
}
