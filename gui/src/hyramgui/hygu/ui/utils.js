/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */

// utils.js
.pragma library


/**
 * Load with:
 * import "../hygu/ui/utils.js" as Utils
 */


function testFunc()
{
  console.log("test utils");
}


function isNullish(val)
{
  return (val === null || val === undefined || val === "");
}


/**
 * Preferred height of a parameter row, shared by every labeled param field.
 * A row is its normal height, grown to contain a wrapped multi-line label. In
 * the error state the row is taller (errorHeight) to clear the alert line, and a
 * wrapped label adds its overflow on top of that.
 * @param hasError      whether the field is showing an error (and its alert row)
 * @param labelHeight   the label's implicitHeight (its wrapped content height)
 * @param rowHeight     the field's normal row height
 * @param errorHeight   the row height when an alert line is shown
 */
function paramRowHeight(hasError, labelHeight, rowHeight, errorHeight)
{
  return hasError
    ? Math.max(errorHeight, labelHeight + errorHeight - rowHeight)
    : Math.max(rowHeight, labelHeight);
}


function clearImage(qimg)
{
  qimg.source = "";
  qimg.filename = "";
}


function updateImage(qimg, fl)
{
  let val = fl ? fl : "";
  if (val === "" || val === null)
  {
    qimg.visible = false;
    return;
  }
  qimg.visible = true;
  qimg.source = 'file:' + val;
  qimg.filename = val;
}


function showChoiceParam(textElem, param)
{
  textElem.text = "<strong>" + param.label + "</strong>: " + param.value_display;
}


function showBasicParam(textElem, param)
{
  textElem.text = "<strong>" + param.label + "</strong>: " + param.value;
}


/**
 * Display parameter value with label
 * @param elem
 * @param param
 */
function showParam(elem, param, nDecimals)
{
  let val = param.value;
  let fmtVal = val;
  if (isNullish(nDecimals))
  {
    nDecimals = val > 1 ? 3 : 6;
  }
  var mult = 10**nDecimals;
  fmtVal = Math.round(val * mult) / mult;

  elem.text = "<strong>" + param.label_rtf + "</strong>: " + fmtVal + " " + param.get_unit_disp;
}


function showReleasePressureParam(elem, param, isAbsoluteParam, nDecimals)
{
  let val = param.value;
  let fmtVal = val;
  if (isNullish(nDecimals))
  {
    nDecimals = val > 1 ? 3 : 6;
  }
  var mult = 10**nDecimals;
  fmtVal = Math.round(val * mult) / mult;

  let typeLabel = isAbsoluteParam.value ? " (absolute)" : "(gauge)";

  elem.text = "<strong>" + param.label_rtf + typeLabel + "</strong>: " + fmtVal + " " + param.get_unit_disp;
}


function hround(val, nDecimals)
{
    if (isNullish(nDecimals))
    {
        // Sig figs for tiny values (Paris C ~1e-11); fixed decimals would zero them.
        if (val !== 0 && Math.abs(val) < 0.01)
        {
            return formatNum(Number(val.toPrecision(4)));
        }
        if (val > 100)
        {
            nDecimals = 0;
        }
        else if (val > 1)
        {
            nDecimals = 2;
        }
        else if (val > 0.01)
        {
            nDecimals = 3;
        }
        else
        {
            nDecimals = 6;
        }
    }
    var mult = 10 ** nDecimals;
    return formatNum(Math.round(val * mult) / mult);
}


// NaN for unreadable text; nullable fields have no validator to catch it first.
function parseNum(text)
{
    try
    {
        return Number.fromLocaleString(Qt.locale(), String(text).trim());
    }
    catch (err)
    {
        return NaN;
    }
}


// Replace decimal marks within preformatted numeric text.
function localize(text)
{
    return String(text).replace(/(\d)\.(\d)/g, "$1" + Qt.locale().decimalPoint + "$2");
}


