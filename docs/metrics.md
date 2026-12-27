# Metrics reference

UIM provides 42 metrics in 5 categories. This page is generated from the `metadata.json` file of each metric by `scripts/gen_metrics_reference.py`.

Image metrics need a screenshot. Image + segments metrics also need the GUI element detection, which UIM runs automatically. URL (DOM) metrics analyze the rendered document and need a URL as input. Score ranges of image metrics come from AIM and apply to desktop screenshots only; ranges of DOM metrics follow WCAG 2.2 and apply to both GUI types.

## Overview

| ID | Metric | Category | Input | GUI types | Speed | License |
| --- | --- | --- | --- | --- | --- | --- |
| m1 | [PNG file size](#m1-png-file-size) | Color Perception | Image | desktop, mobile | fast | MIT |
| m2 | [JPEG file size](#m2-jpeg-file-size) | Perceptual Fluency | Image | desktop, mobile | fast | MIT |
| m3 | [Distinct RGB values](#m3-distinct-rgb-values) | Color Perception | Image | desktop, mobile | fast | MIT |
| m4 | [Contour density](#m4-contour-density) | Perceptual Fluency | Image | desktop, mobile | fast | MIT |
| m5 | [Figure-ground contrast](#m5-figure-ground-contrast) | Perceptual Fluency | Image | desktop, mobile | fast | MIT |
| m6 | [Contour congestion](#m6-contour-congestion) | Perceptual Fluency | Image | desktop, mobile | medium | MIT |
| m7 | [Subband entropy](#m7-subband-entropy) | Perceptual Fluency | Image | desktop, mobile | medium | MIT |
| m8 | [Feature congestion](#m8-feature-congestion) | Perceptual Fluency | Image | desktop, mobile | medium | MIT |
| m9 | [UMSI (Unified Model of Saliency and Importance)](#m9-umsi-unified-model-of-saliency-and-importance) | Perceptual Fluency | Image | desktop | medium | NOASSERTION, no commercial use |
| m10 | [Color preference](#m10-color-preference) | Color Perception | Image | desktop, mobile | fast | MIT |
| m11 | [Static clusters](#m11-static-clusters) | Color Perception | Image | desktop, mobile | fast | MIT |
| m12 | [Dynamic clusters](#m12-dynamic-clusters) | Color Perception | Image | desktop, mobile | medium | MIT |
| m13 | [Luminance standard deviation](#m13-luminance-standard-deviation) | Color Perception | Image | desktop, mobile | fast | MIT |
| m14 | [LAB average and standard deviation](#m14-lab-average-and-standard-deviation) | Color Perception | Image | desktop, mobile | fast | MIT |
| m15 | [Colorfulness (Hasler and Süsstrunk)](#m15-colorfulness-hasler-and-susstrunk) | Color Perception | Image | desktop, mobile | fast | MIT |
| m16 | [HSV average and standard deviation](#m16-hsv-average-and-standard-deviation) | Color Perception | Image | desktop, mobile | fast | MIT |
| m17 | [Distinct values of Hue, Saturation, and Value](#m17-distinct-values-of-hue-saturation-and-value) | Color Perception | Image | desktop, mobile | fast | MIT |
| m18 | [NIMA (Neural IMage Assessment)](#m18-nima-neural-image-assessment) | Aesthetics | Image | desktop, mobile | fast | NOASSERTION, no commercial use |
| m19 | [Distinct RGB values per dynamic cluster](#m19-distinct-rgb-values-per-dynamic-cluster) | Color Perception | Image | desktop, mobile | medium | MIT |
| m20 | [Color harmony](#m20-color-harmony) | Color Perception | Image | desktop, mobile | slow | MIT |
| m21 | [Grid quality](#m21-grid-quality) | Perceptual Fluency | Image + segments | desktop | fast | MIT AND Apache-2.0 |
| m22 | [White space](#m22-white-space) | Perceptual Fluency | Image + segments | desktop | fast | MIT AND Apache-2.0 |
| m23 | [Color blindness](#m23-color-blindness) | Accessibility | Image | desktop, mobile | fast | MIT AND BSD-3-Clause |
| m24 | [AIM legacy segmentation](#m24-aim-legacy-segmentation) | Perceptual Fluency | Image | desktop, mobile | fast | MIT |
| m25 | [UIED segmentation](#m25-uied-segmentation) | Perceptual Fluency | Image + segments | desktop, mobile | fast | MIT AND Apache-2.0 |
| m26 | [Mirror symmetry (contour pixel)](#m26-mirror-symmetry-contour-pixel) | Perceptual Fluency | Image | desktop, mobile | fast | MIT |
| m27 | [Quadtree decomposition](#m27-quadtree-decomposition) | Aesthetics | Image | desktop, mobile | medium | MIT |
| m28 | [Layout aesthetics (Ngo et al.)](#m28-layout-aesthetics-ngo-et-al) | Aesthetics | Image + segments | desktop, mobile | fast | MIT AND Apache-2.0 |
| m29 | [Fractal dimension](#m29-fractal-dimension) | Aesthetics | Image | desktop, mobile | fast | MIT |
| m30 | [MD-EAM (Multi-Duration Element Attention Model)](#m30-md-eam-multi-duration-element-attention-model) | Perceptual Fluency | Image | desktop | medium | NOASSERTION, no commercial use |
| m31 | [Text contrast (image-based)](#m31-text-contrast-image-based) | Accessibility | Image + segments | desktop, mobile | fast | MIT AND Apache-2.0 |
| m32 | [Target size](#m32-target-size) | Accessibility | URL (DOM) | desktop, mobile | fast | MIT |
| m33 | [Text size](#m33-text-size) | Accessibility | URL (DOM) | desktop, mobile | fast | MIT |
| m34 | [Mobile viewport and reflow](#m34-mobile-viewport-and-reflow) | Accessibility | URL (DOM) | mobile | fast | MIT |
| m35 | [Readability](#m35-readability) | Accessibility | URL (DOM) | desktop, mobile | fast | MIT |
| m36 | [Text contrast (DOM-based)](#m36-text-contrast-dom-based) | Accessibility | URL (DOM) | desktop, mobile | fast | MIT |
| m37 | [Icons](#m37-icons) | Accessibility | URL (DOM) | desktop, mobile | fast | MIT |
| m38 | [Use of color](#m38-use-of-color) | Accessibility | URL (DOM) | desktop, mobile | fast | MIT |
| m39 | [Component consistency](#m39-component-consistency) | Consistency | URL (DOM) | desktop, mobile | fast | MIT |
| m40 | [Alignment](#m40-alignment) | Consistency | URL (DOM) | desktop, mobile | fast | MIT |
| m41 | [Abbreviation consistency](#m41-abbreviation-consistency) | Consistency | URL (DOM) | desktop, mobile | fast | MIT |
| m42 | [NIMA aesthetics (MobileNet)](#m42-nima-aesthetics-mobilenet) | Aesthetics | Image | desktop, mobile | fast | MIT AND Apache-2.0 |

## Accessibility

### m23 Color blindness

A physiologically-based model for simulation of color vision deficiency.

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 4/5. Relevance: 5/5.

License: MIT AND BSD-3-Clause.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m23_0 | Protanopia | b64 | Red-green color blindness, lack of Long-wavelength (L, ~red) cone cells in the retina |  |
| m23_1 | Deuteranopia | b64 | Red-green color blindness, lack of Medium-wavelength (M, ~green) cone cells in the retina |  |
| m23_2 | Tritanopia | b64 | Blue-yellow color blindness, lack of Short-wavelength (S, ~blue) cone cells in the retina |  |

References:

1. Machado, G.M., Oliveira, M.M., and Fernandes, L.A.F. (2009). A Physiologically-based Model for Simulation of Color Vision Deficiency. IEEE Transactions on Visualization and Computer Graphics, 15(6), 1291-1298. <https://doi.org/10.1109/TVCG.2009.113>

### m31 Text contrast (image-based)

Contrast ratio between text and background of each text element, estimated from the screenshot pixels, and the shares of text elements below the WCAG 2.2 AA thresholds of 4.5:1 and 3:1 (Success Criterion 1.4.3).

Input: Image + segments. GUI types: desktop, mobile. Speed: fast. Evidence: 4/5. Relevance: 5/5.

License: MIT AND Apache-2.0.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m31_0 | Number of text elements analyzed | int | Text elements of the segmentation with both box sides of at least 3 px inside the image. |  |
| m31_1 | Share of text below 4.5:1 | float | Share of analyzed text elements with an estimated contrast ratio below 4.5:1, the AA minimum for text that is not large (SC 1.4.3). | good: 0 (All text reaches 4.5:1)<br>normal: above 0 to 1 (Some text below 4.5:1 (passes AA only if large)) |
| m31_2 | Share of text below 3:1 | float | Share of analyzed text elements with an estimated contrast ratio below 3:1, the AA minimum for large text (SC 1.4.3). | good: 0 (No text below 3:1)<br>bad: above 0 to 1 (Some text below 3:1 (fails AA unless exempt, for example logotypes)) |
| m31_3 | Median contrast ratio | float | Median of the estimated contrast ratios of the analyzed text elements (1 to 21). |  |
| m31_4 | Text elements by contrast | b64 | Text element boxes colored green (at least 4.5:1), orange (3:1 to 4.5:1), or red (below 3:1). |  |

References:

1. W3C (2023). Web Content Accessibility Guidelines (WCAG) 2.2. W3C Recommendation, 5 October 2023. <https://www.w3.org/TR/WCAG22/>
2. Otsu, N. (1979). A Threshold Selection Method from Gray-Level Histograms. IEEE Transactions on Systems, Man, and Cybernetics, 9(1), 62-66. <https://doi.org/10.1109/TSMC.1979.4310076>

### m32 Target size

Size and spacing of interactive targets in the first viewport, checked against WCAG 2.2 Success Criteria 2.5.8 (AA, 24 x 24 CSS px with spacing exception) and 2.5.5 (AAA, 44 x 44 CSS px).

Input: URL (DOM). GUI types: desktop, mobile. Speed: fast. Evidence: 4/5. Relevance: 5/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m32_0 | Number of interactive targets | int | Links, buttons, form controls, and elements with interactive roles in the first viewport. |  |
| m32_1 | Targets failing WCAG 2.2 SC 2.5.8 | float | Share of targets smaller than 24 x 24 CSS px whose 24 px circle intersects another target or the circle of another undersized target. Inline links in text are exempt. | good: 0 (All targets pass)<br>bad: above 0 to 1 (Some targets are too small and too close to others) |
| m32_2 | Targets smaller than 44 x 44 CSS px | float | Share of targets below the WCAG 2.2 SC 2.5.5 (AAA) size. | good: 0 (All targets are at least 44 x 44 px)<br>normal: above 0 to 1 (Some targets are smaller than 44 x 44 px) |
| m32_3 | Median target size | float | Median of the shorter side of the target bounding boxes, in CSS px. | bad: 0 to 23.99 (Below 24 px)<br>normal: 24 to 43.99 (24 to 44 px)<br>good: at least 44 (44 px or larger) |
| m32_4 | Target size visualization | b64 | Red: fails SC 2.5.8. Orange: smaller than 44 px. Green: 44 px or larger. |  |

References:

1. W3C (2023). Web Content Accessibility Guidelines (WCAG) 2.2. W3C Recommendation, 5 October 2023. <https://www.w3.org/TR/WCAG22/>
2. Parhi, P., Karlson, A. K., and Bederson, B. B. (2006). Target Size Study for One-Handed Thumb Use on Small Touchscreen Devices. In Proceedings of the 8th Conference on Human-Computer Interaction with Mobile Devices and Services (MobileHCI '06), pp. 203-210. ACM. <https://doi.org/10.1145/1152215.1152260>
3. Fitts, P. M. (1954). The Information Capacity of the Human Motor System in Controlling the Amplitude of Movement. Journal of Experimental Psychology, 47(6), 381-391. <https://doi.org/10.1037/h0055392>

### m33 Text size

Computed font size of the visible text in the first viewport, weighted by the number of characters.

Input: URL (DOM). GUI types: desktop, mobile. Speed: fast. Evidence: 4/5. Relevance: 4/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m33_0 | Median font size | float | Median computed font size in CSS px, weighted by characters. | bad: 0 to 11.99 (Small (below 12 px))<br>normal: 12 to 15.99 (Medium (12 to 16 px))<br>good: at least 16 (16 px or larger) |
| m33_1 | Text smaller than 12 CSS px | float | Share of characters below 12 CSS px. Lighthouse fails pages above 40%. | good: 0 to 0.4 (Legible)<br>bad: 0.4001 to 1 (More than 40% of the text is below 12 px) |
| m33_2 | Text smaller than 16 CSS px | float | Share of characters below the default browser font size of 16 CSS px. |  |
| m33_3 | Visible characters | int | Number of visible characters in the first viewport. |  |

References:

1. Rello, L., Pielot, M., and Marcos, M.-C. (2016). Make It Big! The Effect of Font Size and Line Spacing on Online Readability. In Proceedings of the 2016 CHI Conference on Human Factors in Computing Systems (CHI '16), pp. 3637-3648. ACM. <https://doi.org/10.1145/2858036.2858204>
2. Bernard, M., Liao, C. H., and Mills, M. (2001). The Effects of Font Type and Size on the Legibility and Reading Time of Online Text by Older Adults. In CHI '01 Extended Abstracts on Human Factors in Computing Systems, pp. 175-176. ACM. <https://doi.org/10.1145/634067.634173>
3. Google (2024). Lighthouse: Document doesn't use legible font sizes. <https://developer.chrome.com/docs/lighthouse/seo/font-size>

### m34 Mobile viewport and reflow

Whether the page declares a device-width viewport, scrolls horizontally at 390 CSS px, or disables zoom (WCAG 2.2 SC 1.4.10 Reflow and SC 1.4.4 Resize Text).

Input: URL (DOM). GUI types: mobile. Speed: fast. Evidence: 3/5. Relevance: 4/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m34_0 | Viewport set to device width | int | 1 if a viewport meta element declares width=device-width. | bad: 0 (Missing)<br>good: 1 (Present) |
| m34_1 | Horizontal overflow | int | Document width beyond the viewport width, in CSS px. | good: 0 (No horizontal scrolling)<br>bad: at least 1 (Horizontal scrolling) |
| m34_2 | Zoom disabled | int | 1 if user-scalable=no or maximum-scale below 2. | good: 0 (Zoom allowed)<br>bad: 1 (Zoom disabled) |

References:

1. W3C (2023). Web Content Accessibility Guidelines (WCAG) 2.2. W3C Recommendation, 5 October 2023. <https://www.w3.org/TR/WCAG22/>
2. W3C (2023). Understanding Success Criterion 1.4.10: Reflow. <https://www.w3.org/WAI/WCAG22/Understanding/reflow.html>

### m35 Readability

Flesch Reading Ease and Flesch-Kincaid grade level of the prose on English pages with at least 100 words of prose. Prose is text in paragraphs, list items, block quotes, definitions, and figure captions that ends with sentence punctuation.

Input: URL (DOM). GUI types: desktop, mobile. Speed: fast. Evidence: 3/5. Relevance: 3/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m35_0 | Flesch Reading Ease | float | Higher is easier; 60 to 70 corresponds to standard English prose. | bad: at most 49.99 (Difficult)<br>normal: 50 to 59.99 (Fairly difficult)<br>good: at least 60 (Standard or easier) |
| m35_1 | Flesch-Kincaid grade level | float | US school grade needed to understand the text. WCAG 2.2 SC 3.1.5 (AAA) refers to the lower secondary level (about grade 9). | good: at most 9 (Lower secondary level or below)<br>normal: at least 9.0001 (Above lower secondary level) |
| m35_2 | Prose words | int | Number of words in the text blocks that count as prose (blocks with sentence-final punctuation). |  |

References:

1. Flesch, R. (1948). A New Readability Yardstick. Journal of Applied Psychology, 32(3), 221-233. <https://doi.org/10.1037/h0057532>
2. Kincaid, J. P., Fishburne, R. P., Rogers, R. L., and Chissom, B. S. (1975). Derivation of New Readability Formulas (Automated Readability Index, Fog Count and Flesch Reading Ease Formula) for Navy Enlisted Personnel. Research Branch Report 8-75. Naval Technical Training Command. <https://doi.org/10.21236/ADA006655>
3. W3C (2023). Web Content Accessibility Guidelines (WCAG) 2.2. W3C Recommendation, 5 October 2023. <https://www.w3.org/TR/WCAG22/>

### m36 Text contrast (DOM-based)

Contrast ratio between visible text and its rendered background in the first viewport, checked against WCAG 2.2 Success Criteria 1.4.3 (AA) and 1.4.6 (AAA).

Input: URL (DOM). GUI types: desktop, mobile. Speed: fast. Evidence: 4/5. Relevance: 5/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m36_0 | Text failing WCAG 2.2 SC 1.4.3 (AA) | float | Share of characters below 4.5:1, or 3:1 for large text. | good: 0 (All text passes)<br>bad: above 0 to 1 (Some text has insufficient contrast) |
| m36_1 | Text failing WCAG 2.2 SC 1.4.6 (AAA) | float | Share of characters below 7:1, or 4.5:1 for large text. | good: 0 (All text passes)<br>normal: above 0 to 1 (Some text is below the enhanced contrast) |
| m36_2 | Median contrast ratio | float | Median contrast ratio, weighted by characters, in [1, 21]. | bad: 1 to 4.49 (Below 4.5:1)<br>normal: 4.5 to 6.99 (4.5:1 to 7:1)<br>good: 7 to 21 (7:1 or higher) |
| m36_3 | Text with undetermined background | float | Share of characters on photographs or gradients, excluded from the other results. |  |
| m36_4 | Text contrast visualization | b64 | Red: fails AA. Orange: fails AAA. Green: passes AAA. Grey: undetermined background. |  |

References:

1. W3C (2023). Web Content Accessibility Guidelines (WCAG) 2.2. W3C Recommendation, 5 October 2023. <https://www.w3.org/TR/WCAG22/>
2. Legge, G. E., Rubin, G. S., and Luebker, A. (1987). Psychophysics of Reading. V. The Role of Contrast in Normal Vision. Vision Research, 27(7), 1165-1177. <https://doi.org/10.1016/0042-6989(87)90028-9>
3. Hall, R. H. and Hanna, P. (2004). The Impact of Web Page Text-Background Colour Combinations on Readability, Retention, Aesthetics and Behavioural Intention. Behaviour & Information Technology, 23(3), 183-195. <https://doi.org/10.1080/01449290410001669932>

### m37 Icons

Accessible names, tooltips, contrast, complexity, and naming consistency of icons and icon-only controls, computed from the DOM snapshot and the screenshot.

Input: URL (DOM). GUI types: desktop, mobile. Speed: fast. Evidence: 3/5. Relevance: 4/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m37_0 | Icons | int | Icons on the page that are not obscured. |  |
| m37_1 | Icon-only controls | int | Interactive targets with an icon and no visible text that are not obscured. |  |
| m37_2 | Icon-only controls without accessible name | float | Share of icon-only controls with an empty accessible name (WCAG 2.2 SC 1.1.1 and 4.1.2). The name is approximated from the DOM. | good: 0 (All have a name)<br>bad: above 0 to 1 (Some icon-only controls have no accessible name) |
| m37_3 | Icon-only controls without tooltip | float | Share of determined icon-only controls without a tooltip. Tooltips are detected from title and SVG title elements, ARIA tooltips, tooltip library attributes, and by hovering during capture. Hover detection covers up to 10 controls per page. Controls that were not hovered and have no static tooltip are excluded. Icon links next to a text link to the same URL are excluded. | good: 0 (All determined controls have a tooltip)<br>bad: above 0 to 1 (Some icon-only controls have no tooltip) |
| m37_4 | Icons below 3:1 contrast | float | Share of informative icons whose contrast ratio is below 3:1 (WCAG 2.2 SC 1.4.11). The icon of an icon-only control is informative; other icons are informative if they are outside controls and not decorative. Contrast comes from DOM paint colors or, without them, from the screenshot. | good: 0 (All icons reach 3:1)<br>bad: above 0 to 1 (Some icons are below 3:1) |
| m37_5 | Median perimetric complexity | float | Median of perimeter squared over ink area (Pelli et al., 2006) of icons in the viewport that are at least 8 x 8 px. Descriptive. |  |
| m37_6 | Median edge density | float | Median share of pixels marked by the Canny detector (sigma 1) in icons in the viewport that are at least 8 x 8 px. Descriptive. |  |
| m37_7 | Glyphs with inconsistent names | int | Icon glyphs used with two or more different names plus names used with two or more different glyphs among icon-only controls (WCAG 2.2 SC 3.2.4, checked on one page). | good: 0 (Consistent names)<br>bad: at least 1 (Same icon with different names or same name with different icons) |
| m37_8 | Controls without tooltip | str | Names of the determined icon-only controls without a tooltip, at most 20. |  |
| m37_9 | Icon visualization | b64 | Red: icon-only control without name. Orange: without tooltip. Purple: icon below 3:1. Green: icon-only control that passes. Gray: other icons. |  |

References:

1. W3C (2023). Web Content Accessibility Guidelines (WCAG) 2.2. W3C Recommendation, 5 October 2023. <https://www.w3.org/TR/WCAG22/>
2. McDougall, S. J. P., Curry, M. B., and de Bruijn, O. (1999). Measuring symbol and icon characteristics: Norms for concreteness, complexity, meaningfulness, familiarity, and semantic distance for 239 symbols. Behavior Research Methods, Instruments, & Computers, 31(3), 487-519. <https://doi.org/10.3758/BF03200730>
3. McDougall, S. J. P., de Bruijn, O., and Curry, M. B. (2000). Exploring the effects of icon characteristics on user performance: The role of icon concreteness, complexity, and distinctiveness. Journal of Experimental Psychology: Applied, 6(4), 291-306. <https://doi.org/10.1037/1076-898X.6.4.291>
4. Forsythe, A., Sheehy, N., and Sawey, M. (2003). Measuring icon complexity: An automated analysis. Behavior Research Methods, Instruments, & Computers, 35(2), 334-342. <https://doi.org/10.3758/BF03202562>
5. Pelli, D. G., Burns, C. W., Farell, B., and Moore-Page, D. C. (2006). Feature detection and letter identification. Vision Research, 46(28), 4646-4674. <https://doi.org/10.1016/j.visres.2006.04.023>
6. Watson, A. B. (2012). Perimetric complexity of binary digital images. The Mathematica Journal, 14. <https://doi.org/10.3888/tmj.14-5>
7. Wiedenbeck, S. (1999). The use of icons and labels in an end user application program: An empirical study of learning and retention. Behaviour & Information Technology, 18(2), 68-82. <https://doi.org/10.1080/014492999119129>
8. Kendrick, A. (2019, updated 2024). Tooltip Guidelines. Nielsen Norman Group. <https://www.nngroup.com/articles/tooltip-guidelines/>
9. Byrne, M. D. (1993). Using icons to find documents: Simplicity is critical. In Proceedings of INTERCHI '93, pp. 446-453. ACM. <https://doi.org/10.1145/169059.169369>

### m38 Use of color

Checks whether inline links and state indicators (current, selected, pressed) differ from their surroundings or peers only in color, following WCAG 2.2 Success Criterion 1.4.1 and the axe-core rule link-in-text-block.

Input: URL (DOM). GUI types: desktop, mobile. Speed: fast. Evidence: 3/5. Relevance: 4/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m38_0 | Links in text | int | Inline links inside running text. |  |
| m38_1 | Links distinguished by color only | float | Share of inline links with no non-color style difference, less than 3:1 contrast to the surrounding text, and less than 3:1 background contrast (axe-core link-in-text-block). | good: 0 (No link relies on color alone)<br>bad: above 0 to 1 (Some links are distinguished by color only) |
| m38_2 | State indicators | int | Controls with a current, selected, pressed, or checked state. |  |
| m38_3 | States shown by color only | float | Share of rated states that differ from every peer only in color, without a 3:1 luminance cue. States without peers are not rated. | good: 0 (No state relies on color alone)<br>bad: above 0 to 1 (Some states are shown by color only) |
| m38_4 | Shown by color only | str | Text of failing links and names of failing states, at most 10 each. |  |
| m38_5 | Use of color visualization | b64 | Red: failing link or state. Green: passing link or state. |  |

References:

1. W3C (2023). Web Content Accessibility Guidelines (WCAG) 2.2. W3C Recommendation, 5 October 2023. Success Criterion 1.4.1 Use of Color. <https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html>
2. W3C. G183: Using a contrast ratio of 3:1 with surrounding text and providing additional visual cues on focus for links or controls where color alone is used to identify them. <https://www.w3.org/WAI/WCAG22/Techniques/general/G183>
3. W3C. F73: Failure of Success Criterion 1.4.1 due to creating links that are not visually evident without color vision. <https://www.w3.org/WAI/WCAG22/Techniques/failures/F73>
4. Deque Systems. axe-core rule link-in-text-block, version 4.14.1. <https://github.com/dequelabs/axe-core>

## Aesthetics

### m18 NIMA (Neural IMage Assessment)

The predicted technical and aesthetic qualities of images.

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 2/5. Relevance: 2/5.

License: NOASSERTION, no commercial use (NIMA weights dense121_all.pt from huangeddie/ML-Aesthetics-NIMA, trained on AVA. delldu/ImageNima is a fork of that repository. Neither repository has a license, so the author holds all rights. Amir Hossein Kargaran added the file to AIM in 2022 (aalto-ui/aim pull request 49). Kargaran did not author the weights, so the MIT License of AIM does not cover them).

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m18_0 | NIMA mean score | float |  | bad: 0 to 4.728 (Poor)<br>normal: 4.729 to 5.8193 (Fair)<br>good: 5.8194 to 10 (Good) |
| m18_1 | NIMA standard deviation score | float |  | normal: 0 to 1.7074 (Meaningless)<br>normal: 1.7075 to 1.8683 (Meaningless)<br>normal: at least 1.8684 (Meaningless) |

References:

1. Talebi, H. and Milanfar, P. (2018). NIMA: Neural Image Assessment. IEEE Transactions on Image Processing, 27(8), 3998-4011. <https://doi.org/10.1109/TIP.2018.2831899>

### m27 Quadtree decomposition

Balance, symmetry, and equilibrium of the leaves of a color-entropy quadtree decomposition, and the number of leaves as an indicator of visual complexity.

Input: Image. GUI types: desktop, mobile. Speed: medium. Evidence: 3/5. Relevance: 3/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m27_0 | Balance | float | Balance (Ngo et al.) of the quadtree leaves, each leaf weighted 1: equality of the summed distances from the central axes, left versus right and top versus bottom. |  |
| m27_1 | Symmetry | float | Symmetry (Ngo et al.) of the quadtree leaves across the vertical axis, the horizontal axis, and the center. |  |
| m27_2 | Equilibrium | float | Equilibrium (Ngo et al.) of the quadtree leaves, each leaf weighted 1: closeness of the mean leaf center to the image center. |  |
| m27_3 | Number of leaves | int | Number of leaves of the color-entropy quadtree decomposition. |  |
| m27_4 | Quadtree leaves (color entropy) | b64 | Leaf borders of the quadtree decomposition based on hue and saturation entropy. |  |
| m27_5 | Decomposition leaves (gray-level standard deviation) | b64 | Leaf borders of a binary decomposition that splits blocks with a gray-level standard deviation of at least 20 along their longer side. |  |

References:

1. Ngo, D. C. L., Teo, L. S., and Byrne, J. G. (2003). Modelling interface aesthetics. Information Sciences, 152, 25-46. <https://doi.org/10.1016/S0020-0255(02)00404-8>
2. Zheng, X. S., Chakraborty, I., Lin, J. J.-W., and Rauschenberger, R. (2009). Correlating Low-Level Image Statistics with Users' Rapid Aesthetic and Affective Judgments of Web Pages. In Proceedings of the SIGCHI Conference on Human Factors in Computing Systems (CHI '09), pp. 1-10. ACM. <https://doi.org/10.1145/1518701.1518703>
3. Reinecke, K., Yeh, T., Miratrix, L., Mardiko, R., Zhao, Y., Liu, J., and Gajos, K. Z. (2013). Predicting Users' First Impressions of Website Aesthetics With a Quantification of Perceived Visual Complexity and Colorfulness. In Proceedings of the SIGCHI Conference on Human Factors in Computing Systems (CHI '13), pp. 2049-2058. ACM. <https://doi.org/10.1145/2470654.2481281>

### m28 Layout aesthetics (Ngo et al.)

The 14 layout aesthetics measures of Ngo et al. (2003), with the equations of Ngo et al. (2000) and Ngo and Byrne (2001), computed from the bounding boxes of the top-level UI elements. All values are in [0, 1]; higher values are more aesthetic according to the model.

Input: Image + segments. GUI types: desktop, mobile. Speed: fast. Evidence: 3/5. Relevance: 3/5.

License: MIT AND Apache-2.0.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m28_0 | Balance | float | Equality of the area-weighted distances of objects from the central axes, left versus right and top versus bottom (BM). |  |
| m28_1 | Equilibrium | float | Closeness of the area-weighted center of mass of the objects to the frame center (EM). |  |
| m28_2 | Symmetry | float | Similarity of object positions, sizes, angles, and distances between quadrants across the vertical axis, the horizontal axis, and the center (SYM). |  |
| m28_3 | Sequence | float | Agreement of the ranking of reading-order-weighted quadrant areas with the reading order upper left, upper right, lower left, lower right (SQM). |  |
| m28_4 | Cohesion | float | Similarity of the aspect ratios of the layout to the frame and of the objects to the layout (CM). |  |
| m28_5 | Unity | float | Few distinct object sizes and little free space inside the layout relative to the free space of the frame (UM). |  |
| m28_6 | Proportion | float | Closeness of object and layout aspect ratios to the square, 1:sqrt(2), golden, 1:sqrt(3), and double-square rectangles (PM). |  |
| m28_7 | Simplicity | float | 3 divided by the number of objects plus vertical and horizontal alignment points (SMM). |  |
| m28_8 | Density | float | Closeness of the share of the frame covered by objects to 50 % (DM). |  |
| m28_9 | Regularity | float | Few alignment points relative to the number of objects and few distinct spacings between them (RM). |  |
| m28_10 | Economy | float | Inverse of the number of distinct object sizes (ECM). |  |
| m28_11 | Homogeneity | float | Evenness of the distribution of objects over the four quadrants (HM). |  |
| m28_12 | Rhythm | float | Similarity of object distances from the center and object areas between all pairs of quadrants (RHM). |  |
| m28_13 | Order and complexity | float | Mean of the other 13 measures (OM). |  |

References:

1. Ngo, D. C. L., Teo, L. S., and Byrne, J. G. (2000). A method for determining the properties of multi-screen interfaces. International Journal of Applied Mathematics and Computer Science, 10(2), 413-427.
2. Ngo, D. C. L. and Byrne, J. G. (2001). Another look at a model for evaluating interface aesthetics. International Journal of Applied Mathematics and Computer Science, 11(2), 515-535.
3. Ngo, D. C. L., Teo, L. S., and Byrne, J. G. (2003). Modelling interface aesthetics. Information Sciences, 152, 25-46. <https://doi.org/10.1016/S0020-0255(02)00404-8>

### m29 Fractal dimension

Box-counting dimension of the Canny contour map: least-squares slope of log N(s) against log(1/s) for box sizes s = 2, 4, ..., 2^k px.

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 2/5. Relevance: 2/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m29_0 | Fractal dimension | float | Box-counting dimension of the contour map: 0 for isolated points, 1 for straight lines, up to 2 for contours that fill the image. |  |

References:

1. Mandelbrot, B. B. (1982). The Fractal Geometry of Nature. W. H. Freeman, San Francisco. ISBN 0-7167-1186-9.
2. Spehar, B., Clifford, C. W. G., Newell, B. R., and Taylor, R. P. (2003). Universal aesthetic of fractals. Computers & Graphics, 27(5), 813-820. <https://doi.org/10.1016/S0097-8493(03)00154-7>
3. Canny, J. (1986). A Computational Approach to Edge Detection. IEEE Transactions on Pattern Analysis and Machine Intelligence, PAMI-8(6), 679-698. <https://doi.org/10.1109/TPAMI.1986.4767851>

### m42 NIMA aesthetics (MobileNet)

The aesthetic quality predicted by a MobileNet NIMA model that idealo trained on photographs (AVA data set): the mean and standard deviation of the predicted distribution of 1 to 10 ratings.

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 2/5. Relevance: 2/5.

License: MIT AND Apache-2.0 (Apache-2.0 covers the code and weights of idealo/image-quality-assessment. The weights were trained on the AVA photographs, whose photographers hold the copyright. The Apache-2.0 license does not settle the terms of AVA).

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m42_0 | NIMA mean score | float |  | bad: 0 to 5.0629 (Poor)<br>normal: 5.063 to 5.5664 (Fair)<br>good: 5.5665 to 10 (Good) |
| m42_1 | NIMA standard deviation score | float |  | normal: 0 to 1.4806 (Meaningless)<br>normal: 1.4807 to 1.5603 (Meaningless)<br>normal: at least 1.5604 (Meaningless) |

References:

1. Talebi, H. and Milanfar, P. (2018). NIMA: Neural Image Assessment. IEEE Transactions on Image Processing, 27(8), 3998-4011. <https://doi.org/10.1109/TIP.2018.2831899>
2. Murray, N., Marchesotti, L. and Perronnin, F. (2012). AVA: A Large-Scale Database for Aesthetic Visual Analysis. In Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition (CVPR), 2408-2415. <https://doi.org/10.1109/CVPR.2012.6247954>
3. Lennan, C., Nguyen, H. and Tran, D. (2018). Image Quality Assessment. GitHub repository, Apache-2.0. <https://github.com/idealo/image-quality-assessment>

## Color Perception

### m1 PNG file size

The file size (in bytes) of an image, saved in the PNG format (24-bit per pixel). The encoding uses fixed PNG filters and libdeflate, so the size is identical on all platforms.

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 1/5. Relevance: 2/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m1_0 | PNG file size in bytes | int |  | good: 0 to 355148 (Small)<br>normal: 355149 to 855811 (Fair)<br>bad: at least 855812 (Large) |

References:

1. Miniukovich, A. and De Angeli, A. (2015). Computation of Interface Aesthetics. In Proceedings of the 33rd Annual ACM Conference on Human Factors in Computing Systems (CHI '15), pp. 1163-1172. ACM. <https://doi.org/10.1145/2702123.2702575>
2. Miniukovich, A. and De Angeli, A. (2014). Visual Impressions of Mobile App Interfaces. In Proceedings of the 8th Nordic Conference on Human-Computer Interaction (NordiCHI '14), pp. 31-40. ACM. <https://doi.org/10.1145/2639189.2641219>
3. Miniukovich, A. and De Angeli, A. (2014). Quantification of Interface Visual Complexity. In Proceedings of the 2014 International Working Conference on Advanced Visual Interfaces (AVI '14), pp. 153-160. ACM. <https://doi.org/10.1145/2598153.2598173>

### m3 Distinct RGB values

The number of distinct values in the RGB color space after color reduction; only values covering more than five pixels (for desktop) or two pixels (for mobile) are counted.

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 2/5. Relevance: 2/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m3_0 | Number of distinct RGB values | int |  | good: 0 to 2713 (Colorless)<br>normal: 2714 to 9763 (Fair)<br>bad: at least 9764 (Colorful) |

References:

1. Miniukovich, A. and De Angeli, A. (2015). Computation of Interface Aesthetics. In Proceedings of the 33rd Annual ACM Conference on Human Factors in Computing Systems (CHI '15), pp. 1163-1172. ACM. <https://doi.org/10.1145/2702123.2702575>
2. Miniukovich, A. and De Angeli, A. (2014). Visual Impressions of Mobile App Interfaces. In Proceedings of the 8th Nordic Conference on Human-Computer Interaction (NordiCHI '14), pp. 31-40. ACM. <https://doi.org/10.1145/2639189.2641219>
3. Miniukovich, A. and De Angeli, A. (2014). Quantification of Interface Visual Complexity. In Proceedings of the 2014 International Working Conference on Advanced Visual Interfaces (AVI '14), pp. 153-160. ACM. <https://doi.org/10.1145/2598153.2598173>

### m10 Color preference

The mean of a mapping of pixel colors to min-max scaled mean color preference ratings (Fig. 1C of Palmer and Schloss, 2010) of 32 chromatic colors. Each pixel maps to the nearest color in CIELAB, computed from the CIE coordinates in Table S1 of the paper. Achromatic pixels map to chromatic entries without empirical basis.

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 3/5. Relevance: 2/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m10_0 | Average color preference score across pixels | float |  | bad: 0 to 0.6711 (Poor)<br>normal: 0.6712 to 0.7168 (Fair)<br>good: 0.7169 to 1 (Good) |

References:

1. Palmer, S.E. and Schloss, K.B. (2010). An Ecological Valence Theory of Human Color Preference. Proceedings of the National Academy of Sciences, 107(19), 8877-8882. <https://doi.org/10.1073/pnas.0906172107>

### m11 Static clusters

The number of static color clusters, that is, occupied cells of a 32 x 32 x 32 grid over the RGB color space; only cells with more than five pixels are counted.

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 2/5. Relevance: 3/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m11_0 | Number of static color clusters | int |  | good: 0 to 809 (Colorless)<br>normal: 810 to 2550 (Fair)<br>bad: 2551 to 32768 (Colorful) |

References:

1. Miniukovich, A. and De Angeli, A. (2015). Computation of Interface Aesthetics. In Proceedings of the 33rd Annual ACM Conference on Human Factors in Computing Systems (CHI '15), pp. 1163-1172. ACM. <https://doi.org/10.1145/2702123.2702575>
2. Miniukovich, A. and De Angeli, A. (2014). Visual Impressions of Mobile App Interfaces. In Proceedings of the 8th Nordic Conference on Human-Computer Interaction (NordiCHI '14), pp. 31-40. ACM. <https://doi.org/10.1145/2639189.2641219>
3. Miniukovich, A. and De Angeli, A. (2014). Quantification of Interface Visual Complexity. In Proceedings of the 2014 International Working Conference on Advanced Visual Interfaces (AVI '14), pp. 153-160. ACM. <https://doi.org/10.1145/2598153.2598173>

### m12 Dynamic clusters

The number of dynamic color clusters after color reduction; only RGB values covering more than five pixels are used. Colors are processed from the most to the least frequent; a color joins the first cluster whose center lies within a Euclidean RGB distance of three, and otherwise starts a new cluster. Only clusters with more than five colors are counted.

Input: Image. GUI types: desktop, mobile. Speed: medium. Evidence: 3/5. Relevance: 3/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m12_0 | Number of dynamic color clusters | int |  | good: 0 to 132 (Colorless)<br>normal: 133 to 443 (Fair)<br>bad: at least 444 (Colorful) |

References:

1. Miniukovich, A. and De Angeli, A. (2015). Computation of Interface Aesthetics. In Proceedings of the 33rd Annual ACM Conference on Human Factors in Computing Systems (CHI '15), pp. 1163-1172. ACM. <https://doi.org/10.1145/2702123.2702575>
2. Miniukovich, A. and De Angeli, A. (2014). Visual Impressions of Mobile App Interfaces. In Proceedings of the 8th Nordic Conference on Human-Computer Interaction (NordiCHI '14), pp. 31-40. ACM. <https://doi.org/10.1145/2639189.2641219>
3. Miniukovich, A. and De Angeli, A. (2014). Quantification of Interface Visual Complexity. In Proceedings of the 2014 International Working Conference on Advanced Visual Interfaces (AVI '14), pp. 153-160. ACM. <https://doi.org/10.1145/2598153.2598173>

### m13 Luminance standard deviation

The standard deviation of pixel luminance.

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 3/5. Relevance: 3/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m13_0 | Luminance standard deviation | float |  | normal: 0 to 56.4449 (Low)<br>normal: 56.445 to 85.9416 (Medium)<br>normal: at least 85.9417 (High) |

References:

1. Miniukovich, A. and De Angeli, A. (2014). Quantification of Interface Visual Complexity. In Proceedings of the 2014 International Working Conference on Advanced Visual Interfaces (AVI '14), pp. 153-160. ACM. <https://doi.org/10.1145/2598153.2598173>

### m14 LAB average and standard deviation

LAB color space average and standard deviation.

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 3/5. Relevance: 2/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m14_0 | Lightness average | float |  | normal: 0 to 61.1937 (Dark)<br>good: 61.1938 to 85.945 (Medium)<br>normal: 85.946 to 100 (Light) |
| m14_1 | Lightness standard deviation | float |  | bad: 0 to 21.203 (Low)<br>good: 21.204 to 32.748 (Medium)<br>bad: at least 32.749 (High) |
| m14_2 | A (green-red) average | float |  | normal: -128 to 0.1141 (Meaningless)<br>normal: 0.1142 to 3.7987 (Meaningless)<br>normal: 3.7988 to 128 (Meaningless) |
| m14_3 | A (green-red) standard deviation | float |  | normal: 0 to 5.3333 (Meaningless)<br>normal: 5.3334 to 12.1716 (Meaningless)<br>normal: at least 12.1717 (Meaningless) |
| m14_4 | B (blue-yellow) average | float |  | normal: -128 to -2.4527 (Meaningless)<br>normal: -2.4526 to 2.568 (Meaningless)<br>normal: 2.569 to 128 (Meaningless) |
| m14_5 | B (blue-yellow) standard deviation | float |  | normal: 0 to 8.4718 (Meaningless)<br>normal: 8.4719 to 17.3737 (Meaningless)<br>normal: at least 17.3738 (Meaningless) |

References:

1. Hasler, D. and Suesstrunk, S.E. (2003). Measuring Colorfulness in Natural Images. In Human Vision and Electronic Imaging VIII, 5007, 87-95. SPIE. <https://doi.org/10.1117/12.477378>

### m15 Colorfulness (Hasler and Süsstrunk)

The colorfulness in natural images.

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 4/5. Relevance: 3/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m15_0 | Colorfulness | float |  | normal: 0 to 26.0989 (Less colorful)<br>normal: 26.099 to 54.1463 (Fair)<br>normal: at least 54.1464 (More colorful) |

References:

1. Hasler, D. and Suesstrunk, S.E. (2003). Measuring Colorfulness in Natural Images. In Human Vision and Electronic Imaging VIII, 5007, 87-95. SPIE. <https://doi.org/10.1117/12.477378>

### m16 HSV average and standard deviation

HSV color space average and standard deviation.

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 3/5. Relevance: 2/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m16_0 | Hue average | float |  | normal: 0 to 17.4804 (Meaningless)<br>normal: 17.4805 to 352.548 (Meaningless)<br>normal: at least 352.548 (Meaningless) |
| m16_1 | Saturation average | float |  | bad: 0 to 0.0738 (Low)<br>good: 0.0739 to 0.2468 (Medium)<br>bad: at least 0.2469 (High) |
| m16_2 | Saturation standard deviation | float |  | bad: 0 to 0.1652 (Low)<br>good: 0.1653 to 0.2777 (Medium)<br>bad: at least 0.2778 (High) |
| m16_3 | Value average | float |  | normal: 0 to 0.6448 (Dark)<br>normal: 0.6449 to 0.8905 (Medium)<br>normal: at least 0.8906 (Light) |
| m16_4 | Value standard deviation | float |  | bad: 0 to 0.1903 (Low)<br>good: 0.1904 to 0.3147 (Medium)<br>bad: at least 0.3148 (High) |

References:

1. Hasler, D. and Suesstrunk, S.E. (2003). Measuring Colorfulness in Natural Images. In Human Vision and Electronic Imaging VIII, 5007, 87-95. SPIE. <https://doi.org/10.1117/12.477378>

### m17 Distinct values of Hue, Saturation, and Value

The number of distinct values of Hue, Saturation, and Value in the HSV color space after color reduction; only values covering more than 0.1% of image are counted.

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 2/5. Relevance: 2/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m17_0 | Number of distinct Hue values | int |  | normal: 1 to 29 (Meaningless)<br>normal: 30 to 76 (Meaningless)<br>normal: 77 to 255 (Meaningless) |
| m17_1 | Number of distinct Saturation values | int |  | normal: 1 to 34 (Meaningless)<br>normal: 35 to 131 (Meaningless)<br>normal: 132 to 255 (Meaningless) |
| m17_2 | Number of distinct Value values | int |  | normal: 1 to 47 (Meaningless)<br>normal: 48 to 163 (Meaningless)<br>normal: 164 to 255 (Meaningless) |

References:

1. Miniukovich, A. and De Angeli, A. (2014). Visual Impressions of Mobile App Interfaces. In Proceedings of the 8th Nordic Conference on Human-Computer Interaction (NordiCHI '14), pp. 31-40. ACM. <https://doi.org/10.1145/2639189.2641219>
2. Miniukovich, A. and De Angeli, A. (2014). Quantification of Interface Visual Complexity. In Proceedings of the 2014 International Working Conference on Advanced Visual Interfaces (AVI '14), pp. 153-160. ACM. <https://doi.org/10.1145/2598153.2598173>
3. Hasler, D. and Suesstrunk, S.E. (2003). Measuring Colorfulness in Natural Images. In Human Vision and Electronic Imaging VIII, 5007, 87-95. SPIE. <https://doi.org/10.1117/12.477378>

### m19 Distinct RGB values per dynamic cluster

The ratio of distinct RGB values to the number of dynamic clusters (m12). None for GUIs without a dynamic cluster.

Input: Image. GUI types: desktop, mobile. Speed: medium. Evidence: 3/5. Relevance: 3/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m19_0 | Ratio of distinct RGB values to the number of dynamic clusters | float |  | normal: 0 to 12.2146 (Low color depth)<br>normal: 12.2147 to 18.5563 (Fair)<br>normal: at least 18.5564 (High color depth) |

References:

1. Miniukovich, A. and De Angeli, A. (2015). Computation of Interface Aesthetics. In Proceedings of the 33rd Annual ACM Conference on Human Factors in Computing Systems (CHI '15), pp. 1163-1172. ACM. <https://doi.org/10.1145/2702123.2702575>
2. Miniukovich, A. and De Angeli, A. (2014). Visual Impressions of Mobile App Interfaces. In Proceedings of the 8th Nordic Conference on Human-Computer Interaction (NordiCHI '14), pp. 31-40. ACM. <https://doi.org/10.1145/2639189.2641219>

### m20 Color harmony

The closest harmonic color scheme and distance to it.

Input: Image. GUI types: desktop, mobile. Speed: slow. Evidence: 3/5. Relevance: 3/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m20_0 | Distance to the closest harmonic template | float |  | good: 0 to 259.25 (Good)<br>normal: 259.25 to 3113.74 (Fair)<br>bad: at least 3113.74 (Poor) |
| m20_1 | Harmonized image | b64 | Harmonized image based on the closest harmonic template with minimal changes. |  |
| m20_2 | Source and target hues | b64 | The hue histogram of the image before and after harmonization. |  |

References:

1. Cohen-Or, D., Sorkine, O., Gal, R., Leyvand, T., and Xu, Y.Q. (2006). Color Harmonization. ACM Transactions on Graphics, 25(3), 624-630. <https://doi.org/10.1145/1141911.1141933>

## Perceptual Fluency

### m2 JPEG file size

The file size (in bytes) of an image, saved in the JPEG format (image quality 70).

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 2/5. Relevance: 3/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m2_0 | JPEG file size in bytes | int |  | good: 0 to 84198 (Small)<br>normal: 84199 to 129989 (Fair)<br>bad: at least 129990 (Large) |

References:

1. Miniukovich, A. and De Angeli, A. (2015). Computation of Interface Aesthetics. In Proceedings of the 33rd Annual ACM Conference on Human Factors in Computing Systems (CHI '15), pp. 1163-1172. ACM. <https://doi.org/10.1145/2702123.2702575>
2. Miniukovich, A. and De Angeli, A. (2014). Visual Impressions of Mobile App Interfaces. In Proceedings of the 8th Nordic Conference on Human-Computer Interaction (NordiCHI '14), pp. 31-40. ACM. <https://doi.org/10.1145/2639189.2641219>
3. Miniukovich, A. and De Angeli, A. (2014). Quantification of Interface Visual Complexity. In Proceedings of the 2014 International Working Conference on Advanced Visual Interfaces (AVI '14), pp. 153-160. ACM. <https://doi.org/10.1145/2598153.2598173>
4. Tuch, A.N., Bargas-Avila, J.A., Opwis, K., and Wilhelm, F.H. (2009). Visual Complexity of Websites: Effects on Users' Experience, Physiology, Performance, and Memory. International Journal of Human-Computer Studies, 67(9), 703-715. <https://doi.org/10.1016/j.ijhcs.2009.04.002>
5. Rosenholtz, R., Li, Y., and Nakano, L. (2007). Measuring Visual Clutter. Journal of Vision, 7(2), 1-22. <https://doi.org/10.1167/7.2.17>

### m4 Contour density

The ratio of contour pixels to all pixels.

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 4/5. Relevance: 3/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m4_0 | Contour density | float |  | good: 0 to 0.0296 (Sparse)<br>normal: 0.0297 to 0.0494 (Fair)<br>bad: 0.0495 to 1 (Dense) |

References:

1. Miniukovich, A. and De Angeli, A. (2015). Computation of Interface Aesthetics. In Proceedings of the 33rd Annual ACM Conference on Human Factors in Computing Systems (CHI '15), pp. 1163-1172. ACM. <https://doi.org/10.1145/2702123.2702575>
2. Miniukovich, A. and De Angeli, A. (2014). Visual Impressions of Mobile App Interfaces. In Proceedings of the 8th Nordic Conference on Human-Computer Interaction (NordiCHI '14), pp. 31-40. ACM. <https://doi.org/10.1145/2639189.2641219>
3. Miniukovich, A. and De Angeli, A. (2014). Quantification of Interface Visual Complexity. In Proceedings of the 2014 International Working Conference on Advanced Visual Interfaces (AVI '14), pp. 153-160. ACM. <https://doi.org/10.1145/2598153.2598173>
4. Rosenholtz, R., Li, Y., and Nakano, L. (2007). Measuring Visual Clutter. Journal of Vision, 7(2), 1-22. <https://doi.org/10.1167/7.2.17>

### m5 Figure-ground contrast

The difference in color or luminance between two adjacent areas.

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 3/5. Relevance: 4/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m5_0 | Figure-ground contrast | float |  | bad: 0 to 0.5786 (Strong edges dominate (high figure-ground contrast))<br>normal: 0.5787 to 0.6855 (Fair)<br>good: 0.6856 to 1 (Weak edges dominate (low figure-ground contrast)) |

References:

1. Miniukovich, A. and De Angeli, A. (2015). Computation of Interface Aesthetics. In Proceedings of the 33rd Annual ACM Conference on Human Factors in Computing Systems (CHI '15), pp. 1163-1172. ACM. <https://doi.org/10.1145/2702123.2702575>
2. Miniukovich, A. and De Angeli, A. (2014). Visual Impressions of Mobile App Interfaces. In Proceedings of the 8th Nordic Conference on Human-Computer Interaction (NordiCHI '14), pp. 31-40. ACM. <https://doi.org/10.1145/2639189.2641219>
3. Miniukovich, A. and De Angeli, A. (2014). Quantification of Interface Visual Complexity. In Proceedings of the 2014 International Working Conference on Advanced Visual Interfaces (AVI '14), pp. 153-160. ACM. <https://doi.org/10.1145/2598153.2598173>
4. Reber, R., Wurtz, P., and Zimmermann, T.D. (2004). Exploring "Fringe" Consciousness: The Subjective Experience of Perceptual Fluency and its Objective Bases. Consciousness and Cognition, 13(1), 47-60. <https://doi.org/10.1016/S1053-8100(03)00049-7>
5. Hall, R.H. and Hanna, P. (2004). The Impact of Web Page Text-Background Colour Combinations on Readability, Retention, Aesthetics and Behavioural Intention. Behaviour & Information Technology, 23(3), 183-195. <https://doi.org/10.1080/01449290410001669932>
6. Reber, R., Winkielman, P., and Schwarz, N. (1998). Effects of Perceptual Fluency on Affective Judgments. Psychological Science, 9(1), 45-48. <https://doi.org/10.1111/1467-9280.00008>

### m6 Contour congestion

The mental effort needed to differentiate spatially proximal lines.

Input: Image. GUI types: desktop, mobile. Speed: medium. Evidence: 3/5. Relevance: 3/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m6_0 | Contour congestion | float |  | good: 0 to 0.6033 (Sparse)<br>normal: 0.6034 to 0.7112 (Fair)<br>bad: 0.7113 to 1 (Congested) |

References:

1. Miniukovich, A. and De Angeli, A. (2015). Computation of Interface Aesthetics. In Proceedings of the 33rd Annual ACM Conference on Human Factors in Computing Systems (CHI '15), pp. 1163-1172. ACM. <https://doi.org/10.1145/2702123.2702575>
2. Miniukovich, A. and De Angeli, A. (2014). Visual Impressions of Mobile App Interfaces. In Proceedings of the 8th Nordic Conference on Human-Computer Interaction (NordiCHI '14), pp. 31-40. ACM. <https://doi.org/10.1145/2639189.2641219>
3. Miniukovich, A. and De Angeli, A. (2014). Quantification of Interface Visual Complexity. In Proceedings of the 2014 International Working Conference on Advanced Visual Interfaces (AVI '14), pp. 153-160. ACM. <https://doi.org/10.1145/2598153.2598173>
4. van den Berg, R., Cornelissen, F.W., and Roerdink, J.B.T.M. (2009). A Crowding Model of Visual Clutter. Journal of Vision, 9(4):24, 1-11. <https://doi.org/10.1167/9.4.24>
5. Levi, D.M. (2008). Crowding—An Essential Bottleneck for Object Recognition: A Mini-Review. Vision Research, 48(5), 635-654. <https://doi.org/10.1016/j.visres.2007.12.009>
6. Wong, N., Carpendale, S., and Greenberg, S. (2003). EdgeLens: An Interactive Method for Managing Edge Congestion in Graphs. In Proceedings of IEEE Symposium on Information Visualization (INFOVIS '03), pp. 51-58. IEEE. <https://doi.org/10.1109/INFVIS.2003.1249008>

### m7 Subband entropy

Measure the efficiency with which the image can be encoded while maintaining perceptual image quality.

Input: Image. GUI types: desktop, mobile. Speed: medium. Evidence: 3/5. Relevance: 3/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m7_0 | Subband entropy | float |  | good: 0 to 2.7153 (Good)<br>normal: 2.7154 to 3.4693 (Fair)<br>bad: at least 3.4694 (Poor) |

References:

1. Miniukovich, A. and De Angeli, A. (2015). Computation of Interface Aesthetics. In Proceedings of the 33rd Annual ACM Conference on Human Factors in Computing Systems (CHI '15), pp. 1163-1172. ACM. <https://doi.org/10.1145/2702123.2702575>
2. Miniukovich, A. and De Angeli, A. (2014). Visual Impressions of Mobile App Interfaces. In Proceedings of the 8th Nordic Conference on Human-Computer Interaction (NordiCHI '14), pp. 31-40. ACM. <https://doi.org/10.1145/2639189.2641219>
3. Miniukovich, A. and De Angeli, A. (2014). Quantification of Interface Visual Complexity. In Proceedings of the 2014 International Working Conference on Advanced Visual Interfaces (AVI '14), pp. 153-160. ACM. <https://doi.org/10.1145/2598153.2598173>
4. Rosenholtz, R., Li, Y., and Nakano, L. (2007). Measuring Visual Clutter. Journal of Vision, 7(2), 1-22. <https://doi.org/10.1167/7.2.17>

### m8 Feature congestion

This feature congestion measure of clutter makes use of extensive modeling of what makes items in a display visually salient.

Input: Image. GUI types: desktop, mobile. Speed: medium. Evidence: 3/5. Relevance: 3/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m8_0 | Feature congestion | float |  | good: 0 to 3.771 (Good)<br>normal: 3.772 to 5.5113 (Fair)<br>bad: at least 5.5114 (Poor) |
| m8_1 | Feature congestion visualization | b64 |  |  |

References:

1. Miniukovich, A. and De Angeli, A. (2015). Computation of Interface Aesthetics. In Proceedings of the 33rd Annual ACM Conference on Human Factors in Computing Systems (CHI '15), pp. 1163-1172. ACM. <https://doi.org/10.1145/2702123.2702575>
2. Miniukovich, A. and De Angeli, A. (2014). Visual Impressions of Mobile App Interfaces. In Proceedings of the 8th Nordic Conference on Human-Computer Interaction (NordiCHI '14), pp. 31-40. ACM. <https://doi.org/10.1145/2639189.2641219>
3. Miniukovich, A. and De Angeli, A. (2014). Quantification of Interface Visual Complexity. In Proceedings of the 2014 International Working Conference on Advanced Visual Interfaces (AVI '14), pp. 153-160. ACM. <https://doi.org/10.1145/2598153.2598173>
4. Rosenholtz, R., Li, Y., and Nakano, L. (2007). Measuring Visual Clutter. Journal of Vision, 7(2), 1-22. <https://doi.org/10.1167/7.2.17>
5. Rosenholtz, R., Li, Y., Jin, Z., and Mansfield, J. (2006). Feature Congestion: A Measure of Visual Clutter. Journal of Vision, 6(6), 827. <https://doi.org/10.1167/6.6.827>

### m9 UMSI (Unified Model of Saliency and Importance)

The predicted human attention on different design classes and natural images, visualized as a heatmap and heatmap overlay.

Input: Image. GUI types: desktop. Speed: medium. Evidence: 4/5. Relevance: 5/5.

License: NOASSERTION, no commercial use (UMSI code and weights from diviz-mit/predimportance-public: non-commercial research use only, custom license of MIT and Adobe).

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m9_0 | UMSI prediction heatmap | b64 |  |  |
| m9_1 | UMSI prediction heatmap overlay | b64 |  |  |

References:

1. Fosco, C., Casser, V., Bedi, A.K., O'Donovan, P., Hertzmann, A., and Bylinskii, Z. (2020). Predicting Visual Importance Across Graphic Design Types. In Proceedings of the 33rd Annual ACM Symposium on User Interface Software and Technology (UIST '20), pp. 249-260. ACM. <https://doi.org/10.1145/3379337.3415825>

### m21 Grid quality

Grid quality indicates the internal alignment of the various components or identifiable regions of the GUI with respect to each other.

Input: Image + segments. GUI types: desktop. Speed: fast. Evidence: 4/5. Relevance: 4/5.

License: MIT AND Apache-2.0.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m21_0 | Number of visual GUI blocks | int |  | normal: 0 to 18 (Meaningless)<br>normal: 19 to 34 (Meaningless)<br>normal: at least 35 (Meaningless) |
| m21_1 | Number of visual GUI blocks - without children | int |  | normal: 0 to 14 (Meaningless)<br>normal: 15 to 28 (Meaningless)<br>normal: at least 29 (Meaningless) |
| m21_2 | Number of alignment points | int |  | normal: 0 to 52 (Meaningless)<br>normal: 53 to 87 (Meaningless)<br>normal: at least 88 (Meaningless) |
| m21_3 | Number of alignment points - without children | int |  | normal: 0 to 43 (Meaningless)<br>normal: 44 to 77 (Meaningless)<br>normal: at least 78 (Meaningless) |
| m21_4 | Number of block sizes | int |  | normal: 0 to 14 (Meaningless)<br>normal: 15 to 22 (Meaningless)<br>normal: at least 23 (Meaningless) |
| m21_5 | Number of block sizes - without children | int |  | normal: 0 to 12 (Meaningless)<br>normal: 13 to 19 (Meaningless)<br>normal: at least 20 (Meaningless) |
| m21_6 | GUI coverage | float |  | normal: 0 to 0.0084 (Meaningless)<br>normal: 0.0085 to 0.1366 (Meaningless)<br>normal: 0.1367 to 1 (Meaningless) |
| m21_7 | GUI coverage - without children | float |  | normal: 0 to 0.0044 (Meaningless)<br>normal: 0.0045 to 0.1155 (Meaningless)<br>normal: 0.1156 to 1 (Meaningless) |
| m21_8 | Number of vertical block sizes | int |  | normal: 0 to 9 (Meaningless)<br>normal: 10 to 14 (Meaningless)<br>normal: at least 15 (Meaningless) |
| m21_9 | Number of vertical block sizes - without children | int |  | normal: 0 to 7 (Meaningless)<br>normal: 8 to 11 (Meaningless)<br>normal: at least 12 (Meaningless) |

References:

1. Miniukovich, A. and De Angeli, A. (2015). Computation of Interface Aesthetics. In Proceedings of the 33rd Annual ACM Conference on Human Factors in Computing Systems (CHI '15), pp. 1163-1172. ACM. <https://doi.org/10.1145/2702123.2702575>
2. Balinsky, H. (2006). Evaluating Interface Aesthetics: Measure of Symmetry. In Digital Publishing (Proc. SPIE Vol. 6076, 607608). SPIE. <https://doi.org/10.1117/12.642120>

### m22 White space

The proportion of white space.

Input: Image + segments. GUI types: desktop. Speed: fast. Evidence: 2/5. Relevance: 4/5.

License: MIT AND Apache-2.0.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m22_0 | White space | float |  | normal: 0 to 0.3402 (Meaningless)<br>normal: 0.3403 to 0.6366 (Meaningless)<br>normal: 0.6367 to 1 (Meaningless) |

References:

1. Miniukovich, A. and De Angeli, A. (2015). Computation of Interface Aesthetics. In Proceedings of the 33rd Annual ACM Conference on Human Factors in Computing Systems (CHI '15), pp. 1163-1172. ACM. <https://doi.org/10.1145/2702123.2702575>

### m24 AIM legacy segmentation

A GUI element detection tool based on computer vision.

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 3/5. Relevance: 3/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m24_0 | AIM legacy segmented image | b64 |  |  |

References:

1. Oulasvirta, A., De Pascale, S., Koch, J., Langerak, T., Jokinen, J.P.P., Todi, K., Laine, M., Kristhombuge, M., Zhu, Y., Miniukovich, A., Palmas, G., and Weinkauf, T. (2018). Aalto Interface Metrics (AIM): A Service and Codebase for Computational GUI Evaluation. In Proceedings of the 31st Annual ACM Symposium on User Interface Software and Technology (UIST'18 Adjunct), pp. 16-19. ACM. <https://doi.org/10.1145/3266037.3266087>

### m25 UIED segmentation

A GUI element detection toolkit that leverages old-fashioned computer vision algorithms for non-text region extraction, and deep learning models to perform text detection and recognition.

Input: Image + segments. GUI types: desktop, mobile. Speed: fast. Evidence: 3/5. Relevance: 3/5.

License: MIT AND Apache-2.0.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m25_0 | UIED segmented image | b64 |  |  |

References:

1. Xie, M., Feng, S., Xing, Z., Chen, J., and Chen, C. (2020). UIED: A Hybrid Tool for GUI Element Detection. In Proceedings of the 28th ACM Joint Meeting on European Software Engineering Conference and Symposium on the Foundations of Software Engineering (ESEC/FSE '20), pp. 1655-1659. ACM. <https://doi.org/10.1145/3368089.3417940>
2. Chen, J., Xie, M., Xing, Z., Chen, C., Xu, X., Zhu, L., and Li, G. (2020). Object Detection for Graphical User Interface: Old Fashioned or Deep Learning or a Combination? In Proceedings of the 28th ACM Joint Meeting on European Software Engineering Conference and Symposium on the Foundations of Software Engineering (ESEC/FSE '20), pp. 1202-1214. ACM. <https://doi.org/10.1145/3368089.3409691>

### m26 Mirror symmetry (contour pixel)

Share of contour key pixels with a counterpart at the mirrored position across the central vertical axis and across the central horizontal axis, and their mean relative to the share expected by chance.

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 3/5. Relevance: 2/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m26_0 | Normalized contour symmetry | float | Mean of the left-right and top-bottom shares divided by the share expected for key pixels at random positions (1 = chance level). |  |
| m26_1 | Left-right contour symmetry | float | Share of contour key pixels with a counterpart within 4 px of their mirrored position across the central vertical axis. |  |
| m26_2 | Top-bottom contour symmetry | float | Share of contour key pixels with a counterpart within 4 px of their mirrored position across the central horizontal axis. |  |

References:

1. Miniukovich, A. and De Angeli, A. (2014). Quantification of Interface Visual Complexity. In Proceedings of the 2014 International Working Conference on Advanced Visual Interfaces (AVI '14), pp. 153-160. ACM. <https://doi.org/10.1145/2598153.2598173>
2. Miniukovich, A. and De Angeli, A. (2014). Visual Impressions of Mobile App Interfaces. In Proceedings of the 8th Nordic Conference on Human-Computer Interaction (NordiCHI '14), pp. 31-40. ACM. <https://doi.org/10.1145/2639189.2641219>
3. Canny, J. (1986). A Computational Approach to Edge Detection. IEEE Transactions on Pattern Analysis and Machine Intelligence, PAMI-8(6), 679-698. <https://doi.org/10.1109/TPAMI.1986.4767851>

### m30 MD-EAM (Multi-Duration Element Attention Model)

Predicted visual attention after 0.5, 3, and 5 seconds of viewing, as heatmaps and as heatmaps blended over the screenshot.

Input: Image. GUI types: desktop. Speed: medium. Evidence: 4/5. Relevance: 5/5.

License: NOASSERTION, no commercial use (m30_mdeam.py is UIM code under the MIT License. multiduration_models.py is a PyTorch port of the file of the same name in Aalto Interface Metrics (AIM). That file derives from src/multiduration_models.py of diviz-mit/multiduration-saliency. That repository has no license. Its authors hold all rights, so the MIT License of AIM does not cover their code. The model has the architecture of Fosco et al. (2020) and loads the original Keras checkpoint. Yao Wang added this checkpoint to aalto-ui/aim (MIT) in June 2023, in commit d5b53bb, and uim download-models fetches it from there. The authors publish their code under GPLv3 in DaRUS (doi:10.18419/DARUS-3361). This record does not contain the checkpoint, and the authors have not stated a license for it. Wang, Bâce, and Bulling (2023) trained the checkpoint on MASSVIS-MDEFD, which derives from MASSVIS. The MASSVIS images and annotations are for research and educational use only).

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m30_0 | MD-EAM prediction heatmap at 0.5 seconds | b64 |  |  |
| m30_1 | MD-EAM prediction heatmap at 3 seconds | b64 |  |  |
| m30_2 | MD-EAM prediction heatmap at 5 seconds | b64 |  |  |
| m30_3 | MD-EAM prediction heatmap overlay at 0.5 seconds | b64 |  |  |
| m30_4 | MD-EAM prediction heatmap overlay at 3 seconds | b64 |  |  |
| m30_5 | MD-EAM prediction heatmap overlay at 5 seconds | b64 |  |  |

References:

1. Wang, Y., Bâce, M., and Bulling, A. (2023). Scanpath Prediction on Information Visualisations. IEEE Transactions on Visualization and Computer Graphics, 1-15. <https://doi.org/10.1109/TVCG.2023.3242293>
2. Fosco, C., Newman, A., Sukhum, P., Zhang, Y.B., Zhao, N., Oliva, A., and Bylinskii, Z. (2020). How Much Time Do You Have? Modeling Multi-Duration Saliency. In Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR), pp. 4472-4481. <https://doi.org/10.1109/CVPR42600.2020.00453>

## Consistency

### m39 Component consistency

Number of distinct button heights, form field heights, and button corner radii, button labels that appear with different sizes, and near-duplicate heights less than 15 % apart. The limits are UIM conventions without empirical validation.

Input: URL (DOM). GUI types: desktop, mobile. Speed: fast. Evidence: 2/5. Relevance: 3/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m39_0 | Buttons | int | Buttons, inputs of type button, and links styled as buttons with a height of 12 to 96 CSS px. |  |
| m39_1 | Distinct button heights | int | Number of button height clusters (tolerance 1 CSS px). | good: 0 to 3 (3 or fewer heights)<br>normal: 4 (4 heights)<br>bad: at least 5 (5 or more heights) |
| m39_2 | Distinct form field heights | int | Number of height clusters of single-line inputs and selects (tolerance 1 CSS px). | good: 0 to 3 (3 or fewer heights)<br>normal: 4 (4 heights)<br>bad: at least 5 (5 or more heights) |
| m39_3 | Labels with inconsistent button sizes | int | Button labels used by two or more buttons with heights more than 1 px apart or font sizes more than 0.5 px apart. | good: 0 (No label appears with different sizes)<br>bad: at least 1 (Some labels appear with different sizes) |
| m39_4 | Distinct button corner radii | int | Number of corner radius clusters of buttons (tolerance 1 CSS px). |  |
| m39_5 | Button heights | str | Button count per height cluster with the step from the previous cluster, and labels with inconsistent sizes. |  |
| m39_6 | Button height visualization | b64 | Buttons in the viewport outlined by height cluster with the height in px. |  |
| m39_7 | Near-duplicate button heights | int | Pairs of adjacent button height clusters less than 15 % apart, relative to the lower height. | good: 0 (No heights less than 15 % apart)<br>bad: at least 1 (Heights less than 15 % apart) |
| m39_8 | Near-duplicate form field heights | int | Pairs of adjacent form field height clusters less than 15 % apart, relative to the lower height. | good: 0 (No heights less than 15 % apart)<br>bad: at least 1 (Heights less than 15 % apart) |

References:

1. Mahajan, R., and Shneiderman, B. (1997). Visual and Textual Consistency Checking Tools for Graphical User Interfaces. IEEE Transactions on Software Engineering, 23(11), 722-735. <https://doi.org/10.1109/32.637386>
2. Nielsen, J. (1994). Enhancing the Explanatory Power of Usability Heuristics. In Proceedings of CHI '94, pp. 152-158. ACM. <https://doi.org/10.1145/191666.191729>
3. Grudin, J. (1989). The Case Against User Interface Consistency. Communications of the ACM, 32(10), 1164-1173. <https://doi.org/10.1145/67933.67934>
4. IBM Carbon Design System. Button style. <https://carbondesignsystem.com/components/button/style/>
5. Apple. Human Interface Guidelines: Buttons. <https://developer.apple.com/design/human-interface-guidelines/buttons>
6. Bootstrap. Buttons (version 5.3). <https://getbootstrap.com/docs/5.3/components/buttons/>

### m40 Alignment

Layout complexity (Bonsiepe, 1968), number of distinct left edges, and share of layout boxes with an edge more than 1 and at most 3 CSS px away from the edge of a nearby box. The near-miss rule is a heuristic without validation.

Input: URL (DOM). GUI types: desktop, mobile. Speed: fast. Evidence: 1/5. Relevance: 3/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m40_0 | Layout boxes | int | Layout boxes in the first viewport. |  |
| m40_1 | Layout complexity per box | float | Sum of Bonsiepe's C over left position, top position, width, and height in CSS px classes, divided by the number of boxes. Descriptive. |  |
| m40_2 | Distinct left edges | int | Number of unique rounded left positions of layout boxes. Descriptive. |  |
| m40_3 | Boxes with near-miss alignment | float | Share of layout boxes with an edge more than 1 and at most 3 CSS px away from the edge of a nearby box that is not aligned with it on the same axis (left, center, or right; top, middle, or bottom). Heuristic without validation. | good: 0 (No near misses)<br>normal: above 0 to 1 (Some edges are 1 to 3 px apart) |
| m40_4 | Near misses | str | Up to 10 near-miss pairs with edge, element, position, and offset. |  |
| m40_5 | Alignment visualization | b64 | Red: boxes in near-miss pairs with the offending edges. Gray: other boxes. |  |

References:

1. Bonsiepe, G. (1968). A Method of Quantifying Order in Typographic Design. Journal of Typographic Research, 2(3), 203-220. <https://journals.uc.edu/index.php/vl/article/view/5026>
2. Tullis, T. S. (1983). The Formatting of Alphanumeric Displays: A Review and Analysis. Human Factors, 25(6), 657-682. <https://doi.org/10.1177/001872088302500604>
3. Comber, T., and Maltby, J. R. (1997). Layout Complexity: Does It Measure Usability? In Human-Computer Interaction INTERACT '97, pp. 623-626. Springer. <https://doi.org/10.1007/978-0-387-35175-9_109>
4. Mahajan, R., and Shneiderman, B. (1997). Visual and Textual Consistency Checking Tools for Graphical User Interfaces. IEEE Transactions on Software Engineering, 23(11), 722-735. <https://doi.org/10.1109/32.637386>

### m41 Abbreviation consistency

Finds terms that the page abbreviates in one place and writes in full in another place, and groups that mix abbreviated and full labels. Reads the labels of controls, navigation, and headings. Links in running text or directly in the main landmark and texts of more than 6 words are skipped. English pages only.

Input: URL (DOM). GUI types: desktop, mobile. Speed: fast. Evidence: 2/5. Relevance: 3/5.

License: MIT.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m41_0 | Abbreviations | int | Distinct abbreviations (case-folded) from the dictionary, the period rule, and acronyms with an expansion on the page. None for pages without text and for pages not in English. |  |
| m41_1 | Terms both abbreviated and written in full | int | Distinct terms that occur abbreviated and in full in the labels, for example Info and Information. | good: 0 (No term appears in both forms)<br>bad: at least 1 (Some terms appear in both forms) |
| m41_2 | Groups mixing abbreviated and full labels | int | Groups (menus, lists, tables) in which one item abbreviates a term and another item writes the same term in full, or another month or weekday in full, for example Jan next to February. | good: 0 (No group mixes short and full forms)<br>normal: at least 1 (Check: some groups mix short and full forms) |
| m41_3 | Inconsistent terms | str | Abbreviation and full form pairs, then pairs from mixed groups. Reads Not applicable for other page languages. |  |

References:

1. Smith, S. L., and Mosier, J. N. (1986). Guidelines for Designing User Interface Software (ESD-TR-86-278). The MITRE Corporation. Guidelines 1.0/19, 1.0/20, 2.0/16, 2.0/18. <https://hcibib.org/sam/>
2. Ehrenreich, S. L. (1985). Computer abbreviations: Evidence and synthesis. Human Factors, 27(2), 143-155. <https://doi.org/10.1177/001872088502700202>
3. Mahajan, R., and Shneiderman, B. (1997). Visual and textual consistency checking tools for graphical user interfaces. IEEE Transactions on Software Engineering, 23(11), 722-735. <https://doi.org/10.1109/32.637386>
4. W3C (2023). Web Content Accessibility Guidelines (WCAG) 2.2. Success Criterion 3.1.4 Abbreviations (AAA). <https://www.w3.org/WAI/WCAG22/Understanding/abbreviations.html>
