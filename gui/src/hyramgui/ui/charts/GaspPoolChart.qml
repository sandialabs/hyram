/*
 * Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 */
import QtQuick
import hygu.ui
import hygu.ui.charts
import "../../hygu/ui/utils.js" as Utils


/* One selected GASP pool quantity versus time. */
Rectangle {
    id: root

    property list<var> plotData: []
    property string metricKey: 'height'
    property string metricLabel: 'Pool height'
    property string unitLabel: 'm'

    enabled: plotData.length > 0
    visible: enabled
    color: Globals.color_chart_bg
    height: 400
    width: 800

    onMetricKeyChanged: chartCanvas.rebuildFromSource()
    onMetricLabelChanged: chartCanvas.rebuildFromSource()
    onUnitLabelChanged: chartCanvas.rebuildFromSource()


    function formatValue(value, significantFigures) {
        let number = Number(value);
        if (!isFinite(number)) return '';
        if (number === 0) return '0';
        let magnitude = Math.abs(number);
        if (magnitude < 0.001 || magnitude >= 10000)
            return Utils.localize(number.toExponential(significantFigures - 1));
        return Utils.localize(Number(number.toPrecision(significantFigures)).toString());
    }

    function buildChartData() {
        let points = [];
        for (let i = 0; i < plotData.length; i++)
            points.push({x: plotData[i]['time'], y: plotData[i][metricKey]});

        return {datasets: [{
            label: metricLabel,
            data: points,
            showLine: true,
            lineTension: 0,
            fill: false,
            borderColor: String(Globals.color_accent),
            backgroundColor: String(Globals.color_accent),
            pointBackgroundColor: String(Globals.color_accent),
            pointRadius: 2,
            pointHoverRadius: 5,
            borderWidth: 2
        }]};
    }

    function buildChartOptions() {
        return {
            maintainAspectRatio: false,
            responsive: true,
            tooltips: {
                enabled: true,
                mode: 'nearest',
                intersect: false,
                callbacks: {
                    label: function(item) {
                        return 'Time: ' + root.formatValue(item.xLabel, 5) + ' s,  ' +
                               metricLabel + ': ' + root.formatValue(item.yLabel, 5) +
                               ' ' + unitLabel;
                    }
                }
            },
            legend: { display: false },
            scales: {
                xAxes: [{
                    ticks: {
                        beginAtZero: true,
                        fontSize: Globals.fontSizeMd,
                        fontColor: String(Globals.color_chart_ink),
                        callback: function(value) { return root.formatValue(value, 4); }
                    },
                    scaleLabel: {
                        display: true,
                        labelString: 'Time (s)',
                        fontSize: Globals.fontSizeLg,
                        fontColor: String(Globals.color_chart_ink)
                    }
                }],
                yAxes: [{
                    ticks: {
                        beginAtZero: true,
                        fontSize: Globals.fontSizeMd,
                        fontColor: String(Globals.color_chart_ink),
                        callback: function(value) { return root.formatValue(value, 4); }
                    },
                    scaleLabel: {
                        display: true,
                        labelString: metricLabel + ' (' + unitLabel + ')',
                        fontSize: Globals.fontSizeLg,
                        fontColor: String(Globals.color_chart_ink)
                    }
                }]
            }
        };
    }

    Chart {
        id: chartCanvas
        chartSource: root.plotData
        buildData: root.buildChartData
        buildOptions: root.buildChartOptions
        chartType: 'scatter'
        animationDuration: 0
        anchors.fill: parent
        renderTarget: Canvas.Image
        renderStrategy: Canvas.Immediate
    }
}
