# Methods and limitations

This page describes how UIM prepares its inputs, how it computes percentiles and labels, and where the metrics have known limits. Reports that use UIM can cite these settings directly.

## Inputs

UIM accepts two kinds of input:

- **Screenshot.** UIM computes the image metrics and, if needed, detects GUI elements (segments) in the image.
- **URL.** UIM loads the page in Chromium, takes a screenshot of the first viewport, and records a snapshot of the rendered document (DOM). It then computes the image metrics on the screenshot and the DOM metrics on the snapshot.

## Normalization

UIM evaluates every GUI at a canonical viewport size:

| GUI type | Viewport (CSS pixels) |
| --- | --- |
| Desktop | 1280 × 800 |
| Mobile | 390 × 844 |

UIM scales a screenshot by the smallest factor at which it covers the viewport, preserving the aspect ratio, and crops the top-left viewport area. A 2560 × 1600 screenshot from a display with a device pixel ratio of 2 becomes 1280 × 800. A 1170 × 2532 phone screenshot becomes 390 × 844. A full-page screenshot becomes its first viewport. UIM rejects screenshots smaller than the viewport and composites transparent images on white. Several metrics depend on the number of pixels, for example the file size metrics m1 and m2. Normalization makes their values comparable with the reference data.

## URL capture

UIM captures pages with Playwright and Chromium using these settings:

| Setting | Value |
| --- | --- |
| Viewport | 1280 × 800 (desktop) or 390 × 844 (mobile) CSS pixels |
| Device pixel ratio | 1 |
| Mobile emulation | Touch events, mobile viewport handling, and an Android Chrome user agent for mobile; a Windows Chrome user agent for desktop |
| Locale and color scheme | `en-US`, light |
| Motion | `prefers-reduced-motion: reduce`; CSS animations stopped in screenshots; text caret hidden |
| Waiting | `load` event, then up to 10 s until the network is idle, then 1.5 s |
| Timeout | 30 s; on timeout, UIM captures the content rendered so far |

Cookie banners and other overlays are captured as rendered. The results therefore describe what a first-time visitor sees.

Chromium's mobile emulation zooms out pages that are wider than the screen and do not set an initial scale, as mobile browsers do. The screenshot shows the zoomed-out page in this case. The DOM snapshot reports all positions and font sizes in screenshot pixels, which equal CSS pixels multiplied by the page scale.

## DOM snapshot

The snapshot contains the following elements of the rendered page:

- **Interactive targets:** links with `href`, buttons, form controls except hidden inputs, `summary` elements, and elements with the ARIA roles button, link, checkbox, radio, switch, tab, menuitem, and option.
- **Text:** every visible text node with its bounding box, character count, computed font size and weight, and text color.
- **Images:** bounding box, `alt` attribute, and role.
- **Document properties:** language, viewport meta element, document width, layout viewport width, and the prose of paragraphs, list items, block quotes, definitions, and figure captions.

UIM excludes elements that are hidden by CSS, have zero size, are inside `aria-hidden` subtrees, or are disabled. It also excludes targets smaller than 2 pixels in one dimension, which is the usual size of screen-reader-only content. An element is obscured if another element, such as a modal or a cookie banner, is on top of its center. Obscured elements are excluded from the DOM metrics. UIM converts every CSS color, including `oklch()` and `color()` values, to sRGB by drawing it on a canvas.

### Snapshot version 2

Snapshot version 2 adds the elements that m37 to m41 and the consistency checks need:

- **Icons:** inline SVGs, images, icon-font glyphs, and CSS mask or background icons of 6 to 64 CSS pixels. Icon-font glyphs are characters of the Unicode Private Use Area or lowercase ligature words in an element whose first font family is an icon font, for example Material Icons. Each icon has a glyph key (equal keys mean the same glyph), its paint colors, the color behind it, and whether it is decorative.
- **Targets** gain their destination, visible text, an approximate accessible name, their icon, the group they belong to (list, menu, table, toolbar), their landmark, their state (current, selected, pressed, checked, or a state class), how a tooltip was found, and whether a link sits in running text (an inline link whose nearest block holds at least 20 characters outside links).
- **Tooltips:** capture reads `title` attributes, SVG `title` elements, ARIA tooltips, and the attributes and classes of common tooltip libraries. It then hovers up to 10 icon-only controls without such a tooltip and records whether a tooltip appears within 700 ms. The hover detection stops after 12 s per page. Controls that were not hovered remain undetermined.
- **Buttons and form fields** with their CSS size, font, corner radius, padding, and background.
- **Links in text** with the colors and the style differences relative to the nearest block ancestor, as in the axe-core rule link-in-text-block.
- **State indicators:** targets in a state and up to three peers of the same group without a state, with the computed styles of both.
- **Layout boxes** (text blocks, media, controls, and containers), **landmarks**, **labels** (headings, table headers, legends, and similar elements), and **abbreviations** (`abbr` elements with a title).

Metrics that need version 2 report an error for older snapshots and ask for a new capture.