// Not toLocaleString: that would group digits and zero values like 1e-11.
function formatNum(val)
{
    if (isNullish(val)) return "";
    let number = Number(val);
    // Limit fractional display to 15 significant digits to hide binary unit-
    // conversion tails. Keep integers exact and tiny values in scientific notation.
    // This formats text only; the model retains the full stored precision.
    if (!Number.isInteger(number)) number = Number(number.toPrecision(15));
    return localize(number);
}


// Chart.js beforeLayout hook: every axis's tick text goes through localize(), wrapped once.
function localizeTicks(chart)
{
    Object.keys(chart.scales).forEach(function (id) {
        var ticks = chart.scales[id].options.ticks;
        if (ticks.callback.localized) return;
        var format = ticks.callback;
        ticks.callback = function (value, index, values) {
            return localize(format.call(this, value, index, values));
        };
        ticks.callback.localized = true;
    });
}


function showStrValue(elem, label, strval, unit)
{
  elem.text = "<strong>" + label + "</strong>: " + strval + " " + unit;
}


function randomScalingFactor() {
  return Math.random().toFixed(1);
}


/*
 * Get unicode superscript version of number, period, or comma. (Chartjs canvas can't do superscript)
 */
function getUnicodeSuperscript(chr) {
  if (chr === '0') return '\u2070';
  if (chr === '1') return '\u00B9';
  if (chr === '2') return '\u00B2';
  if (chr === '3') return '\u00B3';
  if (chr === '4') return '\u2074';
  if (chr === '5') return '\u2075';
  if (chr === '6') return '\u2076';
  if (chr === '7') return '\u2077';
  if (chr === '8') return '\u2078';
  if (chr === '9') return '\u2079';
  if (chr === '.') return '\u22C5';
  if (chr === ',') return '\u1D112';
  if (chr === '-') return '\u207B';
  else return '';
}


/**
 * Converts input to unicode superscript.
 * @param num
 * @returns {string}
 */
function numToSuperscript(num) {
  var numStr = num.toString();
  var result = '';
  for (let i = 0; i < numStr.length; i++) {
    result += getUnicodeSuperscript(numStr.charAt(i));
  }
  return result;
}

/**
 * Converts number to scientific notation. Assumes logarithmic values (10, 1000, etc.)
 * e.g.: 1000 -> 10^3 with exponent represented by unicode superscript
 */
function convertValueToSuperscriptString(val) {
  let nZeros = Math.floor(Math.log10(val));
  let valStr = "10";
  if (nZeros < 0) {
    valStr += numToSuperscript("-") + numToSuperscript(Math.abs(nZeros));
  } else {
    valStr += numToSuperscript(nZeros);
  }
  return valStr;
}


function getLogTicks (chartObj) {
  // Replace ticks with pretty log values, up to max.
  const minVal = chartObj.ticks[0];
  const maxVal = chartObj.ticks.pop();
  const ticks = [
    1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 1e0,
    1e1, 1e2, 1e3, 1e4, 1e5,
    1e6, 1e7, 1e8, 1e9, 1e10, 1e11, 1e12,
  ];
  chartObj.ticks.splice(0, chartObj.ticks.length);

  for (let i=0; i < ticks.length; i++) {
    let val = ticks[i];
    if (val > maxVal) break;

    if (val >= minVal) {
      chartObj.ticks.push(val);
    }
  }
}


function getLogYAxisTicks (chartObj) {
  // Replace ticks with pretty log values, up to max. Inverted because y-axis log ticks stored largest to smallest.
  const maxVal = chartObj.ticks[0];
  const minVal = chartObj.ticks.pop();
  const ticks = [
    1e-10, 1e-9, 1e-8, 1e-7, 1e-6,  // don't go smaller because will get into fp/rounding errors
    1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 1e0,
    1e1, 1e2, 1e3, 1e4, 1e5,
    1e6, 1e7, 1e8, 1e9, 1e10
  ];
  chartObj.ticks.splice(0, chartObj.ticks.length);

  for (let i = ticks.length-1; i >= 0; i--)
  {
    let val = ticks[i];
    if (val < minVal) break;

    if (val <= maxVal)
    {
      chartObj.ticks.push(val);
    }
  }
}
