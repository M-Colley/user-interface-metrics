# Case studies

UIM 3.0 was applied to three public websites with different purposes. GOV.UK offers government services and uses the GOV.UK Design System. The English Wikipedia presents encyclopedic content. OpenStreetMap is an interactive map application. The captures, the reports, and the summaries are in the [`case-studies`](https://github.com/M-Colley/user-interface-metrics/tree/main/case-studies) folder of the repository.

## Method

**Pages.** Each site was captured on its home page for the single-page metrics:

| Site | URL |
| --- | --- |
| GOV.UK | <https://www.gov.uk> |
| Wikipedia | <https://en.wikipedia.org/wiki/Main_Page?banner=none> |
| OpenStreetMap | <https://www.openstreetmap.org/#map=13/60.1699/24.9384> |

The parameter `banner=none` suppresses the fundraising banners of Wikipedia. The OpenStreetMap URL fixes the map view (Helsinki, zoom level 13). For the checks across pages, two more pages per site were captured: the benefits topic and the news search of GOV.UK, the article Finland and the help contents of Wikipedia, and the about and copyright pages of OpenStreetMap. The pages are listed in [`case-studies/sites.json`](https://github.com/M-Colley/user-interface-metrics/blob/main/case-studies/sites.json).

**Capture.** UIM captured the pages with Playwright 1.65.3 and Chromium 159 on 2026-12-09 between 20:13 and 20:18 UTC. The desktop viewport was 1280 × 800 CSS pixels. The mobile viewport was 390 × 844 CSS pixels with mobile emulation. The device scale factor was 1. Capture waited for the load event and then for network idle, at most 10 seconds. Consent dialogs stayed in place, so the GOV.UK captures show its cookie banner. After the screenshot and the DOM snapshot, capture hovered up to 10 icon-only controls per page that had no static tooltip. It recorded tooltips that appeared within 700 ms and spent at most 12 seconds per page on these probes. The pages for the checks across pages were captured on desktop.

**Evaluation.** The 41 metrics ran on the screenshot of the first viewport and on the DOM snapshot of each home page. Four metrics (m9, m21, m22, m30) apply to desktop GUIs, so 37 metrics ran on the mobile captures. Percentiles of desktop values refer to the ALEXA 500 reference data of AIM (427 desktop screenshots). Mobile values have no reference data. Evaluations with `--reference alexa500` use the same reference data. The checks across pages ran with `uim.consistency.compare` on the three desktop snapshots of each site.

**Reproduction.** The script reuses the stored captures, so a second run reproduces the reports. The option `--recapture` captures the pages again. The script also regenerates the metric visualizations, which the repository excludes.

```sh
python scripts/case_studies.py --sites case-studies/sites.json -o case-studies
```

## Results

Table 1 lists selected results of the home pages. The file `case-studies/summary.md` lists all results by metric, and `case-studies/consistency.csv` lists the checks across pages.

**Table 1.** Selected results of the home pages. Percentiles (P) refer to the ALEXA 500 reference data. The share of icon-only controls without tooltip refers to the controls with a determined tooltip status. n/a: not computed (too little prose or no links in running text).

| Result | GOV.UK desktop | GOV.UK mobile | Wikipedia desktop | Wikipedia mobile | OpenStreetMap desktop | OpenStreetMap mobile |
| --- | --- | --- | --- | --- | --- | --- |
| Icon-only controls (m37) | 1 | 1 | 10 | 12 | 12 | 10 |
| Icon-only controls without tooltip (m37) | 100 % | 100 % | 90 % | 100 % | 8 % | 10 % |
| Informative icons below 3:1 (m37) | 0 % | 0 % | 0 % | 0 % | 8 % | 0 % |
| Median perimetric complexity of icons (m37) | 82 | 82 | 102 | 86 | 41 | 38 |
| Links in running text (m38) | 1 | 1 | 111 | 105 | 4 | 0 |
| Links distinguished by color only (m38) | 0 % | 0 % | 0 % | 0 % | 100 % | n/a |
| Distinct button heights (m39) | 3 | 4 | 3 | 1 | 5 | 3 |
| Boxes with near-miss alignment (m40) | 0 % | 0 % | 12.5 % | 0 % | 7.5 % | 0 % |
| Terms abbreviated and written in full (m41) | 0 | 0 | 0 | 0 | 0 | 0 |
| Targets failing WCAG 2.2 SC 2.5.8 (m32) | 0 % | 0 % | 4.2 % | 0 % | 2.7 % | 14.3 % |
| Text smaller than 16 CSS px (m33) | 0 % | 0 % | 16 % | 14 % | 69 % | 84 % |
| Text failing WCAG 2.2 SC 1.4.3 (m36) | 0 % | 0 % | 0 % | 0 % | 29 % | 69 % |
| Flesch-Kincaid grade level (m35) | n/a | n/a | 11.8 | 11.9 | n/a | n/a |
| PNG file size (m1) | 77 kB (P4) | 60 kB | 231 kB (P18) | 85 kB | 876 kB (P90) | 390 kB |
| Subband entropy (m7) | 2.40 (P14) | 3.40 | 3.57 (P80) | 3.52 | 4.02 (P98) | 3.92 |
| Feature congestion (m8) | 4.38 (P42) | 8.68 | 7.39 (P98) | 8.45 | 7.21 (P97) | 8.50 |
| Colorfulness (m15) | 90.6 (P96) | 87.5 | 31.7 (P36) | 33.3 | 46.5 (P64) | 43.5 |
| NIMA mean score (m18) | 3.76 (P1) | 4.31 | 4.44 (P14) | 5.75 | 4.44 (P14) | 4.57 |

### Icons and tooltips

GOV.UK and Wikipedia show no tooltip for most of their icon-only controls. The one icon-only control of GOV.UK is the search toggle in the header, with the accessible name "Show search menu". It has no tooltip on desktop and on mobile. On the desktop Main Page of Wikipedia, 9 of 10 icon-only controls have no tooltip. These controls are the logos of the sister projects at the end of the page, linked images with alternative text and without a title attribute. On mobile, capture probed 10 of the 12 icon-only controls of Wikipedia, and none showed a tooltip.

OpenStreetMap shows tooltips for 11 of its 12 icon-only controls on desktop. The search button, the directions link, and the language selector use title attributes, and the 8 map controls use a tooltip library. The close button of the welcome box has no tooltip. All icon-only controls of the three sites have an accessible name.

One informative icon falls below the 3:1 contrast of WCAG 2.2 SC 1.4.11. It is the white icon of the directions link of OpenStreetMap on the blue background #7092FF, with a contrast of 2.9:1.

The icons of Wikipedia have the highest median perimetric complexity (102 on desktop), followed by GOV.UK (82) and OpenStreetMap (41). Perimetric complexity predicts the efficiency of letter identification (Pelli et al., 2006). Interface icons have no validated thresholds, so UIM reports the medians as descriptive values.

### Color as the only cue

OpenStreetMap distinguishes the links in the text of its welcome box by color alone. The four links "Fastly", "OSMF corporate members", "partners", and "Terms of Use" have no underline and no other style difference. Their color #2244DD has a contrast of 2.16:1 to the text color #212529. The axe-core rule link-in-text-block requires a contrast of 3:1 to the surrounding text for links without a non-color cue. Wikipedia does not underline its 111 links in running text either. Its link color #3366CC has a contrast of 3.0:1 to the text color #202122 and meets the rule at its threshold. GOV.UK underlines the one link in running text on its home page.

No state indicator relied on color alone. The desktop Main Page of Wikipedia had two rated state indicators, and both passed. The other five home pages had no state indicators.

### Consistency of buttons, landmarks, and alignment

All three sites use more than three button heights across their three pages. GOV.UK uses 5 heights, Wikipedia 6, and OpenStreetMap 5.

The button heights of GOV.UK follow the roles of the buttons. The buttons of the GOV.UK Design System in the cookie banner and in the feedback component are 37 to 38 px high. The search buttons take the height of their input fields, 50 px on the home page and 40 px on the search page. The menu and search toggles in the header are 61 px high, and the filter toggles of the news search are 25 px high. A search button that matches the height of its input field adds a height cluster. The limit of three heights in m39 therefore counts such buttons against the design system.

Wikipedia uses buttons from 14 to 44 px high. The label "hide" appears in two sizes. It is 22 px high with a font size of 12 px in the side menus and 21 px high with a font size of 14.1 px on collapsible boxes in the content.

OpenStreetMap uses five button heights on the map page, from 23 px for "Where is this?" to 40 px. Its header buttons (Edit, Log In, Sign Up) are 34 to 35 px high, and the two buttons of the welcome box are 38 px high. The about and copyright pages use one button height each.

Wikipedia moves four labeled navigation landmarks between its pages. The namespace tabs start at 36 px on the Main Page, at 48 px on the help page, and at 256 px on the article Finland, where the table of contents occupies the left column. On the help page, the view tabs, the page tools, and the appearance menu are shifted by 12 to 20 px. GOV.UK and OpenStreetMap keep their repeated landmarks in place. The check skips unlabeled landmarks whose number differs between the pages, for example the nine navigation boxes at the end of the article Finland.

The desktop Main Page of Wikipedia has the most near misses in alignment (12.5 % of 48 layout boxes). For example, the top edge of the logo is 3 px above the top edge of the search form in the header. On OpenStreetMap, the left edges of the logo and the search field differ by 2 px. The text blocks of the main content share their left edges most on OpenStreetMap. The ratio of the distinct left edges on all pages to the mean number per page is 1.31 for OpenStreetMap, 2.31 for GOV.UK, and 2.70 for Wikipedia. A ratio of 1 means that all pages use the same left edges. The main landmarks of the GOV.UK home page and benefits page span the full window width. The main landmark of the news search spans the content column from 160 to 1120 px.

### Abbreviations

The abbreviation check found one term in both forms across pages. The help page of Wikipedia uses "FAQ" in the heading "FAQ and interactive help", in the field label "Search the FAQ", and in the navigation box ("FAQs", "Readers' FAQ"). The link next to that field spells the term out as "Frequently Asked Questions". The single-page metric m41 found no term in both forms on the six home pages.

### Accessibility

OpenStreetMap has the lowest text contrast of the three sites. On desktop, 29 % of its text characters fail the AA level of WCAG 2.2 SC 1.4.3. The failing texts are the gray header links (#888888 on white, 3.54:1), the green "Edit" link (#7EBC6F, 2.26:1), and the link "Where is this?" (#7092FF, 2.90:1). The white labels of the two buttons in the welcome box (on #7092FF, 2.90:1) fail as well. The green donation link in the attribution bar (#60A94F) has 2.58:1 against the rendered background, where the map shows through the bar. On mobile, the first viewport shows the map and the attribution bar. The share of 69 % refers to the 52 characters of the bar with a determined background. The map labels are part of the map images and outside the text of the DOM. The image-based metric m31 analyzes the text that OCR detects in the screenshot, including text in images. It rates 12 % (desktop) and 19 % (mobile) of the detected text elements below 4.5:1. GOV.UK and Wikipedia pass the AA level on all text.

OpenStreetMap has the highest share of small and crowded targets on mobile, where 2 of 14 targets (14.3 %) fail WCAG 2.2 SC 2.5.8. On desktop, 2.7 % of the targets of OpenStreetMap and 4.2 % of the targets of Wikipedia fail. All targets of GOV.UK pass, with a median size of 44 px.

OpenStreetMap sets 69 % (desktop) and 84 % (mobile) of its visible characters below 16 px. Wikipedia sets 16 % and 14 % below 16 px, and GOV.UK sets none.

The prose of the Wikipedia Main Page has a Flesch-Kincaid grade level of 11.8 on desktop (Flesch Reading Ease 38.9). WCAG 2.2 SC 3.1.5 associates the lower secondary education level with about grade 9. The home pages of GOV.UK and OpenStreetMap have 45 and 50 words of prose with sentence punctuation, below the minimum of 100 words of m35. All three sites set the viewport to the device width, and none overflows horizontally on mobile.

### Visual complexity and aesthetics

GOV.UK has the simplest first viewport of the three sites by the AIM measures. Its PNG file size ranks at P4 of the reference data and its subband entropy at P14. The first viewport consists of the cookie banner and a blue header with the search field. The large blue area raises the colorfulness to P96. NIMA rates the GOV.UK screenshot at P1, the lowest aesthetic score of the three sites.

OpenStreetMap has the most complex first viewport, because the map fills most of it. Its PNG file size ranks at P90, its subband entropy at P98, and its feature congestion at P97. Wikipedia ranks between the two sites on PNG file size (P18) and subband entropy (P80). Its feature congestion ranks at P98.

## Defects found by the case studies

The case studies tested UIM on live pages. They exposed six defects, which were fixed before the final run:

- m35 joined interface fragments such as link lists into one text. The GOV.UK home page received a Flesch-Kincaid grade level of 41. m35 now reads the text blocks that end with sentence punctuation.
- m19 returned 0 for a GUI without dynamic color clusters (GOV.UK mobile). The ratio is undefined in that case, and m19 now returns None.
- m41 read the texts of all interactive targets and labels. It now skips links in running text, links in the main content, and texts of more than six words.
- The landmark check across pages matched unlabeled landmarks by their order. Pages with different numbers of such landmarks, for example articles with navigation boxes, produced moves between unrelated landmarks. The check now matches unlabeled landmarks by order on pages with equal numbers of them.
- Capture classified links with one lowercase word as ligature icons if the font stack contained a symbol font such as Segoe UI Symbol. The link "partners" of OpenStreetMap counted as an icon-only control without tooltip.
- m37 estimated the contrast of icons from the screenshot with the 90th percentile of the pixel contrast. Thin glyphs in padded boxes then measured as background, for example the close button of OpenStreetMap at 1.0:1. m37 now uses the 99th percentile.

## Limitations

The case studies describe one capture per page at one point in time. Live pages change with content, experiments, and consent dialogs, so a new capture can give other values. The reference data stems from screenshots of popular websites taken for AIM and reflects the web design of that time. The heuristics of the DOM metrics, for example the tooltip probes of m37 and the abbreviation rules of m41, have not been validated against human judgments. The tooltip probes hover with a mouse, which touch screens lack. The tooltip results of the mobile captures therefore describe the hover behavior of the mobile pages. The judgments in the reports (good, bad) apply the thresholds of the cited guidelines or UIM conventions. Expert reviews and usability tests can confirm or reject them.

## References

- Deque Systems. axe-core rule link-in-text-block, version 4.14.1. <https://github.com/dequelabs/axe-core>
- Pelli, D. G., Burns, C. W., Farell, B., and Moore-Page, D. C. (2006). Feature detection and letter identification. Vision Research, 46(28), 4646-4674. <https://doi.org/10.1016/j.visres.2006.04.023>
- W3C (2023). Web Content Accessibility Guidelines (WCAG) 2.2. <https://www.w3.org/TR/WCAG22/>
