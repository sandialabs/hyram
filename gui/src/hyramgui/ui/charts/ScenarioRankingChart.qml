/*
 * Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 *
 */
import QtQuick
import hygu.ui.charts
import "palette.js" as Palette
import "../../hygu/ui/utils.js" as Utils


/*
 * QRA risk contribution, in two complementary views selected by `mode`. Both are
 * shown at once on the result page, stacked or side by side; neither is a tab.
 *   "stacked" - one horizontal bar per leak size, segmented by outcome, x-axis
 *               is percent of total PLL (bars across the chart sum to 100%).
 *   "pareto"  - every leak/outcome scenario as its own horizontal bar, sorted by
 *               contribution descending.
 * Fed the parsed JSON from QraResultForm.qra_scenario_ranking_chart_data:
 *   { leak_labels: [...], datasets: [{ outcome: str, pll: [fraction per leak] }] }
 *
 * The Pareto runs horizontally so the "<leak size> / <outcome>" labels sit flat and
 * readable instead of rotated on a cramped x-axis. That rules out the conventional
 * cumulative-percentage line: Chart.js v2's line controller takes x from the category
 * index and y from the value (Chart.js:5958), so a line dataset always draws vertically
 * and would be plotted against the wrong axis here. The exact running total remains in
 * each tooltip without adding a visual cutoff to the ranked bars.
 */
Rectangle {
    property var plotData;
    // The stacked view is the default; a bool rather than a mode string, so a typo
    // cannot silently render the wrong view.
    property bool pareto: false
    // What the Pareto needs vertically: horizontal bars grow a row at a time, so
    // height follows the scenario count rather than a fixed plot height.
    readonly property int naturalH: pareto
                                    ? Math.max(plotH, paretoRows().length * 26 + 90)
                                    : plotH
    enabled: plotData !== null && plotData !== undefined
    visible: enabled
    color: "white"
    height: naturalH
    width: plotW

    onParetoChanged: chartCanvas.rebuildFromSource()

    // Flatten leak x outcome into individual scenarios, drop zero contributors,
    // sort by contribution descending, and attach a running cumulative percent.
    function paretoRows() {
        var rows = [];
        if (plotData) {
            var labels = plotData['leak_labels'];
            var sets = plotData['datasets'];
            for (var s = 0; s < sets.length; s++) {
                var vals = sets[s]['pll'];
                for (var i = 0; i < vals.length; i++) {
                    if (vals[i] > 0) {
                        rows.push({ label: labels[i] + " / " + sets[s]['outcome'],
                                    outcome: sets[s]['outcome'], pll: vals[i] });
                    }
                }
            }
        }
        rows.sort(function(a, b) { return b.pll - a.pll; });
        var cum = 0;
        for (var r = 0; r < rows.length; r++) {
            cum += rows[r].pll;
            rows[r].cum = cum * 100;
        }
        return rows;
    }



    function buildChartData() {
        if (pareto) {
            var rows = paretoRows();
            return {
                labels: rows.map(function(r) { return r.label; }),
                datasets: [
                    {
                        label: 'Contribution',
                        data: rows.map(function(r) { return r.pll * 100; }),
                        backgroundColor: rows.map(function(r, i) {
                            return Palette.colorFor(r.outcome, i);
                        }),
                        borderColor: rows.map(function(r, i) { return Palette.colorFor(r.outcome, i); }),
                        borderWidth: 1
                    }
                ]
            };
        }
        var result = {'labels': [], 'datasets': []};
        if (plotData) {
            result['labels'] = plotData['leak_labels'];
            var sets = plotData['datasets'];
            for (var i = 0; i < sets.length; i++) {
                var ds = sets[i];
                var color = Palette.colorFor(ds['outcome'], i);
                result['datasets'].push({
                    label: ds['outcome'],
                    data: ds['pll'].map(function(v) { return v * 100; }),
                    backgroundColor: color,
                    borderColor: color,
                    borderWidth: 1
                });
            }
        }
        return result;
    }

    function buildChartOptions() {
        if (pareto) {
            return {
                maintainAspectRatio: false,
                responsive: true,
                tooltips: {
                    enabled: true, mode: 'index', intersect: false,
                    callbacks: {
                        label: function(item, data) {
                            var rows = paretoRows();
                            var cum = rows[item.index] ? rows[item.index].cum : 0;
                            return Utils.localize(Number(item.value).toFixed(2)) + "% of PLL"
                                   + "  (cumulative " + Utils.localize(Number(cum).toFixed(1)) + "%)";
                        }
                    }
                },
                legend: { display: false },
                scales: {
                    xAxes: [{
                        ticks: { beginAtZero: true, fontSize: 13, fontColor: "#000",
                                 callback: function(v) { return v + "%"; } },
                        scaleLabel: { display: true, labelString: 'Risk (PLL) Contribution',
                                      fontSize: 15, fontColor: "#000" }
                    }],
                    yAxes: [{
                        ticks: { fontSize: 12, fontColor: "#000", autoSkip: false },
                        gridLines: { drawOnChartArea: false }
                    }]
                }
            };
        }
        return {
            maintainAspectRatio: false,
            responsive: true,
            tooltips: {
                enabled: true, mode: 'index', intersect: false,
                callbacks: {
                    label: function(item, data) {
                        var name = data.datasets[item.datasetIndex].label;
                        return name + ": " + Utils.localize(Number(item.value).toFixed(2)) + "%";
                    }
                }
            },
            legend: {
                position: 'bottom',
                labels: { fontSize: 14, fontColor: "#000", boxWidth: 18 }
            },
            scales: {
                xAxes: [{
                    stacked: true,
                    ticks: { beginAtZero: true, fontSize: 14, fontColor: "#000",
                             callback: function(value) { return value + "%"; } },
                    scaleLabel: { display: true, labelString: 'Risk (PLL) Contribution',
                                  fontSize: 16, fontColor: "#000" }
                }],
                yAxes: [{
                    stacked: true,
                    ticks: { fontSize: 14, fontColor: "#000" },
                    scaleLabel: { display: true, labelString: 'Leak Size',
                                  fontSize: 16, fontColor: "#000" }
                }]
            }
        };
    }

    Chart {
        id: chartCanvas
        chartSource: plotData
        buildData: buildChartData
        buildOptions: buildChartOptions
        chartType: 'horizontalBar'
        animationDuration: plotAnimDuration
        anchors.fill: parent
        // CPU raster target so the chart paints in headless/software-backend
        // contexts (screenshots, tests) as well as on the GPU.
        renderTarget: Canvas.Image
        renderStrategy: Canvas.Immediate
    }
}
