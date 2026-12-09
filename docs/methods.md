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

## Reference data and percentiles

ALEXA_500 contains 427 desktop screenshots of websites from the Alexa top 500 list, evaluated with AIM 2 on 10 June 2023. UIM reports the percentile of an image metric value as its mid-rank in this set: the share of reference values below the value plus half the share of reference values equal to it, multiplied by 100. Percentiles are available for the desktop image metrics of AIM 2. Metrics added in UIM have no reference values yet. Mobile evaluations have no reference set and therefore no percentiles.

## Labels

Each result can carry a label (good, normal, or bad) with a short description.

For the image metrics from AIM, the label ranges equal the quartiles of ALEXA_500. Good and bad mark the bottom and top quartile, and normal marks the middle half. Which end counts as good follows the literature cited for each metric, for example lower visual complexity. These labels locate a GUI within popular websites. No user study has validated them as thresholds of usability or aesthetics. UIM shows them for desktop GUIs only.

For the DOM metrics, the labels follow WCAG 2.2 success criteria and the Lighthouse legibility audit. They apply to desktop and mobile GUIs.

## Reproducibility

- Every report contains the UIM version (`uim_version`). URL captures also record the capture time and the user agent.
- The deep learning metrics run on the CPU by default. CPU inference reproduces the AIM 2 reference values. GPU inference (`UIM_DEVICE=cuda`) changes NIMA values by up to 0.002.
- UIM downloads model weights from a fixed AIM commit and verifies their SHA-256 checksums.
- GUI element detection runs RapidOCR on ONNX Runtime with up to 8 threads (`UIM_OCR_THREADS`). Thread counts from 1 to 16 gave identical results on one CPU. Results on other CPU architectures have not been compared.
- Live pages change between visits through new content, advertisements, experiments, and personalization. Capture each page once with `uim capture --dom`, evaluate the stored files, and publish them with the analysis where the license of the content permits.
- Font rendering differs between operating systems. Capture all pages of a study on one platform, for example in the Docker image.

## Limitations

- Image metrics analyze the first viewport. Content below the fold does not contribute.
- ALEXA_500 represents popular desktop websites of 2023. Other kinds of GUIs, such as mobile apps or dashboards, need their own reference data; `uim batch` computes the distribution of any screenshot set.
- Target size (m32) detects targets by element type and ARIA role. It misses elements that respond to clicks only through JavaScript event handlers. It does not apply the equivalent-control and essential exceptions of WCAG 2.2 SC 2.5.8. A small target nested in a larger target counts as intersecting it.
- Text contrast (m36) takes the most frequent screenshot color inside a text box as the background. Text on photographs and gradients has no determinable background and is reported separately. Opacity of ancestor elements and text shadows are ignored.
- Readability (m35) relies on word and sentence length. It is computed for English prose of at least 100 words.
- Mobile capture emulates Chromium on Android. Safari on iOS can render pages differently.

## Known issues

- Figure-ground contrast (m5) weights edges that disappear at low thresholds most. Higher values therefore indicate weaker edges. AIM 2 labels high values as good. This direction has not been checked against Miniukovich and De Angeli (2014).
- Subband entropy (m7) and feature congestion (m8) divide XYZ values in [0, 1] by a white point scaled to 100, so white has an L\* of about 9. UIM keeps the AIM 2 conversion until it has been compared with the MATLAB implementation of Rosenholtz et al. (2007).
- Contour density (m4) and figure-ground contrast (m5) use OpenCV Canny thresholds, which differ from the MATLAB thresholds of the original papers. Their absolute values are not comparable with the published distributions.
- WAVE (m10) maps achromatic pixels to the nearest chromatic WAVE color in RGB. A white page scores 0.461.
- Luminance standard deviation (m13) uses the Rec. 709 luma of gamma-encoded values.
- HSV average (m16) includes achromatic pixels with hue 0 in the circular mean of hue, which biases the mean toward red.
- Distinct RGB values (m3) counts colors above 2 pixels for mobile GUIs. Dynamic clusters (m12) uses 5 pixels for all GUIs.
- m1, m2, m3, m11, m12, and m20 report absolute sizes or counts. Their values depend on the number of pixels and are not comparable between desktop and mobile GUIs. Contour congestion (m6) uses a fixed distance of 20 pixels.
- Layout aesthetics (m28) computes equilibrium as the offset of the center of mass. It omits the division by the number of objects printed in Ngo et al. (2003).
