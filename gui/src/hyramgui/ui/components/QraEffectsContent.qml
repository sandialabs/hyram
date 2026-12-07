/*
 * Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 */

import QtQuick
import hygu.ui.components

/* Shared, lazily loaded physical-effect sections for both QRA result pages. */
Column {
    id: effectsCol

    property var pyform
    property int sectionW: 1130
    // Shared chart geometry for deterministic and UQ pages.
    property int plotW: 760
    property int plotH: 360
    property int plotAnimDuration: 0
    property string introText: ""
    property bool allowStaticPlots: true

    // The parent Loader owns width.
    spacing: 10

    function clearEffectPlots() { sections().forEach((s) => s.clearPlots()); }
    function updateEffectPlots() { sections().forEach((s) => s.updatePlots()); }
    function sections() {
        return [thermalEffects, overpEffects, impulseEffects,
                poolOverpEffects, poolImpulseEffects];
    }

    SelectableText {
        visible: effectsCol.introText !== ""
        font.italic: true
        width: effectsCol.sectionW - 40
        text: effectsCol.introText
    }

    EffectResultSection {
        id: thermalEffects
        allowStaticPlots: effectsCol.allowStaticPlots
        w: effectsCol.sectionW
        title: "Thermal Effects"
        unitLabel: "Heat Flux (W/m<sup>2</sup>)"
        plotSource: function() { return pyform.qra_thermal_plots; }
        tableSource: function() { return pyform.qra_thermal_data; }
        chartSource: function() { return pyform.qra_thermal_chart_data; }
    }

    EffectResultSection {
        id: overpEffects
        allowStaticPlots: effectsCol.allowStaticPlots
        w: effectsCol.sectionW
        title: "Overpressure"
        unitLabel: "Overpressure (Pa)"
        plotSource: function() { return pyform.qra_overp_plots; }
        tableSource: function() { return pyform.qra_overp_data; }
        chartSource: function() { return pyform.qra_overp_chart_data; }
    }

    EffectResultSection {
        id: impulseEffects
        allowStaticPlots: effectsCol.allowStaticPlots
        w: effectsCol.sectionW
        title: "Impulse"
        unitLabel: "Impulse (Pa*s)"
        plotSource: function() { return pyform.qra_impulse_plots; }
        tableSource: function() { return pyform.qra_impulse_data; }
        chartSource: function() { return pyform.qra_impulse_chart_data; }
    }

    EffectResultSection {
        id: poolOverpEffects
        visible: pyform ? pyform.qra_has_pool_effects : false
        allowStaticPlots: effectsCol.allowStaticPlots
        w: effectsCol.sectionW
        title: "Pool Explosion Overpressure"
        unitLabel: "Overpressure (Pa)"
        plotSource: function() { return pyform.qra_pool_overp_plots; }
        tableSource: function() { return pyform.qra_pool_overp_data; }
        chartSource: function() { return pyform.qra_pool_overp_chart_data; }
    }

    EffectResultSection {
        id: poolImpulseEffects
        visible: pyform ? pyform.qra_has_pool_effects : false
        allowStaticPlots: effectsCol.allowStaticPlots
        w: effectsCol.sectionW
        title: "Pool Explosion Impulse"
        unitLabel: "Impulse (Pa*s)"
        plotSource: function() { return pyform.qra_pool_impulse_plots; }
        tableSource: function() { return pyform.qra_pool_impulse_data; }
        chartSource: function() { return pyform.qra_pool_impulse_chart_data; }
    }

}