## Consistency across pages

`uim consistency` compares the snapshots of several pages. Button and field heights are clustered with a tolerance of 1 CSS pixel. The limit of 3 heights is a UIM convention. Design systems differ: Material Design 3 has one height for its common buttons, and IBM Carbon has six. Landmarks are matched across pages by role and label. Unlabeled landmarks are matched by role and order, counted separately inside and outside the main landmark. This order match applies only if every page has the same number of such landmarks; otherwise the details list them as not matched, because navigation boxes inside articles vary between pages. A landmark moves if its left or right edge differs by more than 1 CSS pixel between pages, analogous to the margin analysis of SHERLOCK (Mahajan and Shneiderman, 1997). The main landmark is reported in the grid details, because home pages often use a different content width. The navigation check compares the relative order of the links that two pages share inside navigation landmarks (WCAG 2.2 SC 3.2.3). The identification check compares the accessible names of links with the same destination and of icon-only controls with the same glyph inside the same repeated landmark (SC 3.2.4). The abbreviation check runs the rules of m41 on the interface labels of all English pages, selected as in m41: controls, navigation links, and headings of at most 6 words.

## Reference data and percentiles

ALEXA_500 contains 427 desktop screenshots of websites from the Alexa top 500 list, evaluated with AIM 2 on 10 June 2023. UIM reports the percentile of an image metric value as its mid-rank in this set: the share of reference values below the value plus half the share of reference values equal to it, multiplied by 100. Percentiles are available for the desktop image metrics of AIM 2. Metrics added in UIM have no reference values yet. Mobile evaluations have no reference set and therefore no percentiles.

## Labels

Each result can carry a label (good, normal, or bad) with a short description.

For the image metrics from AIM, the label ranges equal the quartiles of ALEXA_500. Good and bad mark the bottom and top quartile, and normal marks the middle half. Which end counts as good follows the literature cited for each metric, for example lower visual complexity. These labels locate a GUI within popular websites. No user study has validated them as thresholds of usability or aesthetics. UIM shows them for desktop GUIs only.

For the DOM metrics, the labels follow WCAG 2.2 success criteria and the Lighthouse legibility audit. They apply to desktop and mobile GUIs.

## Reproducibility

- Every report contains the UIM version (`uim_version`) and the versions of Python and of the packages that can change results (`environment`). URL captures also record the capture time and the user agent.
- The deep learning metrics run on the CPU by default. CPU inference reproduces the AIM 2 reference values. GPU inference (`UIM_DEVICE=cuda`) changes NIMA values by up to 0.002.
- UIM downloads model weights from fixed commits of AIM (m9, m18, and m30) and of idealo/image-quality-assessment (m42) and verifies their SHA-256 checksums.
- GUI element detection runs RapidOCR on OpenVINO with f32 precision and up to 8 threads (`UIM_OCR_THREADS`). Thread counts from 1 to 16 gave bitwise identical results on one CPU. On ARM64 (the macOS CI runner), the detected elements differ slightly from x86-64: on the test screenshots, m22 differs by up to 0.5 %, some counts of m21 change, and the m25 visualizations differ in up to 0.2 % of the pixels.
- Floating-point results of other metrics can differ in the last digits between CPU architectures. m20 differs by 1.1e-5 (relative) between x86-64 and ARM64.
- Live pages change between visits through new content, advertisements, experiments, and personalization. Capture each page once with `uim capture --dom`, evaluate the stored files, and publish them with the analysis where the license of the content permits.
- Font rendering differs between operating systems. Capture all pages of a study on one platform, for example in the Docker image.

## Limitations

- Image metrics analyze the first viewport. Content below the fold does not contribute.
- ALEXA_500 represents popular desktop websites of 2023. Other kinds of GUIs, such as mobile apps or dashboards, need their own reference data; `uim batch` computes the distribution of any screenshot set.
- Target size (m32) detects targets by element type and ARIA role. It misses elements that respond to clicks only through JavaScript event handlers. It does not apply the equivalent-control and essential exceptions of WCAG 2.2 SC 2.5.8. A small target nested in a larger target counts as intersecting it.
- Text contrast (m36) takes the most frequent screenshot color inside a text box as the background. Text on photographs and gradients has no determinable background and is reported separately. Opacity of ancestor elements and text shadows are ignored.
- Readability (m35) relies on word and sentence length. It is computed for English prose of at least 100 words.
- Mobile capture emulates Chromium on Android. Safari on iOS can render pages differently.
- Icons (m37) are detected by element type, size, icon fonts, and CSS. Accessible names are approximated from the DOM and can differ from the accessibility tree of a browser. Tooltip detection by hovering covers up to 10 controls per page and no tooltips that need keyboard focus. Perimetric complexity and edge density have no validated thresholds for interface icons.
- Use of color (m38) reads computed styles at rest. Cues that appear only on hover or focus, colors inside images and gradients, and states without peers are not rated.
- Component consistency (m39) and the consistency checks count buttons by element type, ARIA role, and the styles of links that look like buttons. The limits for distinct heights (good up to 3, bad from 5) and for near-duplicate heights (15 %) have no empirical basis.
- Alignment (m40) compares box edges. The near-miss rule is a heuristic without validation, and intended offsets of 2 or 3 pixels are reported as well.
- Abbreviation consistency (m41) covers English. It reads the labels of controls, navigation, and headings of at most 6 words. Links in running text and links directly in the main landmark count as page content and are skipped. A dictionary abbreviation matches only its listed expansions. The period rule needs candidate words of one stem, and an acronym needs another complete label as its full form. The dictionary is incomplete, and the period and acronym rules are heuristics. The metric cannot tell whether an abbreviation and a full form refer to the same concept.

