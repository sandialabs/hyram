/*
 * Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 *
 */
import QtQuick
import hygu.ui.charts
import "../../hygu/ui/utils.js" as Utils


/*
 * Annual leak frequency by leak size, as a horizontal bar chart on a log axis
 * (leak frequencies span many orders of magnitude). Fed the parsed JSON from
 * QraResultForm.qra_leak_frequency_chart_data:
 *   { leak_labels: [...], frequencies: [events/year per leak] }
 */
Rectangle {
    property var plotData;
    enabled: plotData !== null && plotData !== undefined
    visible: enabled
    color: "white"
    height: plotH
    width: plotW



    function buildChartData() {
        var result = {'labels': [], 'datasets': []};
        if (plotData) {
            result['labels'] = plotData['leak_labels'];
            result['datasets'].push({
                label: 'Annual leak frequency',
                data: plotData['frequencies'],
                backgroundColor: '#3b7dd8',
                borderColor: '#2c5aa0',
                borderWidth: 1
            });
        }
        return result;
    }

    function buildChartOptions() {
        return {
            maintainAspectRatio: false,
            responsive: true,
            tooltips: {
                enabled: true, mode: 'index', intersect: false,
                callbacks: {
                    label: function(item, data) {
                        return 'Frequency: ' + Utils.localize(Number(item.value).toExponential(3)) + ' /yr';
                    }
                }
            },
            legend: { display: false },
            scales: {
                xAxes: [{
                    type: 'logarithmic',
                    afterBuildTicks: Utils.getLogTicks,
                    ticks: {
                        fontSize: 14, fontColor: "#000",
                        callback: function(value) {
                            return Utils.convertValueToSuperscriptString(value);
                        }
                    },
                    scaleLabel: { display: true, labelString: 'Annual Leak Frequency [events/year]',
                                  fontSize: 16, fontColor: "#000" }
                }],
                yAxes: [{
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
        renderTarget: Canvas.Image
        renderStrategy: Canvas.Immediate
    }
}
