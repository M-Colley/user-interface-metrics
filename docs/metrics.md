# Metrics reference

UIM provides 36 metrics in 4 categories. This page is generated from the `metadata.json` file of each metric by `scripts/gen_metrics_reference.py`.

Image metrics need a screenshot. Image + segments metrics also need the GUI element detection, which UIM runs automatically. URL (DOM) metrics analyze the rendered document and need a URL as input. Score ranges of image metrics come from AIM and apply to desktop screenshots only; ranges of DOM metrics follow WCAG 2.2 and apply to both GUI types.

## Overview

| ID | Metric | Category | Input | GUI types | Speed |
| --- | --- | --- | --- | --- | --- |
| m1 | [PNG file size](#m1-png-file-size) | Color Perception | Image | desktop, mobile | fast |
| m2 | [JPEG file size](#m2-jpeg-file-size) | Perceptual Fluency | Image | desktop, mobile | fast |
| m3 | [Distinct RGB values](#m3-distinct-rgb-values) | Color Perception | Image | desktop, mobile | fast |
| m4 | [Contour density](#m4-contour-density) | Perceptual Fluency | Image | desktop, mobile | fast |
| m5 | [Figure-ground contrast](#m5-figure-ground-contrast) | Perceptual Fluency | Image | desktop, mobile | fast |
| m6 | [Contour congestion](#m6-contour-congestion) | Perceptual Fluency | Image | desktop, mobile | medium |
| m7 | [Subband entropy](#m7-subband-entropy) | Perceptual Fluency | Image | desktop, mobile | medium |
| m8 | [Feature congestion](#m8-feature-congestion) | Perceptual Fluency | Image | desktop, mobile | medium |
| m9 | [UMSI (Unified Model of Saliency and Importance)](#m9-umsi-unified-model-of-saliency-and-importance) | Perceptual Fluency | Image | desktop | medium |
| m10 | [WAVE (Weighted Affective Valence Estimates)](#m10-wave-weighted-affective-valence-estimates) | Color Perception | Image | desktop, mobile | fast |
| m11 | [Static clusters](#m11-static-clusters) | Color Perception | Image | desktop, mobile | fast |
| m12 | [Dynamic clusters](#m12-dynamic-clusters) | Color Perception | Image | desktop, mobile | medium |
| m13 | [Luminance standard deviation](#m13-luminance-standard-deviation) | Color Perception | Image | desktop, mobile | fast |
| m14 | [LAB average and standard deviation](#m14-lab-average-and-standard-deviation) | Color Perception | Image | desktop, mobile | fast |
| m15 | [Colorfulness (Hasler and Süsstrunk)](#m15-colorfulness-hasler-and-susstrunk) | Color Perception | Image | desktop, mobile | fast |
| m16 | [HSV average and standard deviation](#m16-hsv-average-and-standard-deviation) | Color Perception | Image | desktop, mobile | fast |
| m17 | [Distinct values of Hue, Saturation, and Value](#m17-distinct-values-of-hue-saturation-and-value) | Color Perception | Image | desktop, mobile | fast |
| m18 | [NIMA (Neural IMage Assessment)](#m18-nima-neural-image-assessment) | Aesthetics | Image | desktop, mobile | fast |
| m19 | [Distinct RGB values per dynamic cluster](#m19-distinct-rgb-values-per-dynamic-cluster) | Color Perception | Image | desktop, mobile | medium |
| m20 | [Color harmony](#m20-color-harmony) | Color Perception | Image | desktop, mobile | slow |
| m21 | [Grid quality](#m21-grid-quality) | Perceptual Fluency | Image + segments | desktop | fast |
| m22 | [White space](#m22-white-space) | Perceptual Fluency | Image + segments | desktop | fast |
| m23 | [Color blindness](#m23-color-blindness) | Accessibility | Image | desktop, mobile | fast |
| m24 | [AIM legacy segmentation](#m24-aim-legacy-segmentation) | Perceptual Fluency | Image | desktop, mobile | fast |
| m25 | [UIED segmentation](#m25-uied-segmentation) | Perceptual Fluency | Image + segments | desktop, mobile | fast |
| m26 | [Mirror symmetry (contour pixel)](#m26-mirror-symmetry-contour-pixel) | Perceptual Fluency | Image | desktop, mobile | fast |
| m27 | [Quadtree decomposition](#m27-quadtree-decomposition) | Aesthetics | Image | desktop, mobile | medium |
| m28 | [Layout aesthetics (Ngo et al.)](#m28-layout-aesthetics-ngo-et-al) | Aesthetics | Image + segments | desktop, mobile | fast |
| m29 | [Fractal dimension](#m29-fractal-dimension) | Aesthetics | Image | desktop, mobile | fast |
| m30 | [MD-EAM (Multi-Duration Element Attention Model)](#m30-md-eam-multi-duration-element-attention-model) | Perceptual Fluency | Image | desktop | medium |
| m31 | [Text contrast (image-based)](#m31-text-contrast-image-based) | Accessibility | Image + segments | desktop, mobile | fast |
| m32 | [Target size](#m32-target-size) | Accessibility | URL (DOM) | desktop, mobile | fast |
| m33 | [Text size](#m33-text-size) | Accessibility | URL (DOM) | desktop, mobile | fast |
| m34 | [Mobile viewport and reflow](#m34-mobile-viewport-and-reflow) | Accessibility | URL (DOM) | mobile | fast |
| m35 | [Readability](#m35-readability) | Accessibility | URL (DOM) | desktop, mobile | fast |
| m36 | [Text contrast (DOM-based)](#m36-text-contrast-dom-based) | Accessibility | URL (DOM) | desktop, mobile | fast |

## Accessibility

### m23 Color blindness

A physiologically-based model for simulation of color vision deficiency.

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 4/5. Relevance: 5/5.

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

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m34_0 | Viewport set to device width | int | 1 if a viewport meta element declares width=device-width. | bad: 0 (Missing)<br>good: 1 (Present) |
| m34_1 | Horizontal overflow | int | Document width beyond the viewport width, in CSS px. | good: 0 (No horizontal scrolling)<br>bad: at least 1 (Horizontal scrolling) |
| m34_2 | Zoom disabled | int | 1 if user-scalable=no or maximum-scale below 2. | good: 0 (Zoom allowed)<br>bad: 1 (Zoom disabled) |

References:

1. W3C (2023). Web Content Accessibility Guidelines (WCAG) 2.2. W3C Recommendation, 5 October 2023. <https://www.w3.org/TR/WCAG22/>
2. W3C (2023). Understanding Success Criterion 1.4.10: Reflow. <https://www.w3.org/WAI/WCAG22/Understanding/reflow.html>

### m35 Readability

Flesch Reading Ease and Flesch-Kincaid grade level of the prose on English pages with at least 100 words of prose.

Input: URL (DOM). GUI types: desktop, mobile. Speed: fast. Evidence: 3/5. Relevance: 3/5.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m35_0 | Flesch Reading Ease | float | Higher is easier; 60 to 70 corresponds to standard English prose. | bad: at most 49.99 (Difficult)<br>normal: 50 to 59.99 (Fairly difficult)<br>good: at least 60 (Standard or easier) |
| m35_1 | Flesch-Kincaid grade level | float | US school grade needed to understand the text. WCAG 2.2 SC 3.1.5 (AAA) refers to the lower secondary level (about grade 9). | good: at most 9 (Lower secondary level or below)<br>normal: at least 9.0001 (Above lower secondary level) |
| m35_2 | Prose words | int | Number of words in paragraphs, list items, block quotes, definitions, and figure captions. |  |

References:

1. Flesch, R. (1948). A New Readability Yardstick. Journal of Applied Psychology, 32(3), 221-233. <https://doi.org/10.1037/h0057532>
2. Kincaid, J. P., Fishburne, R. P., Rogers, R. L., and Chissom, B. S. (1975). Derivation of New Readability Formulas (Automated Readability Index, Fog Count and Flesch Reading Ease Formula) for Navy Enlisted Personnel. Research Branch Report 8-75. Naval Technical Training Command. <https://doi.org/10.21236/ADA006655>
3. W3C (2023). Web Content Accessibility Guidelines (WCAG) 2.2. W3C Recommendation, 5 October 2023. <https://www.w3.org/TR/WCAG22/>

### m36 Text contrast (DOM-based)

Contrast ratio between visible text and its rendered background in the first viewport, checked against WCAG 2.2 Success Criteria 1.4.3 (AA) and 1.4.6 (AAA).

Input: URL (DOM). GUI types: desktop, mobile. Speed: fast. Evidence: 4/5. Relevance: 5/5.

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

## Aesthetics

### m18 NIMA (Neural IMage Assessment)

The predicted technical and aesthetic qualities of images.

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 2/5. Relevance: 2/5.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m18_0 | NIMA mean score | float |  | bad: 0 to 4.728 (Poor)<br>normal: 4.729 to 5.8193 (Fair)<br>good: 5.8194 to 10 (Good) |
| m18_1 | NIMA standard deviation score | float |  | normal: 0 to 1.7074 (Meaningless)<br>normal: 1.7075 to 1.8683 (Meaningless)<br>normal: at least 1.8684 (Meaningless) |

References:

1. Talebi, H. and Milanfar, P. (2018). NIMA: Neural Image Assessment. IEEE Transactions on Image Processing, 27(8), 3998-4011. <https://doi.org/10.1109/TIP.2018.2831899>

### m27 Quadtree decomposition

Balance, symmetry, and equilibrium of the leaves of a color-entropy quadtree decomposition, and the number of leaves as an indicator of visual complexity.

Input: Image. GUI types: desktop, mobile. Speed: medium. Evidence: 3/5. Relevance: 3/5.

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

The 14 layout aesthetics measures of Ngo, Teo, and Byrne (2003), computed from the bounding boxes of the top-level UI elements. All values are in [0, 1]; higher values are more aesthetic according to the model.

Input: Image + segments. GUI types: desktop, mobile. Speed: fast. Evidence: 3/5. Relevance: 3/5.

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

1. Ngo, D. C. L., Teo, L. S., and Byrne, J. G. (2003). Modelling interface aesthetics. Information Sciences, 152, 25-46. <https://doi.org/10.1016/S0020-0255(02)00404-8>
2. Zen, M. and Vanderdonckt, J. (2014). Towards an evaluation of graphical user interfaces aesthetics based on metrics. In 2014 IEEE Eighth International Conference on Research Challenges in Information Science (RCIS), pp. 1-12. IEEE. <https://doi.org/10.1109/RCIS.2014.6861050>

### m29 Fractal dimension

Box-counting dimension of the Canny contour map: least-squares slope of log N(s) against log(1/s) for box sizes s = 2, 4, ..., 2^k px.

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 2/5. Relevance: 2/5.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m29_0 | Fractal dimension | float | Box-counting dimension of the contour map: 0 for isolated points, 1 for straight lines, up to 2 for contours that fill the image. |  |

References:

1. Mandelbrot, B. B. (1982). The Fractal Geometry of Nature. W. H. Freeman, San Francisco. ISBN 0-7167-1186-9.
2. Spehar, B., Clifford, C. W. G., Newell, B. R., and Taylor, R. P. (2003). Universal aesthetic of fractals. Computers & Graphics, 27(5), 813-820. <https://doi.org/10.1016/S0097-8493(03)00154-7>
3. Canny, J. (1986). A Computational Approach to Edge Detection. IEEE Transactions on Pattern Analysis and Machine Intelligence, PAMI-8(6), 679-698. <https://doi.org/10.1109/TPAMI.1986.4767851>

## Color Perception

### m1 PNG file size

The file size (in bytes) of an image, saved in the PNG format (24-bit per pixel).

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 1/5. Relevance: 2/5.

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

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m3_0 | Number of distinct RGB values | int |  | good: 0 to 2713 (Colorless)<br>normal: 2714 to 9763 (Fair)<br>bad: at least 9764 (Colorful) |

References:

1. Miniukovich, A. and De Angeli, A. (2015). Computation of Interface Aesthetics. In Proceedings of the 33rd Annual ACM Conference on Human Factors in Computing Systems (CHI '15), pp. 1163-1172. ACM. <https://doi.org/10.1145/2702123.2702575>
2. Miniukovich, A. and De Angeli, A. (2014). Visual Impressions of Mobile App Interfaces. In Proceedings of the 8th Nordic Conference on Human-Computer Interaction (NordiCHI '14), pp. 31-40. ACM. <https://doi.org/10.1145/2639189.2641219>
3. Miniukovich, A. and De Angeli, A. (2014). Quantification of Interface Visual Complexity. In Proceedings of the 2014 International Working Conference on Advanced Visual Interfaces (AVI '14), pp. 153-160. ACM. <https://doi.org/10.1145/2598153.2598173>

### m10 WAVE (Weighted Affective Valence Estimates)

The mean of a mapping of pixel colors to the color preference values.

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 3/5. Relevance: 2/5.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m10_0 | Average WAVE score across pixels | float |  | bad: 0 to 0.5009 (Poor)<br>normal: 0.501 to 0.6126 (Fair)<br>good: 0.6127 to 1 (Good) |

References:

1. Palmer, S.E. and Schloss, K.B. (2010). An Ecological Valence Theory of Human Color Preference. Proceedings of the National Academy of Sciences, 107(19), 8877-8882. <https://doi.org/10.1073/pnas.0906172107>

### m11 Static clusters

The number of static color clusters, that is, occupied cells of a 32 x 32 x 32 grid over the RGB color space; only cells with more than five pixels are counted.

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 2/5. Relevance: 3/5.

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

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m13_0 | Luminance standard deviation | float |  | bad: 0 to 56.4449 (Low)<br>good: 56.445 to 85.9416 (Medium)<br>bad: at least 85.9417 (High) |

References:

1. Miniukovich, A. and De Angeli, A. (2014). Quantification of Interface Visual Complexity. In Proceedings of the 2014 International Working Conference on Advanced Visual Interfaces (AVI '14), pp. 153-160. ACM. <https://doi.org/10.1145/2598153.2598173>

### m14 LAB average and standard deviation

LAB color space average and standard deviation.

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 3/5. Relevance: 2/5.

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

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m15_0 | Colorfulness | float |  | normal: 0 to 26.0989 (Less colorful)<br>normal: 26.099 to 54.1463 (Fair)<br>normal: at least 54.1464 (More colorful) |

References:

1. Hasler, D. and Suesstrunk, S.E. (2003). Measuring Colorfulness in Natural Images. In Human Vision and Electronic Imaging VIII, 5007, 87-95. SPIE. <https://doi.org/10.1117/12.477378>

### m16 HSV average and standard deviation

HSV color space average and standard deviation.

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 3/5. Relevance: 2/5.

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

The ratio of distinct RGB values to the number of dynamic clusters.

Input: Image. GUI types: desktop, mobile. Speed: medium. Evidence: 3/5. Relevance: 3/5.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m19_0 | Ratio of distinct RGB values to the number of dynamic clusters | float |  | normal: 0 to 12.2146 (Low color depth)<br>normal: 12.2147 to 18.5563 (Fair)<br>normal: at least 18.5564 (High color depth) |

References:

1. Miniukovich, A. and De Angeli, A. (2015). Computation of Interface Aesthetics. In Proceedings of the 33rd Annual ACM Conference on Human Factors in Computing Systems (CHI '15), pp. 1163-1172. ACM. <https://doi.org/10.1145/2702123.2702575>
2. Miniukovich, A. and De Angeli, A. (2014). Visual Impressions of Mobile App Interfaces. In Proceedings of the 8th Nordic Conference on Human-Computer Interaction (NordiCHI '14), pp. 31-40. ACM. <https://doi.org/10.1145/2639189.2641219>

### m20 Color harmony

The closest harmonic color scheme and distance to it.

Input: Image. GUI types: desktop, mobile. Speed: slow. Evidence: 3/5. Relevance: 3/5.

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

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m5_0 | Figure-ground contrast | float |  | bad: 0 to 0.5786 (Low)<br>normal: 0.5787 to 0.6855 (Fair)<br>good: 0.6856 to 1 (High) |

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

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m9_0 | UMSI prediction heatmap | b64 |  |  |
| m9_1 | UMSI prediction heatmap overlay | b64 |  |  |

References:

1. Fosco, C., Casser, V., Bedi, A.K., O'Donovan, P., Hertzmann, A., and Bylinskii, Z. (2020). Predicting Visual Importance Across Graphic Design Types. In Proceedings of the 33rd Annual ACM Symposium on User Interface Software and Technology (UIST '20), pp. 249-260. ACM. <https://doi.org/10.1145/3379337.3415825>

### m21 Grid quality

Grid quality indicates the internal alignment of the various components or identifiable regions of the GUI with respect to each other.

Input: Image + segments. GUI types: desktop. Speed: fast. Evidence: 4/5. Relevance: 4/5.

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

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m22_0 | White space | float |  | normal: 0 to 0.3402 (Meaningless)<br>normal: 0.3403 to 0.6366 (Meaningless)<br>normal: 0.6367 to 1 (Meaningless) |

References:

1. Miniukovich, A. and De Angeli, A. (2015). Computation of Interface Aesthetics. In Proceedings of the 33rd Annual ACM Conference on Human Factors in Computing Systems (CHI '15), pp. 1163-1172. ACM. <https://doi.org/10.1145/2702123.2702575>

### m24 AIM legacy segmentation

A GUI element detection tool based on computer vision.

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 3/5. Relevance: 3/5.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m24_0 | AIM legacy segmented image | b64 |  |  |

References:

1. Oulasvirta, A., De Pascale, S., Koch, J., Langerak, T., Jokinen, J.P.P., Todi, K., Laine, M., Kristhombuge, M., Zhu, Y., Miniukovich, A., Palmas, G., and Weinkauf, T. (2018). Aalto Interface Metrics (AIM): A Service and Codebase for Computational GUI Evaluation. In Proceedings of the 31st Annual ACM Symposium on User Interface Software and Technology (UIST'18 Adjunct), pp. 16-19. ACM. <https://doi.org/10.1145/3266037.3266087>

### m25 UIED segmentation

A GUI element detection toolkit that leverages old-fashioned computer vision algorithms for non-text region extraction, and deep learning models to perform text detection and recognition.

Input: Image + segments. GUI types: desktop, mobile. Speed: fast. Evidence: 3/5. Relevance: 3/5.

| Result | Name | Type | Description | Score ranges |
| --- | --- | --- | --- | --- |
| m25_0 | UIED segmented image | b64 |  |  |

References:

1. Xie, M., Feng, S., Xing, Z., Chen, J., and Chen, C. (2020). UIED: A Hybrid Tool for GUI Element Detection. In Proceedings of the 28th ACM Joint Meeting on European Software Engineering Conference and Symposium on the Foundations of Software Engineering (ESEC/FSE '20), pp. 1655-1659. ACM. <https://doi.org/10.1145/3368089.3417940>
2. Chen, J., Xie, M., Xing, Z., Chen, C., Xu, X., Zhu, L., and Li, G. (2020). Object Detection for Graphical User Interface: Old Fashioned or Deep Learning or a Combination? In Proceedings of the 28th ACM Joint Meeting on European Software Engineering Conference and Symposium on the Foundations of Software Engineering (ESEC/FSE '20), pp. 1202-1214. ACM. <https://doi.org/10.1145/3368089.3409691>

### m26 Mirror symmetry (contour pixel)

Share of contour key pixels with a counterpart at the mirrored position across the central vertical axis and across the central horizontal axis, and their mean relative to the share expected by chance.

Input: Image. GUI types: desktop, mobile. Speed: fast. Evidence: 3/5. Relevance: 2/5.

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

The predicted human attention at three viewing durations (0.5, 3, and 5 seconds), visualized as heatmaps and heatmap overlays.

Input: Image. GUI types: desktop. Speed: medium. Evidence: 4/5. Relevance: 5/5.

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