## Known issues

- Figure-ground contrast (m5) weights edges that disappear at low thresholds most. High values mean that weak edges dominate, which is low figure-ground contrast. The papers weight in the same direction and report positive correlations with aesthetics ratings, so UIM judges high values as good. UIM uses the AVI '14 weights. CHI '15 prints other weights.
- Subband entropy (m7) and feature congestion (m8) follow the MATLAB implementation of Rosenholtz et al. (2007), which divides XYZ values in [0, 1] by a white point scaled to 100. White therefore has an L of about 9, and the values differ from CIE L\*a\*b\*. The feature congestion coefficients were calibrated on this scale, so UIM keeps it.
- Contour density (m4) and figure-ground contrast (m5) use OpenCV Canny with fixed thresholds on the raw Sobel magnitude, sigma 2, and the L1 norm. The MATLAB Canny of the papers uses thresholds relative to the maximum gradient magnitude, sigma sqrt(2), and the L2 norm. Absolute values are not comparable with the published distributions. The mobile thresholds 50/50 of m4 are unpublished. NordiCHI '14 states settings identical to AVI '14.
- Color preference (m10) uses the min-max scaled mean preference ratings of Fig. 1C of Palmer and Schloss (2010). The ratings are digitized from the figure (`scripts/digitize_m10_ratings.py`) and differ from the AIM 2 table by a median of 0.11 rating units. The colors are the CIE 1931 xyY coordinates of Table S1 of the supporting information. Each pixel maps to the nearest table color by Delta E76 in CIELAB. The table colors are converted relative to the white of the display of the experiment (x = 0.312, y = 0.318, Y = 119.0 cd/m²), and the pixels relative to the sRGB white. The WAVEs of Fig. 1D correlate with the ratings at r = .89. The 32 colors are chromatic, so achromatic pixels map to chromatic entries without empirical basis. A white page scores 0.705 (Light Cyan, Delta E76 of 32.5).
- Color harmony (m20) implements the harmony function and the hue shift of Cohen-Or et al. (2006) without the graph-cut step. The orientation is searched on a grid of 1 degree. The hue shift leaves hues inside the template unchanged.
- NIMA (m42) rates screenshots with a model that was trained on photographs (AVA). The whole screenshot is resized to 224 × 224 pixels, so text and small elements are not resolved. On ALEXA_500, m42 and m18 correlate at Spearman ρ = 0.71.
- Luminance standard deviation (m13) uses the Rec. 709 luma of gamma-encoded values. The papers give no formula. The authors dropped this measure (AVI '14, p. 157). The metadata gives no judgment for its value ranges.
- HSV average (m16) includes achromatic pixels with hue 0 in the circular mean of hue, which biases the mean toward red.
- Distinct RGB values (m3) counts colors above 2 pixels for mobile GUIs. Dynamic clusters (m12) uses 5 pixels for all GUIs, as NordiCHI '14 (p. 37) does. m12 uses sequential leader clustering with Euclidean distance. The papers unite colors recursively with a per-channel criterion.
- PNG file size (m1) encodes the pixels as RGB with one filter per row, chosen by the libpng heuristic (smallest sum of absolute differences, ties to the lowest filter type), and compresses them with libdeflate at level 6 (`deflate` package, pinned). libdeflate produces the same output on all CPU architectures (libdeflate NEWS, version 0.8), so m1 is identical on all platforms. A new libdeflate version can change the size.
- m1, m2, m3, m11, m12, and m20 report absolute sizes or counts. Their values depend on the number of pixels and are not comparable between desktop and mobile GUIs. Contour congestion (m6) uses a fixed distance of 20 pixels.
- Layout aesthetics (m28) follows Ngo, Teo, and Byrne (2000, AMCS 10(2)) and Ngo and Byrne (2001, AMCS 11(2)). Equilibrium has no division by the number of objects (Eqs. 5-7 of the 2001 paper); the Visual Mathematics version prints it. Regularity of one object is 0.5 (Eq. 24). Homogeneity assigns each object to the quadrant of its center and rounds n/4 down. Symmetry sums arctan(|dy|/|dx|) over objects, so each term of Eq. 9 is at most pi/2. The 2003 Information Sciences paper, the standard reference for the 14 measures, was not available for verification.
