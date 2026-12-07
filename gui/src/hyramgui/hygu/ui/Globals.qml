/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 *
 * Application-wide singleton of UI design tokens: the single source of truth for
 * component styling. Reference as Globals.<token> (needs an `import "../"` reaching
 * hygu/ui). Every "property" (not "readonly property") is host-overridable — assign
 * once at startup in the root window's Component.onCompleted; derived tokens are
 * bindings, so overriding a base value propagates. Do NOT fork tokens into root-window
 * properties.
 */
pragma Singleton
import QtQuick
import QtQuick.Controls.Material 2.12

QtObject {
    // ==================== Platform ====================
    readonly property bool isWindows: Qt.platform.os === "windows"
    readonly property bool isMac: Qt.platform.os === "osx" || Qt.platform.os === "macos"

    // ==================== Theme ====================
    // Scaffolding: one light theme today, but no component holds a color literal, so the
    // whole theme contract is the color tokens below. A dark theme means a second set of
    // values plus Material.theme; theme/isDark are the switch point. Nothing reads them yet.
    // Blocker: HELPR's vendored Chart.js QML paints axes/grid/labels with "#000" literals.
    property string theme: "light"
    readonly property bool isDark: theme === "dark"

    // ==================== Colors: brand accent ====================
    // The color that says which app you are in. Each app samples its own from its logo and
    // sets all three at startup (darkened to clear 4.5:1 on white, which the raw logo values
    // don't). This default is a deliberately brand-neutral slate: a host app that forgets to
    // set an accent gets a plain unbranded one, not another app's identity. Whatever the hue,
    // keep it off the green end of the gradient — green already means "finished" in the queue.
    property color color_accent: "#4a5b6e"
    property color color_accent_hover: "#374553"
    // Pale wash of the accent: active nav item, selected table row.
    property color color_accent_tint: "#dfe4ea"
    // The done part of a progress fill, painted over the tint the running row already
    // wears: the same tint carried a third of the way to the accent, so the boundary
    // between done and remaining is legible without introducing a second color. Mixed
    // toward the accent rather than darkened -- darkening a pale tint drops its
    // saturation and lands on gray, which reads as disabled rather than as progress.
    // Derived, so an app that sets its own accent gets a fill in its own hue.
    property color color_accent_fill: Qt.tint(color_accent_tint,
                                              Qt.rgba(color_accent.r, color_accent.g,
                                                      color_accent.b, 0.32))

    // ==================== Colors: status & text ====================
    // Body text: near-black, warmed toward the neutral ramp so it doesn't punch a hole.
    property string color_primary: "#111a1d"
    // Red 800, not Material's 500: painted as error text, where 500 fails AA on white (3.68:1).
    property color color_danger: "#c62828"
    property color color_danger_bg: Material.color(Material.Red, Material.Shade100)
    // Soft fill of a destructive button: loud enough to warn, quiet in a form full of them.
    property color color_danger_soft: Material.color(Material.Red, Material.Shade300)
    property color color_info: Material.color(Material.Blue)
    // Green 700, not Material's 500: painted on the page, where 500 fails even 3:1 (2.71:1).
    property color color_success: "#306e32"
    property color color_progress: Material.color(Material.Orange)
    property color color_disabled: Material.color(Material.Grey, Material.Shade700)
    // De-emphasized text (sub-section titles, read-only values). Dark enough to clear 4.5:1
    // on the read-only input box, the darkest ground it lands on — not just the page.
    property color color_text_muted: "#5f6b6f"
    property string color_warning: "lightyellow"
    property string color_text_info: "black"
    // Amber dark enough to clear 4.5:1 on the color_warning pill.
    property string color_text_warning: "#8a6508"
    // Subdued body copy (queue status lines); darker than color_text_muted.
    property string color_text_secondary: "#3d484c"
    // Label/icon painted ON an accent fill (a primary button), not on a surface.
    property color color_on_accent: "white"
    property string color_text_danger: "white"

    // Status-indexed arrays. Index: 0=error, 1=good, 2=info, 3=warning.
    property var color_levels: [color_danger, color_primary, color_info, color_warning]
    property var color_text_levels: [color_text_danger, color_text_info, color_text_info, color_text_warning]

    // ==================== Colors: chrome & surfaces ====================
    // One neutral ramp, biased slightly toward the brand teal.
    // Section titles; clears 4.5:1 on the page (a bold heading isn't WCAG "large text").
    property color headerColor: "#3d484c"
    // The page. Faintly cyan to agree with the logo.
    property color formBgColor: "#fcfdfe"
    property color btnColorDefault: Material.color(Material.Grey, Material.Shade200)
    property color sideMenuColor: "#EBF4F4"
    property color color_header_bg: "white"
    property color color_input_bg: "white"
    property color color_input_error_bg: "#fdecec"
    // Read-only text input: visibly not-editable, still legible.
    property color color_input_readonly_bg: "#eef1f2"
    property color color_border: "#dbe2e5"
    // Heavier border for a boxed sub-form (point/occupant/ignition rows).
    property color color_border_strong: "#9fb0b6"
    // Hairline between stacked sections; lighter than a control border.
    property color color_divider: "#e2e8ea"
    // Fill of a boxed sub-form: a shade off the page, so the box reads as inset.
    property color color_surface_sunken: "#f5f8f9"
    // Table header / zebra cell fill.
    property color color_surface_alt: "#f7f9fa"
    // Shows through a table's cell spacing, painting the grid lines.
    property color color_grid_line: "#eef2f4"

    // ==================== Colors: charts ====================
    // A chart paints itself on a canvas rather than being styled by QML, so its ink has
    // to be named somewhere it can reach. These are tokens for the same reason as
    // everything above: a second theme is a second set of values, and charts that spell
    // their axes "#000" are exactly what stands between here and one.
    property color color_chart_bg: color_header_bg
    // Axis titles, tick labels, anything read as text on a chart.
    property color color_chart_ink: color_primary
    // The axis line itself, and any rule drawn as structure rather than as data.
    property color color_chart_axis: color_border_strong
    // Annotations over the data: statistic markers, "n samples" captions.
    property color color_chart_annotation: color_text_muted

    // Tooltip pill. Both ends pinned because Material paints its label with
    // Material.foreground (the near-black body ink the host sets) on a dark pill — dark on
    // dark, 2.85:1. White on this ground reads 9.42:1. See Tip.qml.
    property color color_tooltip_bg: "#3d484c"
    property color color_tooltip_text: "white"

    // ==================== Font Sizes ====================
    // ONE scale, in pixels: assign to font.pixelSize, never font.pointSize (a test enforces
    // it). Points render a third larger off macOS — Qt scales pointSize by logical DPI,
    // which it reports as 72 on macOS vs 96 elsewhere; pixelSize is DPI-independent.
    property int fontSizeXS: 10
    property int fontSizeSm: 12
    property int fontSizeBase: 13
    property int fontSizeMd: 14
    property int fontSizeLg: 16
    property int fontSizeXL: 18
    property int fontSizeXXL: 20

    // Named sizes, kept for meaning; each is a plain pixel value on the scale above.
    property int labelFontSize: fontSizeBase
    property int inputTopLabelFontSize: fontSizeSm
    // Value text inside a text input.
    property int inputFontSize: fontSizeMd
    // Floor for the auto-fit shrink a text input applies to values too long for its box
    // (long scientific notation, e.g. a Paris-law coefficient) before it would clip.
    property int inputFontSizeMin: fontSizeSm
    property int contentFontSize: fontSizeBase
    property int header1FontSize: fontSizeXXL

    // Padding, not fonts: genuinely per-platform.
    property int headerTopPadding: isMac ? 16 : 12
    property int lgBtnBottomPadding: isMac ? 2 : 4

    // ==================== Typography roles ====================
    // Components pick a role, not a number. Restyling the type is repointing these bindings.
    property int fontDisplay: fontSizeXXL     // about/page display heading
    property int fontTitle: fontSizeXL        // dialog title bars
    property int fontH1: fontSizeLg           // section title (SectionHeader level 1)
    property int fontH2: fontSizeMd           // subsection title
    property int fontH3: fontSizeSm           // small uppercase label
    property int fontH4: fontSizeBase         // inline-rule subsection
    property int fontBody: contentFontSize
    property int fontLabel: labelFontSize
    property int fontCaption: fontSizeXS

    property font paramFont: Qt.font({bold: false, italic: false, pixelSize: 14})
    property font paramFontBold: Qt.font({bold: true, italic: false, pixelSize: 14})

    // ==================== Spacing scale ====================
    // A 4pt rhythm; quote a token so rhythm is tunable in one place. Space that RESERVES
    // room (clearing a control, aligning a column) is not rhythm and stays a literal.
    property int spaceXxs: 2
    property int spaceXs: 4
    property int spaceSm: 8
    property int spaceMd: 12
    property int spaceLg: 16
    property int spaceXl: 20
    property int spaceXxl: 40

    // Gap above a section header: full for a section, half for a sub-section, a quarter for a
    // small label, so the gap says how far up the hierarchy the heading sits. Don't override;
    // a heading needing no gap is a suppression, written topPad: 0.
    property int sectionGap: 32

    // ==================== Layout Widths ====================
    property int paramLabelWidth: 120
    property int shortInputW: 70

    // Fixed width keeps distribution sub-parameter columns aligned between rows.
    property int distParamW: 98
    property int medInputW: 105
    property int longInputW: 220
    property int defaultSelectorW: 130
    // Wider than medInputW on purpose: holds a value like 1.2345e-05 without scrolling.
    property int defaultInputW: 120
    // The uncertainty selector holds "Aleatory"/"Epistemic" under an "Uncertainty" label
    // (~73px); narrower than a general selector so the widest distribution rows fit smaller
    // screens without scrolling sideways.
    property int uncertaintyInputW: 92
    // Holds the longest distribution option, "Deterministic", in full with the dropdown
    // arrow beside it rather than under it (~116px measured; margin left for a wider
    // platform font).
    property int distributionInputW: 128
    property int sectionW: 800

    // Indent of the alert row under a param input: clears the label.
    property int alertIndent: paramLabelWidth + 5

    // ==================== Control sizing ====================
    // Single source of truth for the VISIBLE height of every interactive form control, so
    // they line up in a row. Material 'Filled' controls add ~6px vertical insets, so each
    // control zeroes its insets (see DenseComboBox, StringTextField, buttons) to make the
    // painted box equal this.
    property int controlHeight: 32

    property int inputFieldHeight: controlHeight
    property int inputFieldPadding: 5
    // Compact horizontal padding leaves room for scientific notation.
    property int inputFieldPaddingH: 8
    property int paramRowHeight: isWindows ? 34 : 34
    property int paramRowErrorHeight: isWindows ? 62 : 60
    property int choiceRowHeight: controlHeight

    // ==================== Button heights ====================
    // Buttons declare an intrinsic implicitHeight rather than borrowing parent.height, which
    // left them short of their row and let them balloon when tallest. md tracks controlHeight
    // so buttons sit flush with adjacent inputs; all three are visible heights (insets zeroed).
    property int buttonHeightSm: 26
    property int buttonHeight: controlHeight            // md
    property int buttonHeightLg: 40                     // primary CTAs (e.g. Analyze)

    // ==================== Header / menu bar ====================
    // The top strip. headerBarHeight sets HeaderBar's implicitHeight (a Control's height
    // floor). headerBarGap anchors the toolbar at the menu bar's implicitWidth + gap, so
    // adding/renaming a menu can't slide its titles under the icons.
    property int headerBarHeight: 40
    property int headerBarGap: spaceXxl
    property int headerBarPadding: spaceXl

    // ==================== Interaction states ====================
    // Hover/press/disabled, framework-wide: a button lifts on hover, settles flat when
    // pressed; anything disabled fades as a whole rather than greying each part.
    property real disabledOpacity: 0.45
    property int elevationRest: 1
    property int elevationHover: 3
    property int elevationPressed: 0

    // ==================== Tooltips ====================
    // One open delay for every tooltip. No auto-hide: it stays while the pointer rests, as
    // help text is often longer than a timeout allows for reading.
    property int tooltipDelay: 400

    // How long a number box stays red, with its tip shown, after refusing an entry.
    property int inputRejectFlashMs: 1500
}
