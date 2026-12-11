# Domain standards

UIM can check a captured page against requirements of domain-specific UI standards. The rules cover eight domains: medication display in healthcare, driver distraction in vehicles, flight deck alerting, military human engineering, nuclear control rooms, crewed spaceflight, shipborne navigation displays, and a web accessibility baseline. Each rule implements one or more clauses of a published standard, regulation, or guideline. The [rule table](#rules) gives the source, version, and clause of every rule.

The checks are optional. No rule runs unless a configuration selects it. Metrics, reports, and DOM snapshots stay unchanged when no rule is selected.

A rule checks the requirement as stated in its clause, on the rendered page. It cannot decide whether a requirement applies to a given element when the decision needs domain knowledge, for example whether a word is a drug name or whether a field serves text messaging. Such rules are advisory: they list candidates for manual review. Requirements that no automated check of a screenshot and DOM can decide are listed under [Excluded requirements](#excluded-requirements). A page that passes all rules can still violate its standard.

## Quick start

```sh
pip install "user-interface-metrics[capture,standards]"
playwright install chromium

uim rules --domain medical                       # list rules and clauses
uim capture https://example.org -o shots/ --standards
uim check shots/example.org_dom.json --domain medical \
    --param medical.brackets:scope=.medication-line
uim check https://example.org --config standards.toml --strict -o standards.json
```

## Brackets in medication names

No source reviewed for UIM requires one space between a bracket and a drug name. The sources state the following:

- NHS CUI Medication Line, version 2.0.0.0, MEDi-028 (Mandatory, evidence rating High), prohibits brackets in medication lines: "Use alternatives such as a dash or a black dot ( ● ) instead of brackets". The guidance contains no rule on spaces next to brackets.
- ISMP Guidelines for Safe Electronic Communication of Medication Information (2019), guideline 21, puts a reference drug name in parentheses after the intended product. It contains no rule on spaces.
- The ISMP List of Error-Prone Abbreviations, Symbols, and Dose Designations (2024) has no entry on brackets.
- The [NHS Dictionary of medicines and devices (dm+d) Editorial Policy R2 v5.0](https://www.nhsbsa.nhs.uk/sites/default/files/2026-07/Editorial%20Policy_R2%20v5.0_Jul_26.docx) (NHSBSA, July 2026) uses brackets in product names: for the base, for a second strength expression, for radioisotopes in square brackets, and for biosimilar brand names. An example is "Dexamethasone (base) 3.8mg/1ml solution for injection vials". The examples place one space before the opening bracket and no space inside the brackets. The policy states no rule on these spaces.

UIM implements MEDi-028 as `medical.brackets`. This rule conflicts with ISMP guideline 21. Enable it to check conformance with the NHS CUI guidance.

## Enable and configure

### Command line

`uim check SOURCE` runs the selected rules on a DOM snapshot file or on a URL, which it captures first. Options select rules and set parameters:

| Option | Effect |
| --- | --- |
| `--domain`, `-d` | Run all rules of a domain. Repeat for more domains. |
| `--rule`, `-r` | Run one rule. Repeat for more rules. |
| `--param`, `-p` | Set a parameter as `RULE:KEY=VALUE`. The value is read as JSON if it parses, otherwise as a string. The rule runs. |
| `--config`, `-c` | Read a configuration file. The other options add to it. |
| `--viewing-distance`, `--ppi` | Set the [viewing conditions](#viewing-conditions). |
| `--no-advisory` | Leave out the advisory rules of the selected domains. |
| `--commercial-only` | Run only rules whose licenses allow commercial use. |
| `--json`, `-o` | Print the report as JSON, or write it to a file. |
| `--strict` | Exit with status 2 if a rule that is not advisory reports a violation. |

`uim rules` lists the rules with their clauses. `uim rules --json` adds the methods, parameters, limitations, and sources. `uim capture --standards` adds the inputs of the rules to the DOM snapshot. `uim evaluate --standards standards.toml` runs the metrics and the selected rules in one report.

### Configuration file

A TOML or JSON file selects rules and sets their parameters. The settings sit at the top level or in a `standards` table. In `pyproject.toml`, they sit in the table `[tool.uim.standards]`.

```toml
[standards]
domains = ["medical", "accessibility"]   # run all rules of these domains
include_advisory = true                  # default: true
commercial_only = false                  # default: false

[standards.viewing]
distance_mm = 600                        # default: 711.2
pixel_density_ppi = 110                  # default: 96

[standards.rules."medical.brackets"]
params = { scope = ".medication-line" }  # an entry selects the rule and sets parameters

[standards.rules."medical.tall_man"]
enabled = false                          # skip a rule of a selected domain
```

`"medical.tall_man" = false` in the table `[standards.rules]` is short for `enabled = false`. Unknown domains, rule IDs, and parameters are errors. CSS selectors are checked when the file is read.

### Python API

```python
import uim
from uim import standards

report = standards.check(
    "shots/example.org_dom.json",
    domains=["medical"],
    params={"medical.brackets": {"scope": ".medication-line"}},
    viewing={"distance_mm": 600, "pixel_density_ppi": 110},
)
for result in report.results.values():
    print(result.rule.id, result.status, result.violation_count)
    for violation in result.violations:
        print("   ", violation.locator, violation.box, violation.text, violation.detail)

evaluation = uim.evaluate(url="https://example.org", standards="standards.toml")
evaluation.standards.to_dict()
```

`standards.check` takes a DOM snapshot (a mapping or a JSON file) and a configuration (a `StandardsConfig`, a mapping, or a file). The keyword arguments `domains`, `rules`, `params`, `viewing`, `include_advisory`, and `commercial_only` add to the configuration. `uim.evaluate(..., standards=...)` runs the rules after the metrics and stores the report in `Evaluation.standards`. A URL capture then collects the inputs of the rules. `standards.list_rules`, `standards.get_rule`, `standards.domains`, and `standards.sources` give the registry.

## Inputs

Most rules read the `standards` section of the DOM snapshot. `uim capture --standards`, `uim check URL`, `uim.evaluate(url=..., standards=...)`, and `capture(..., collect_standards=True)` collect it. Rules report `not_applicable` without it. The section has its own version number (1). The `snapshot_version` of the DOM snapshot stays 2.

The section lists:

- text runs: the text of each visible text node with its box, font size, cap height, font style, text transform, text color, background color, and movement;
- prose blocks (`p`, `li`, `blockquote`, `dd`, `figcaption`): number of lines, content width, and mean character width of the font;
- media (`img`, `video`, `canvas`, `iframe`, `embed`, `object`, `svg`, and elements with `role="img"`): tag, role, `alt` attribute, and an approximation of the accessible name;
- text fields (`input`, `textarea`, and `contenteditable` elements): type and disabled state;
- the elements that contain these items and their ancestors, with tag, attributes, and parent.

The capture keeps up to 5,000 text runs, 1,000 prose blocks, 1,000 media, and 500 text fields per page. Text runs also count against the `max_text` limit of the capture (200,000 characters). The cap height comes from the metrics of the computed font: the browser measures the height of the letter H at 100 px and scales it to the font size. If the font cannot be measured, UIM uses 0.7 times the font size.

### Selectors

The parameters `scope`, `exclude`, and the alert parameters of the aviation and maritime rules take CSS selectors. `scope` limits a rule to elements inside the matching elements, and `exclude` skips them. UIM matches the selectors after the capture with Soup Sieve, which the `standards` extra installs. The captured element tree contains only the elements with text runs, media, or fields and their ancestors. Type, class, ID, and attribute selectors and the descendant and child combinators match as on the page. Structural pseudo-classes such as `:nth-child` and the sibling combinators `+` and `~` see only the captured elements. They can match other elements than on the page.

## Viewing conditions

Rules on character size convert the cap height *h* in pixels to the visual angle θ = 2 atan(*h* / 2*d*), where *d* is the viewing distance. The height in mm is *h* × 25.4 / *ppi*, where *ppi* is the number of screenshot pixels per inch on the physical display. The defaults are 711.2 mm (28 in) and 96 ppi. These are the conditions of the CSS reference pixel, under which one pixel subtends 1.28 minutes of arc.

Set `distance_mm` to the viewing distance that the standard prescribes, for example the greatest anticipated viewing distance (MIL-STD-1472H 5.17.18.2) or the design viewing distance (NUREG-0700 1.3.1-4). Set `pixel_density_ppi` to the pixel density of the target display, scaled by the ratio of display pixels to screenshot pixels. Example: a 12.3 in display with 1920 × 720 pixels has √(1920² + 720²) / 12.3 = 167 ppi. A capture with a 1920 × 720 viewport then uses 167 ppi.

NASA-STD-3001 Appendix F.5.1 g defines font height as the angle subtended by an uppercase letter. MIL-STD-1472H 5.17.18.2 and NUREG-0700 1.3.1-4 do not define how character height is measured. UIM uses the cap height for all three standards.

## Results

Each selected rule reports one status:

| Status | Meaning |
| --- | --- |
| `pass` | The rule checked at least one item and found no violation. |
| `fail` | The rule found violations. |
| `review` | An advisory rule found candidates for manual review. |
| `not_applicable` | The rule could not run, for example because a required parameter, the `standards` section, or items to check are missing. The message gives the reason. |
| `error` | The rule raised an unexpected exception. The message gives it. |

A rule result contains the status, the number of items checked, the violation count, the parameters that differ from the defaults, and the cited clauses. Each violation has a locator, a box, a text excerpt of up to 120 characters, and a detail message. The locator is a CSS selector path that starts at the nearest ancestor with an ID, for example `main#orders > p:nth-of-type(2)`. The box is `x`, `y`, `width`, and `height` in screenshot pixels, the coordinate system of the DOM metrics. The report also contains a summary, the viewing conditions, and the cited sources with their versions. With `--strict`, `uim check` exits with status 2 if a rule reports `fail`. Advisory rules never fail.

## Rules

`advisory` marks rules that report candidates for review. `needs scope` marks rules that run only with the parameter `scope`. The level column gives the normative wording of each clause as printed in the source.

<!-- rules:start -->
| Rule | Requirement | Source and version | Clause | Level | Type |
| --- | --- | --- | --- | --- | --- |
| [`accessibility.image_alt`](#accessibilityimage_alt) | Images have a text alternative | [WCAG 2.2](https://www.w3.org/TR/2024/REC-WCAG22-20241212/), W3C Recommendation<br>[W3C ACT rules](https://www.w3.org/WAI/standards-guidelines/act/rules/), rules as published on 2026-12-11<br>[EN 301 549 V4.1.1](https://www.etsi.org/deliver/etsi_en/301500_301599/301549/04.01.01_60/en_301549v040101p.pdf) | SC 1.1.1 Non-text Content<br>23a2a8<br>9.1.1.1 | Level A<br>ACT rule<br>shall |  |
| [`accessibility.page_title`](#accessibilitypage_title) | The page has a title | [WCAG 2.2](https://www.w3.org/TR/2024/REC-WCAG22-20241212/), W3C Recommendation<br>[W3C ACT rules](https://www.w3.org/WAI/standards-guidelines/act/rules/), rules as published on 2026-12-11<br>[EN 301 549 V4.1.1](https://www.etsi.org/deliver/etsi_en/301500_301599/301549/04.01.01_60/en_301549v040101p.pdf) | SC 2.4.2 Page Titled<br>2779a5<br>9.2.4.2 | Level A<br>ACT rule<br>shall |  |
| [`accessibility.page_lang`](#accessibilitypage_lang) | The page declares its language | [WCAG 2.2](https://www.w3.org/TR/2024/REC-WCAG22-20241212/), W3C Recommendation<br>[W3C ACT rules](https://www.w3.org/WAI/standards-guidelines/act/rules/), rules as published on 2026-12-11<br>[EN 301 549 V4.1.1](https://www.etsi.org/deliver/etsi_en/301500_301599/301549/04.01.01_60/en_301549v040101p.pdf) | SC 3.1.1 Language of Page<br>b5c3f8<br>9.3.1.1 | Level A<br>ACT rule<br>shall |  |
| [`automotive.video`](#automotivevideo) | No video while driving | [NHTSA distraction guidelines](https://www.govinfo.gov/content/pkg/FR-2013-04-26/pdf/2013-09883.pdf), 78 FR 24818 (FR Doc. 2013-09883)<br>[Alliance DF-T principles](https://www.autosinnovate.org/safety/driver-behavior/PDF_DF-T%20with%202006%20-Updates-prot.pdf), including 2006 updated sections | V.F.3<br>Principle 4.1, criterion | should<br>should |  |
| [`automotive.scrolling_text`](#automotivescrolling_text) | No automatically scrolling text while driving | [NHTSA distraction guidelines](https://www.govinfo.gov/content/pkg/FR-2013-04-26/pdf/2013-09883.pdf), 78 FR 24818 (FR Doc. 2013-09883)<br>[Alliance DF-T principles](https://www.autosinnovate.org/safety/driver-behavior/PDF_DF-T%20with%202006%20-Updates-prot.pdf), including 2006 updated sections | V.F.5<br>Principle 4.1 | should<br>should |  |
| [`automotive.images`](#automotiveimages) | No graphical or photographic images while driving | [NHTSA distraction guidelines](https://www.govinfo.gov/content/pkg/FR-2013-04-26/pdf/2013-09883.pdf), 78 FR 24818 (FR Doc. 2013-09883) | V.F.4 | should | advisory |
| [`automotive.text_entry`](#automotivetext_entry) | No manual text entry for messaging or browsing while driving | [NHTSA distraction guidelines](https://www.govinfo.gov/content/pkg/FR-2013-04-26/pdf/2013-09883.pdf), 78 FR 24818 (FR Doc. 2013-09883) | V.F.2 | should | advisory |
| [`aviation.alert_colors`](#aviationalert_colors) | Alert colors: red for warnings, amber or yellow for cautions | [14 CFR 25.1322](https://www.govinfo.gov/content/pkg/CFR-2026-title14-vol1/xml/CFR-2026-title14-vol1-sec25-1322.xml), Amdt. 25-131, 75 FR 67209; CFR edition of 2026-01-01<br>[FAA AC 25-11B](https://www.faa.gov/documentLibrary/media/Advisory_Circular/AC_25-11B.pdf), 25-11B (active) | 25.1322(e)(1)<br>5.8, Table 5-1 | must<br>recommended |  |
| [`aviation.alert_color_reserved`](#aviationalert_color_reserved) | Red, amber, and yellow limited to alerts | [14 CFR 25.1322](https://www.govinfo.gov/content/pkg/CFR-2026-title14-vol1/xml/CFR-2026-title14-vol1-sec25-1322.xml), Amdt. 25-131, 75 FR 67209; CFR edition of 2026-01-01<br>[FAA AC 25-11B](https://www.faa.gov/documentLibrary/media/Advisory_Circular/AC_25-11B.pdf), 25-11B (active) | 25.1322(f)<br>Table 5-2, note 1 | must<br>should | advisory |
| [`maritime.italic`](#maritimeitalic) | No italic text | [IMO MSC.191(79)](https://wwwcdn.imo.org/localresources/en/KnowledgeCentre/IndexofIMOResolutions/MSCResolutions/MSC.191(79).pdf), adopted 2004-12-06, as amended by MSC.466(101) of 2019-06-14 | 5.2.2 | should |  |
| [`maritime.alert_colors`](#maritimealert_colors) | Red for alarms and yellow for warnings | [IMO MSC.191(79)](https://wwwcdn.imo.org/localresources/en/KnowledgeCentre/IndexofIMOResolutions/MSCResolutions/MSC.191(79).pdf), adopted 2004-12-06, as amended by MSC.466(101) of 2019-06-14<br>[IMO MSC.191(79)](https://wwwcdn.imo.org/localresources/en/KnowledgeCentre/IndexofIMOResolutions/MSCResolutions/MSC.191(79).pdf), adopted 2004-12-06, as amended by MSC.466(101) of 2019-06-14 | 5.5.2<br>5.7.1 | should<br>should |  |
| [`maritime.night_polarity`](#maritimenight_polarity) | Light text on a dark background at night | [IMO MSC.191(79)](https://wwwcdn.imo.org/localresources/en/KnowledgeCentre/IndexofIMOResolutions/MSCResolutions/MSC.191(79).pdf), adopted 2004-12-06, as amended by MSC.466(101) of 2019-06-14 | 5.3.2 | should |  |
| [`medical.trailing_zero`](#medicaltrailing_zero) | No trailing zero after a decimal point | [Joint Commission NPG.14.01.01](https://digitalassets.jointcommission.org/api/public/content/e393663d0d9b432294e93795a652beca?v=db83619d), 2026 Update 2, effective 2027-01-01<br>[NHS CUI Medication Line](https://webarchive.nationalarchives.gov.uk/ukgwa/20160921135209mp_/http://systems.digital.nhs.uk/data/cui/uig/medline.pdf), 2.0.0.0 Baseline<br>[ISMP electronic guidelines](https://www.ismp.org/system/files/resources/2019-03/Electronic-Guidelines-2019.pdf), 2019<br>[ISMP error-prone list](https://www.ismp.org/system/files/resources/2024-04/ISMP_ErrorProneAbbreviation_List.pdf), 2024 | NPG.14.01.01 EP 4<br>MEDi-015<br>13a<br>p. 6 | prohibited<br>Mandatory<br>Do not<br>Do not |  |
| [`medical.leading_zero`](#medicalleading_zero) | Leading zero before a decimal point | [Joint Commission NPG.14.01.01](https://digitalassets.jointcommission.org/api/public/content/e393663d0d9b432294e93795a652beca?v=db83619d), 2026 Update 2, effective 2027-01-01<br>[NHS CUI Medication Line](https://webarchive.nationalarchives.gov.uk/ukgwa/20160921135209mp_/http://systems.digital.nhs.uk/data/cui/uig/medline.pdf), 2.0.0.0 Baseline<br>[ISMP electronic guidelines](https://www.ismp.org/system/files/resources/2019-03/Electronic-Guidelines-2019.pdf), 2019 | NPG.14.01.01 EP 4<br>MEDi-016<br>13b | prohibited<br>Mandatory<br>Use |  |
| [`medical.error_prone_abbreviation`](#medicalerror_prone_abbreviation) | No prohibited abbreviations (U, IU, QD, QOD, MS, MSO4, MgSO4) | [Joint Commission NPG.14.01.01](https://digitalassets.jointcommission.org/api/public/content/e393663d0d9b432294e93795a652beca?v=db83619d), 2026 Update 2, effective 2027-01-01<br>[ISMP electronic guidelines](https://www.ismp.org/system/files/resources/2019-03/Electronic-Guidelines-2019.pdf), 2019 | NPG.14.01.01 EP 4<br>13c | prohibited<br>Never |  |
| [`medical.dose_unit_spacing`](#medicaldose_unit_spacing) | Space between dose and unit | [NHS CUI Medication Line](https://webarchive.nationalarchives.gov.uk/ukgwa/20160921135209mp_/http://systems.digital.nhs.uk/data/cui/uig/medline.pdf), 2.0.0.0 Baseline<br>[ISMP error-prone list](https://www.ismp.org/system/files/resources/2024-04/ISMP_ErrorProneAbbreviation_List.pdf), 2024<br>[ISMP electronic guidelines](https://www.ismp.org/system/files/resources/2019-03/Electronic-Guidelines-2019.pdf), 2019 | MEDi-041<br>p. 7<br>6 | Mandatory<br>Place<br>Always |  |
| [`medical.name_dose_spacing`](#medicalname_dose_spacing) | Space between drug name and dose | [ISMP error-prone list](https://www.ismp.org/system/files/resources/2024-04/ISMP_ErrorProneAbbreviation_List.pdf), 2024<br>[ISMP electronic guidelines](https://www.ismp.org/system/files/resources/2019-03/Electronic-Guidelines-2019.pdf), 2019 | p. 6<br>27 | Place<br>require |  |
| [`medical.thousands_separator`](#medicalthousands_separator) | Comma in numbers of 1,000 and above | [NHS CUI Medication Line](https://webarchive.nationalarchives.gov.uk/ukgwa/20160921135209mp_/http://systems.digital.nhs.uk/data/cui/uig/medline.pdf), 2.0.0.0 Baseline<br>[ISMP error-prone list](https://www.ismp.org/system/files/resources/2024-04/ISMP_ErrorProneAbbreviation_List.pdf), 2024<br>[ISMP electronic guidelines](https://www.ismp.org/system/files/resources/2019-03/Electronic-Guidelines-2019.pdf), 2019 | MEDi-017<br>p. 7<br>13e | Mandatory<br>Use<br>Include |  |
| [`medical.unit_period`](#medicalunit_period) | No full stop after a unit abbreviation | [NHS CUI Medication Line](https://webarchive.nationalarchives.gov.uk/ukgwa/20160921135209mp_/http://systems.digital.nhs.uk/data/cui/uig/medline.pdf), 2.0.0.0 Baseline<br>[ISMP electronic guidelines](https://www.ismp.org/system/files/resources/2019-03/Electronic-Guidelines-2019.pdf), 2019 | MEDi-024<br>13g | Mandatory<br>Do not |  |
| [`medical.brackets`](#medicalbrackets) | No brackets in medication lines | [NHS CUI Medication Line](https://webarchive.nationalarchives.gov.uk/ukgwa/20160921135209mp_/http://systems.digital.nhs.uk/data/cui/uig/medline.pdf), 2.0.0.0 Baseline | MEDi-028 | Mandatory | needs scope |
| [`medical.confusable_symbols`](#medicalconfusable_symbols) | No symbols that can be misread in medication lines | [NHS CUI Medication Line](https://webarchive.nationalarchives.gov.uk/ukgwa/20160921135209mp_/http://systems.digital.nhs.uk/data/cui/uig/medline.pdf), 2.0.0.0 Baseline<br>[ISMP electronic guidelines](https://www.ismp.org/system/files/resources/2019-03/Electronic-Guidelines-2019.pdf), 2019 | MEDi-026<br>13s | Mandatory<br>Do not | needs scope |
| [`medical.tall_man`](#medicaltall_man) | FDA tall man lettering | [FDA tall man list](https://www.fda.gov/drugs/medication-errors-related-cder-regulated-drug-products/fda-name-differentiation-project), content current as of 2026-06-12<br>[ISMP electronic guidelines](https://www.ismp.org/system/files/resources/2019-03/Electronic-Guidelines-2019.pdf), 2019 | list of established drug names<br>5 | voluntary<br>Use |  |
| [`military.character_height`](#militarycharacter_height) | Character height of at least 10 minutes of arc | [MIL-STD-1472H](https://quicksearch.dla.mil/qsDocDetails.aspx?ident_number=36903), Revision H, validated by Notice 1 of 2026-04-10 | 5.17.18.2 | shall / should |  |
| [`military.abbreviation_punctuation`](#militaryabbreviation_punctuation) | No punctuation in abbreviations | [MIL-STD-1472H](https://quicksearch.dla.mil/qsDocDetails.aspx?ident_number=36903), Revision H, validated by Notice 1 of 2026-04-10 | 5.17.14.2.6 | shall |  |
| [`military.numeric_grouping`](#militarynumeric_grouping) | Separators in long numbers | [MIL-STD-1472H](https://quicksearch.dla.mil/qsDocDetails.aspx?ident_number=36903), Revision H, validated by Notice 1 of 2026-04-10 | 5.17.18.10.5 | shall | advisory |
| [`nuclear.character_height`](#nuclearcharacter_height) | Character height of at least 16 minutes of arc | [NUREG-0700 Rev. 4](https://www.nrc.gov/docs/ML2602/ML26022A094.pdf), Revision 4 (ADAMS ML26022A094) | 1.3.1-4 | should |  |
| [`nuclear.mixed_case`](#nuclearmixed_case) | Mixed case for text to be read | [NUREG-0700 Rev. 4](https://www.nrc.gov/docs/ML2602/ML26022A094.pdf), Revision 4 (ADAMS ML26022A094) | 1.3.1-1 | should | advisory |
| [`nuclear.abbreviation_punctuation`](#nuclearabbreviation_punctuation) | No punctuation in abbreviations and acronyms | [NUREG-0700 Rev. 4](https://www.nrc.gov/docs/ML2602/ML26022A094.pdf), Revision 4 (ADAMS ML26022A094) | 1.3.2-4 | should |  |
| [`nuclear.pure_blue`](#nuclearpure_blue) | No pure blue text on a dark background | [NUREG-0700 Rev. 4](https://www.nrc.gov/docs/ML2602/ML26022A094.pdf), Revision 4 (ADAMS ML26022A094) | 1.3.8-6 | should |  |
| [`nuclear.red_green`](#nuclearred_green) | No red text on green and no green text on red | [NUREG-0700 Rev. 4](https://www.nrc.gov/docs/ML2602/ML26022A094.pdf), Revision 4 (ADAMS ML26022A094) | 1.3.8-12 | should |  |
| [`nuclear.line_length`](#nuclearline_length) | At least 50 characters per line of continuous text | [NUREG-0700 Rev. 4](https://www.nrc.gov/docs/ML2602/ML26022A094.pdf), Revision 4 (ADAMS ML26022A094) | 1.2.1-12 | should |  |
| [`space.character_height`](#spacecharacter_height) | Character height of at least 0.25 degrees | [NASA-STD-3001 Vol. 2 Rev. F](https://www.nasa.gov/wp-content/uploads/2025/05/nasa-std-3001-vol-2.pdf), Revision F | Appendix F.5.1 g | must |  |
| [`space.contrast`](#spacecontrast) | Contrast of at least 6:1 between characters and background | [NASA-STD-3001 Vol. 2 Rev. F](https://www.nasa.gov/wp-content/uploads/2025/05/nasa-std-3001-vol-2.pdf), Revision F | Appendix F.5.10 f | must |  |
| [`space.mixed_case`](#spacemixed_case) | Mixed case for text that is not an acronym | [NASA-STD-3001 Vol. 2 Rev. F](https://www.nasa.gov/wp-content/uploads/2025/05/nasa-std-3001-vol-2.pdf), Revision F | Appendix F.5.1 h | must |  |
| [`space.leading_zero`](#spaceleading_zero) | Leading zero for numbers below 1 | [NASA-STD-3001 Vol. 2 Rev. F](https://www.nasa.gov/wp-content/uploads/2025/05/nasa-std-3001-vol-2.pdf), Revision F | Appendix F.5.6 f | must |  |
| [`space.alert_colors`](#spacealert_colors) | Alert colors: red for emergencies and warnings, yellow for cautions, blue for advisories | [NASA-STD-3001 Vol. 2 Rev. F](https://www.nasa.gov/wp-content/uploads/2025/05/nasa-std-3001-vol-2.pdf), Revision F<br>[NASA-STD-3001 Vol. 2 Rev. F](https://www.nasa.gov/wp-content/uploads/2025/05/nasa-std-3001-vol-2.pdf), Revision F<br>[NASA-STD-3001 Vol. 2 Rev. F](https://www.nasa.gov/wp-content/uploads/2025/05/nasa-std-3001-vol-2.pdf), Revision F | Appendix F.6.4 a<br>Appendix F.6.4 b<br>Appendix F.6.4 c | must<br>must<br>must |  |
<!-- rules:end -->

## Rule details

<!-- details:start -->
### Accessibility

#### `accessibility.image_alt`

Images have a text alternative. Reports visible img elements and elements with role img that have no accessible name (aria-labelledby, aria-label, alt, or title). Images with alt="" or role none or presentation are decorative and not checked.

- WCAG 2.2, SC 1.1.1 Non-text Content (Level A): "All non-text content that is presented to the user has a text alternative"
- W3C ACT rules, 23a2a8 (ACT rule): "Image has non-empty accessible name"
- EN 301 549 V4.1.1, 9.1.1.1 (shall): "the web page shall satisfy WCAG 2.2 Success Criterion 1.1.1 Non-text content."

Inputs: dom_structure.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |

Limitations: UIM approximates the accessible name and does not check whether the alternative describes the image.

#### `accessibility.page_title`

The page has a title. Reports pages whose document title is missing or empty.

- WCAG 2.2, SC 2.4.2 Page Titled (Level A): "Web pages have titles that describe topic or purpose."
- W3C ACT rules, 2779a5 (ACT rule): "HTML page has non-empty title"
- EN 301 549 V4.1.1, 9.2.4.2 (shall): "the web page shall satisfy WCAG 2.2 Success Criterion 2.4.2 Page Titled."

Inputs: dom_structure.

Limitations: Whether the title describes the page is not checked.

#### `accessibility.page_lang`

The page declares its language. Reports pages whose html element has no lang attribute or an empty one.

- WCAG 2.2, SC 3.1.1 Language of Page (Level A): "The default human language of each web page can be programmatically determined."
- W3C ACT rules, b5c3f8 (ACT rule): "HTML page has lang attribute"
- EN 301 549 V4.1.1, 9.3.1.1 (shall): "the web page shall satisfy WCAG 2.2 Success Criterion 3.1.1 Language of Page."

Inputs: dom_structure.

Limitations: Whether the language code is valid and correct is not checked.

### Automotive

#### `automotive.video`

No video while driving. Reports visible video elements and embedded players of the configured hosts.

- NHTSA distraction guidelines, V.F.3 (should): "Displaying (or permitting the display of) video including, but not limited to, video-based entertainment and video-based communications"
- Alliance DF-T principles, Principle 4.1, criterion (should): "While the vehicle is in motion, the following should not be visible to the driver"

Inputs: dom_structure, dom_geometry.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |
| `iframe_hosts` | `["youtube.com", "youtube-nocookie.com", "vimeo.com"]` | Hosts of embedded video players (iframe, embed, object). |

Limitations: NHTSA V.F.3 exempts video required by an FMVSS, the rear-view image while reversing, and navigation maps. Exclude them with the 'exclude' selector.

#### `automotive.scrolling_text`

No automatically scrolling text while driving. Reports text inside a marquee element or inside an element with an endlessly repeating CSS or Web Animations animation of its position (transform, left, margin, text-indent).

- NHTSA distraction guidelines, V.F.5 (should): "The display of scrolling (either horizontally or vertically) text that is moving at a pace not controlled by the driver."
- Alliance DF-T principles, Principle 4.1 (should): "automatically-scrolling text) should be disabled while the vehicle is in motion"

Inputs: dom_text, dom_style.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |

Limitations: Captures emulate prefers-reduced-motion: reduce, and pages that stop animations under this preference are not reported. Text that scripts move without animations is not detected.

#### `automotive.images`

No graphical or photographic images while driving. Reports visible images, SVG graphics, and canvases that are at least min_size_px wide and high. Smaller graphics count as symbols and icons.

Advisory: the rule reports candidates for manual review (status `review`).

- NHTSA distraction guidelines, V.F.4 (should): "Displaying (or permitting the display of) non-video graphical or photographic images."

Inputs: dom_structure, dom_geometry.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |
| `min_size_px` | `64.0` | Images narrower or lower than this count as icons or symbols. |

Limitations: NHTSA V.F.4 exempts maps and other driving-related images, standardized symbols and icons, and images that help select an item and disappear when the task ends. UIM cannot tell these cases apart. CSS background images are not checked.

#### `automotive.text_entry`

No manual text entry for messaging or browsing while driving. Reports enabled text fields.

Advisory: the rule reports candidates for manual review (status `review`).

- NHTSA distraction guidelines, V.F.2 (should): "Manual text entry by the driver for the purpose of text-based messaging, other communication, or internet browsing."

Inputs: dom_structure.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |
| `types` | `["text", "search", "email", "url", "password", "textarea", "contenteditable"]` | Field types that accept manual text entry. Telephone and number fields are excluded because digit-based dialing is not manual text entry (NHTSA IV.A.14). |

Limitations: The lock-out covers messaging, communication, and browsing only. UIM cannot tell the purpose of a field, for example a destination search.

### Aviation

#### `aviation.alert_colors`

Alert colors: red for warnings, amber or yellow for cautions. Classifies the hue of the text and background colors of the text inside the configured alert selectors. Warnings need red, cautions amber or yellow, and advisories must not use red or green.

- 14 CFR 25.1322, 25.1322(e)(1) (must): "(i) Red for warning alert indications. (ii) Amber or yellow for caution alert indications. (iii) Any color except red or green for advisory alert indications."
- FAA AC 25-11B, 5.8, Table 5-1 (recommended): "Warnings | Red; Cautions, non-normal sources | Yellow/Amber"

Inputs: dom_style, dom_structure.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |
| `hues` | `{"red": [345.0, 15.0], "amber": [15.0, 45.0], "yellow": [45.0, 70.0], "green": [70.0, 170.0], "cyan": [170.0, 200.0], "blue": [200.0, 260.0], "magenta": [260.0, 345.0]}` | Hue ranges in degrees [start, end) of the color names; ranges may wrap at 360. |
| `min_saturation` | `0.4` | HSV saturation below which a color has no hue name. |
| `min_value` | `0.35` | HSV value below which a color has no hue name. |
| `warning` | none | CSS selector of warning alert indications. |
| `caution` | none | CSS selector of caution alert indications. |
| `advisory` | none | CSS selector of advisory alert indications. |

Limitations: Hue names come from fixed HSV ranges (parameter 'hues'). Only the text and background colors count, not borders or icons. Monochrome displays may use other visual coding (25.1322(e)(2)).

#### `aviation.alert_color_reserved`

Red, amber, and yellow limited to alerts. Reports text outside the configured alert selectors whose text or background color is red, amber, or yellow.

Advisory: the rule reports candidates for manual review (status `review`).

- 14 CFR 25.1322, 25.1322(f) (must): "Use of the colors red, amber, and yellow on the flight deck for functions other than flightcrew alerting must be limited"
- FAA AC 25-11B, Table 5-2, note 1 (should): "Use of the color yellow for functions other than flightcrew alerting should be limited"

Inputs: dom_style, dom_structure.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |
| `hues` | `{"red": [345.0, 15.0], "amber": [15.0, 45.0], "yellow": [45.0, 70.0], "green": [70.0, 170.0], "cyan": [170.0, 200.0], "blue": [200.0, 260.0], "magenta": [260.0, 345.0]}` | Hue ranges in degrees [start, end) of the color names; ranges may wrap at 360. |
| `min_saturation` | `0.4` | HSV saturation below which a color has no hue name. |
| `min_value` | `0.35` | HSV value below which a color has no hue name. |
| `warning` | none | CSS selector of warning alert indications. |
| `caution` | none | CSS selector of caution alert indications. |
| `advisory` | none | CSS selector of advisory alert indications. |

Limitations: The regulation limits these colors without prohibiting them, for example red flight envelope limits (AC 25-11B Table 5-1). Every use is reported for review.

### Maritime

#### `maritime.italic`

No italic text. Reports text runs with the computed font style italic or oblique.

- IMO MSC.191(79), 5.2.2 (should): "presented using a clearly legible non-italic, sans-serif font"

Inputs: dom_style.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |

Limitations: The sans-serif part of 5.2.2 is not checked, because the computed style does not name the font that was used.

#### `maritime.alert_colors`

Red for alarms and yellow for warnings. Classifies the hue of the text and background colors of the text inside the configured selectors. Alarms need red and warnings yellow.

- IMO MSC.191(79), 5.5.2 (should): "the colour red should be used for coding of alarm related information"
- IMO MSC.191(79), 5.7.1 (should): "Important Indications (Warnings) (e.g. low integrity) | Yellow"

Inputs: dom_style, dom_structure.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |
| `hues` | `{"red": [345.0, 15.0], "amber": [15.0, 45.0], "yellow": [45.0, 70.0], "green": [70.0, 170.0], "cyan": [170.0, 200.0], "blue": [200.0, 260.0], "magenta": [260.0, 345.0]}` | Hue ranges in degrees [start, end) of the color names; ranges may wrap at 360. |
| `min_saturation` | `0.4` | HSV saturation below which a color has no hue name. |
| `min_value` | `0.35` | HSV value below which a color has no hue name. |
| `alarm` | none | CSS selector of alarm indications. |
| `warning` | none | CSS selector of warning indications. |

Limitations: Hue names come from fixed HSV ranges (parameter 'hues'). Orange counts as amber and fails the yellow requirement. Only the text and background colors count, not borders or icons.

#### `maritime.night_polarity`

Light text on a dark background at night. Reports text whose relative luminance is lower than that of its background. Runs only if the parameter 'night' is true, for captures of the night color scheme.

- IMO MSC.191(79), 5.3.2 (should): "showing light foreground information on a dark non-reflecting background at night"

Inputs: dom_style.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |
| `night` | `false` | Set to true for captures of the night color scheme; the rule does not apply to day captures. |

Limitations: Text over background images is not checked.

### Medical

#### `medical.trailing_zero`

No trailing zero after a decimal point. Finds decimal numbers that end in zero (5.0, 0.50) and that a unit follows.

- Joint Commission NPG.14.01.01, NPG.14.01.01 EP 4 (prohibited): "Trailing zero (X.0 mg)"
- NHS CUI Medication Line, MEDi-015 (Mandatory): "Do not put a trailing zero after a sub-decimal value"
- ISMP electronic guidelines, 13a (Do not): "Do not use trailing zeros at the end of a dose"
- ISMP error-prone list, p. 6 (Do not): "Do not use trailing zeros for doses expressed in whole numbers"

Inputs: dom_text.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |
| `units` | `["mg", "mcg", "microgram", "micrograms", "nanogram", "nanograms", "g", "kg", "mL", "ml", "L", "unit", "units", "Units", "mmol", "mEq", "%"]` | Units of measure (case-sensitive). |
| `require_unit` | `true` | Check only numbers that a unit follows. |

Limitations: Laboratory values, lesion sizes, and tube sizes may keep a trailing zero to show precision (The Joint Commission, Note 1). Set scope to medication text.

#### `medical.leading_zero`

Leading zero before a decimal point. Finds numbers that start with a decimal point (.5) and that a unit follows.

- Joint Commission NPG.14.01.01, NPG.14.01.01 EP 4 (prohibited): "Lack of leading zero (.X mg)"
- NHS CUI Medication Line, MEDi-016 (Mandatory): "Put a leading zero before a decimal point for values of less than one"
- ISMP electronic guidelines, 13b (Use): "Use leading zeros for doses less than one measurement unit"

Inputs: dom_text.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |
| `units` | `["mg", "mcg", "microgram", "micrograms", "nanogram", "nanograms", "g", "kg", "mL", "ml", "L", "unit", "units", "Units", "mmol", "mEq", "%"]` | Units of measure (case-sensitive). |
| `require_unit` | `true` | Check only numbers that a unit follows. |

#### `medical.error_prone_abbreviation`

No prohibited abbreviations (U, IU, QD, QOD, MS, MSO4, MgSO4). Finds the abbreviation tokens that The Joint Commission prohibits. 'U' and 'u' count only after a number and 'MS' only before a number.

- Joint Commission NPG.14.01.01, NPG.14.01.01 EP 4 (prohibited): "follows its list of prohibited abbreviations, acronyms, symbols, and dose designations"
- ISMP electronic guidelines, 13c (Never): "Never use the abbreviation U"

Inputs: dom_text.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |
| `tokens` | `["U", "u", "IU", "Q.D.", "QD", "q.d.", "qd", "Q.O.D.", "QOD", "q.o.d", "qod", "MS", "MSO4", "MgSO4"]` | Prohibited tokens (case-sensitive). 'U' and 'u' match only after a number, 'MS' only before a number. |

Limitations: IU, QD, and other tokens can have other meanings outside medication text. Set scope to medication text.

#### `medical.dose_unit_spacing`

Space between dose and unit. Finds numbers that a unit follows without a space (10mg, 5mL).

- NHS CUI Medication Line, MEDi-041 (Mandatory): "Separate the dose amount from the dose units with a space"
- ISMP error-prone list, p. 7 (Place): "Place adequate space between the dose and unit of measure"
- ISMP electronic guidelines, 6 (Always): "Always leave a space between the end of the drug name, the dose or strength"

Inputs: dom_text.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |
| `units` | `["mg", "mcg", "microgram", "micrograms", "nanogram", "nanograms", "g", "kg", "mL", "ml", "L", "unit", "units", "Units", "mmol", "mEq"]` | Units of measure (case-sensitive). |

#### `medical.name_dose_spacing`

Space between drug name and dose. Finds words of three or more letters that a dose with a unit follows without a space (propranolol20 mg).

- ISMP error-prone list, p. 6 (Place): "Place adequate space between the drug name, dose, and unit of measure"
- ISMP electronic guidelines, 27 (require): "require a space between the drug name and strength/dose"

Inputs: dom_text.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |
| `units` | `["mg", "mcg", "microgram", "micrograms", "nanogram", "nanograms", "g", "kg", "mL", "ml", "L", "unit", "units", "Units", "mmol", "mEq"]` | Units of measure (case-sensitive). |

Limitations: Product codes with letters and digits before a unit.

#### `medical.thousands_separator`

Comma in numbers of 1,000 and above. Finds numbers with four or more digits in a row that a unit follows (5000 units).

- NHS CUI Medication Line, MEDi-017 (Mandatory): "Use a comma to break up numeric values of one thousand and above"
- ISMP error-prone list, p. 7 (Use): "Use commas for dosing units at or above 1,000"
- ISMP electronic guidelines, 13e (Include): "Include properly spaced commas for dose numbers expressed in thousands or millions"

Inputs: dom_text.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |
| `units` | `["mg", "mcg", "microgram", "micrograms", "nanogram", "nanograms", "g", "kg", "mL", "ml", "L", "unit", "units", "Units", "mmol", "mEq", "%"]` | Units of measure (case-sensitive). |
| `require_unit` | `true` | Check only numbers that a unit follows. |

Limitations: ISMP notes that some countries use commas as decimal marks.

#### `medical.unit_period`

No full stop after a unit abbreviation. Finds unit abbreviations followed by a full stop and then a lowercase letter, digit, or parenthesis (mg. daily). A full stop that ends a sentence is not reported.

- NHS CUI Medication Line, MEDi-024 (Mandatory): "Do not put a full stop after abbreviations for units (for example mg and mL)"
- ISMP electronic guidelines, 13g (Do not): "Do not include a period after dosage unit abbreviations"

Inputs: dom_text.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |
| `units` | `["mg", "mcg", "microgram", "micrograms", "nanogram", "nanograms", "g", "kg", "mL", "ml", "L", "unit", "units", "Units", "mmol", "mEq"]` | Units of measure (case-sensitive). |

#### `medical.brackets`

No brackets in medication lines. Reports medication lines (elements in scope) that contain ( ) [ ] { }.

- NHS CUI Medication Line, MEDi-028 (Mandatory): "Use alternatives such as a dash or a black dot ( ● ) instead of brackets"

Inputs: dom_text, dom_structure.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |

Limitations: ISMP guideline 21 puts a reference drug name in parentheses after the intended product, which this NHS rule reports.

#### `medical.confusable_symbols`

No symbols that can be misread in medication lines. Reports medication lines (elements in scope) that contain @ | < > / \ & or °.

- NHS CUI Medication Line, MEDi-026 (Mandatory): "Do not use symbols that may be confused with numbers or otherwise misinterpreted"
- ISMP electronic guidelines, 13s (Do not): "Do not use > or < signs"

Inputs: dom_text, dom_structure.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |

#### `medical.tall_man`

FDA tall man lettering. Finds the established names of the FDA tall man list that are not written in the recommended form (hydroxyzine instead of hydrOXYzine).

- FDA tall man list, list of established drug names (voluntary): "FDA will request the manufacturer voluntarily revise their labels and labeling to use TML"
- ISMP electronic guidelines, 5 (Use): "Use bolded, UPPeRCASe tall man letters (e.g., vinCRIStine, vinBLAStine)"

Inputs: dom_text.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |

Limitations: The NHS CUI guidance (MEDi-002) displays generic names in lowercase and does not adopt tall man lettering. Do not enable this rule for NHS CUI conformance.

### Military

#### `military.character_height`

Character height of at least 10 minutes of arc. Converts the cap height of each text run to visual angle at the viewing distance and pixel density, and reports runs below min_arcmin.

- MIL-STD-1472H, 5.17.18.2 (shall / should): "shall subtend not less than 2.9 milliradians (10 minutes) of visual angle and should subtend not less than 4.5 milliradians (15 minutes)"

Inputs: dom_text, dom_geometry.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |
| `min_arcmin` | `10.0` | Minimum cap height in minutes of arc (shall: 10; should: 15). |
| `distance_mm` | none | Viewing distance in mm (default: the global viewing conditions). |
| `pixel_density_ppi` | none | Screenshot pixels per inch on the display (default: the global viewing conditions). |

Limitations: The standard measures from the greatest anticipated viewing distance; set distance_mm to it. The cap height is measured from the font metrics of the computed font, or estimated as 0.7 of the font size if the measurement failed.

#### `military.abbreviation_punctuation`

No punctuation in abbreviations. Finds abbreviations written as single letters with full stops (U.S.A., e.g.).

- MIL-STD-1472H, 5.17.14.2.6 (shall): "No punctuation shall be used in abbreviations."

Inputs: dom_text.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |

Limitations: Initials of names (J.R.R.). Abbreviations of longer words with one full stop (Fig., approx.) are not detected.

#### `military.numeric_grouping`

Separators in long numbers. Finds runs of min_digits or more digits without commas, spaces, or slashes.

Advisory: the rule reports candidates for manual review (status `review`).

- MIL-STD-1472H, 5.17.18.10.5 (shall): "long numeric fields shall be punctuated with commas, spaces, or slashes"

Inputs: dom_text.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |
| `min_digits` | `5` | Length of digit runs that need separators. |

Limitations: The requirement applies to numbers without natural organization. Postal codes and other numbers with a fixed format are reported for review.

### Nuclear

#### `nuclear.character_height`

Character height of at least 16 minutes of arc. Converts the cap height of each text run to visual angle at the viewing distance and pixel density, and reports runs below min_arcmin.

- NUREG-0700 Rev. 4, 1.3.1-4 (should): "The height of characters in displayed text or labels should be at least 16 minutes of arc"

Inputs: dom_text, dom_geometry.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |
| `min_arcmin` | `16.0` | Minimum cap height in minutes of arc. |
| `distance_mm` | none | Viewing distance in mm (default: the global viewing conditions). |
| `pixel_density_ppi` | none | Screenshot pixels per inch on the display (default: the global viewing conditions). |

Limitations: Revision 4 also gives a maximum of 22 to 30 minutes of arc, which UIM does not check because the range is ambiguous.

#### `nuclear.mixed_case`

Mixed case for text to be read. Reports text runs of at least min_words words that are displayed in uppercase only.

Advisory: the rule reports candidates for manual review (status `review`).

- NUREG-0700 Rev. 4, 1.3.1-1 (should): "Text to be read (except labels) should be presented using uppercase and lowercase characters."

Inputs: dom_text, dom_style.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |
| `min_words` | `5` | Minimum number of words for text to count as text to be read. |

Limitations: Labels and titles may be uppercase. UIM cannot tell labels from text to be read and uses the number of words instead.

#### `nuclear.abbreviation_punctuation`

No punctuation in abbreviations and acronyms. Finds abbreviations written as single letters with full stops (S.P.D.S.).

- NUREG-0700 Rev. 4, 1.3.2-4 (should): "Abbreviations and acronyms should not include punctuation."

Inputs: dom_text.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |

Limitations: The guideline keeps punctuation where it is needed for clarity.

#### `nuclear.pure_blue`

No pure blue text on a dark background. Reports text whose red and green channels are at most max_red_green and whose blue channel is at least min_blue, on a background with a relative luminance of at most max_background_luminance.

- NUREG-0700 Rev. 4, 1.3.8-6 (should): "Pure blue on a dark background should be avoided for text, thin lines, and high-resolution information."

Inputs: dom_style.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |
| `max_red_green` | `64.0` | Maximum red and green channel. |
| `min_blue` | `160.0` | Minimum blue channel. |
| `max_background_luminance` | `0.1` | WCAG relative luminance up to which a background is dark. |

Limitations: The guideline does not define pure blue or dark; the thresholds are parameters. Text over background images is not checked.

#### `nuclear.red_green`

No red text on green and no green text on red. Classifies the hues of text and background and reports red on green and green on red.

- NUREG-0700 Rev. 4, 1.3.8-12 (should): "Whenever possible, red and green colors should not be used in combination."

Inputs: dom_style.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |
| `hues` | `{"red": [345.0, 15.0], "amber": [15.0, 45.0], "yellow": [45.0, 70.0], "green": [70.0, 170.0], "cyan": [170.0, 200.0], "blue": [200.0, 260.0], "magenta": [260.0, 345.0]}` | Hue ranges in degrees [start, end) of the color names; ranges may wrap at 360. |
| `min_saturation` | `0.4` | HSV saturation below which a color has no hue name. |
| `min_value` | `0.35` | HSV value below which a color has no hue name. |

Limitations: Only text against its own background is checked, not red and green elements side by side.

#### `nuclear.line_length`

At least 50 characters per line of continuous text. Divides the content width of each prose block of at least min_lines lines by the average character width of its font.

- NUREG-0700 Rev. 4, 1.2.1-12 (should): "Continuous text should be displayed in wide columns, containing at least 50 characters per line."

Inputs: dom_text, dom_geometry.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |
| `min_chars` | `50.0` | Minimum characters per line. |
| `min_lines` | `3` | Blocks with fewer lines are not checked. |

Limitations: Prose blocks are p, li, blockquote, dd, and figcaption elements. Lists and captions of three or more lines are checked as continuous text.

### Space

#### `space.character_height`

Character height of at least 0.25 degrees. Converts the cap height of each text run to visual angle at the viewing distance and pixel density, and reports runs below min_arcmin.

- NASA-STD-3001 Vol. 2 Rev. F, Appendix F.5.1 g (must): "Character height must be a minimum of 0.25 deg, with 0.4 deg or greater is preferred."

Inputs: dom_text, dom_geometry.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |
| `min_arcmin` | `15.0` | Minimum cap height in minutes of arc (0.25 deg; 0.4 deg = 24 arcmin is preferred). |
| `distance_mm` | none | Viewing distance in mm (default: the global viewing conditions). |
| `pixel_density_ppi` | none | Screenshot pixels per inch on the display (default: the global viewing conditions). |

#### `space.contrast`

Contrast of at least 6:1 between characters and background. Computes the WCAG 2.2 contrast ratio of the text color and the background color of each text run.

- NASA-STD-3001 Vol. 2 Rev. F, Appendix F.5.10 f (must): "Contrast between characters and background must be 6:1 or greater (10:1 preferred)."

Inputs: dom_style.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |
| `min_ratio` | `6.0` | Minimum contrast ratio (10 preferred). |

Limitations: Text over background images is not checked. The standard cites an online contrast analyzer (webaim.org), which uses the WCAG formula.

#### `space.mixed_case`

Mixed case for text that is not an acronym. Reports text runs of at least min_words words that are displayed in uppercase only.

- NASA-STD-3001 Vol. 2 Rev. F, Appendix F.5.1 h (must): "Non-acronym text must be mixed case (e.g., uppercase and lowercase letters)."

Inputs: dom_text, dom_style.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |
| `min_words` | `3` | Minimum number of words of a text run to check. |

Limitations: Runs that consist of min_words or more acronyms.

#### `space.leading_zero`

Leading zero for numbers below 1. Finds numbers that start with a decimal point (.25).

- NASA-STD-3001 Vol. 2 Rev. F, Appendix F.5.6 f (must): "Numbers that have absolute values less than 1 must be displayed with a leading zero"

Inputs: dom_text.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |

#### `space.alert_colors`

Alert colors: red for emergencies and warnings, yellow for cautions, blue for advisories. Classifies the hue of the text and background colors of the text inside the configured alert selectors and compares it with the color of the alert class.

- NASA-STD-3001 Vol. 2 Rev. F, Appendix F.6.4 a (must): "Emergency (E) and Warning (W) alerts must be associated with red symbology/text."
- NASA-STD-3001 Vol. 2 Rev. F, Appendix F.6.4 b (must): "Caution (C) alerts must be associated with yellow symbology/text."
- NASA-STD-3001 Vol. 2 Rev. F, Appendix F.6.4 c (must): "Advisory (A) alerts must be associated with blue symbology/text."

Inputs: dom_style, dom_structure.

| Parameter | Default | Description |
| --- | --- | --- |
| `scope` | none | CSS selector of the elements to check (default: the whole page). |
| `exclude` | none | CSS selector of elements to skip. |
| `hues` | `{"red": [345.0, 15.0], "amber": [15.0, 45.0], "yellow": [45.0, 70.0], "green": [70.0, 170.0], "cyan": [170.0, 200.0], "blue": [200.0, 260.0], "magenta": [260.0, 345.0]}` | Hue ranges in degrees [start, end) of the color names; ranges may wrap at 360. |
| `min_saturation` | `0.4` | HSV saturation below which a color has no hue name. |
| `min_value` | `0.35` | HSV value below which a color has no hue name. |
| `emergency` | none | CSS selector of emergency alerts. |
| `warning` | none | CSS selector of warning alerts. |
| `caution` | none | CSS selector of caution alerts. |
| `advisory` | none | CSS selector of advisory alerts. |

Limitations: Hue names come from fixed HSV ranges (parameter 'hues'). Amber and orange fail the yellow requirement. Only the text and background colors count, not symbols drawn as images.
<!-- details:end -->

## Excluded requirements

The following requirements of the cited sources have no rule. Paywalled standards are excluded because UIM implements only rules whose text the maintainers can read and cite.

| Source | Clause | Requirement | Reason |
| --- | --- | --- | --- |
| NHS CUI Medication Line | MEDi-001, MEDi-002, MEDi-003, MEDi-013 | Generic names in bold lowercase, brand names in uppercase, generic name first | A check needs a drug dictionary to tell generic from brand names. |
| NHS CUI Medication Line | MEDi-022, MEDi-025 | Do not abbreviate or truncate drug names | A check needs a drug dictionary. |
| ISMP error-prone list | all rows | Full list of error-prone abbreviations, symbols, and dose designations | The ISMP terms allow reproduction only for internal non-commercial use by healthcare providers. UIM ships the tokens of The Joint Commission. Add more with the parameter `tokens` of `medical.error_prone_abbreviation`. |
| The Joint Commission | IM.13.01.01 EP 1 (hospital manual) | Hospital version of the abbreviation requirement | The hospital manual was not available for reading. UIM cites the same list in the manual for community health centers. |
| NHTSA guidelines | V.F.6 | No display of non-driving-related text to be read, such as books, web pages, social media, and messages | The type of content is semantic. The final guidelines replaced the proposed limit of 30 characters with acceptance tests. |
| NHTSA guidelines | V.C, V.D | Downward viewing angle and lateral position of the display | A check needs the vehicle geometry. |
| NHTSA guidelines | V.E | Legibility of displayed text | The clause refers to ISO 15008:2003, which is paywalled. |
| NHTSA guidelines, Alliance DF-T | VI; Principle 2.1 | Glance duration and lane-keeping acceptance tests | A check needs driving studies with participants. |
| NHTSA guidelines | V.M | Distinguish functions for use while driving from other functions | Semantic requirement. |
| FAA AC 25-11B | 5.8.1 | A second coding parameter when color codes information | A check needs to know which colors code information. UIM metric m38 covers the use of color in part. |
| FAA AC 25-11B | chapter 5 | Character size | The advisory circular gives no numeric minimum. |
| MIL-STD-1472H | 5.17.18.10.6 | No leading zeros in numerical data | The scope is ambiguous: times and identifiers use leading zeros. |
| MIL-STD-1472H | 5.17.25.5 | At most 11 nameable colors for categories of information | A check needs to know which colors code categories. |
| MIL-STD-1472H | 5.17.18.7.1, 5.17.18.7.2 | Standard and sans-serif fonts | The computed style does not show which font the browser used. |
| MIL-STD-1472H | 5.17.18.4, 5.17.18.5 | Stroke width and character width | A check needs glyph measurements. |
| MIL-STD-1472H | 5.4.7.11.4 | Capital letters for identification labels, headings, and signal words | The clause belongs to the labeling of equipment, and a check needs to identify labels and headings. |
| NUREG-0700 Rev. 4 | 1.3.1-4 (maximum) | Maximum character height of 22 to 30 minutes of arc | The range is ambiguous next to the preferred 20 to 22 and the maximum of 45 minutes of arc in the same guideline. |
| NUREG-0700 Rev. 4 | 1.3.8-7, 1.3.8-8 | Color differences of at least 40 ΔE units (CIE 1976 L\*u\*v\*) | A check needs the colorimetry of the display. |
| NUREG-0700 Rev. 4 | 1.3.10-12 | Flash rates | A static capture cannot measure flash rates. |
| NUREG-0700 Rev. 4 | 11.3.1.4.1-2 | Display screen contrast ratio including ambient light | A check needs measurements of the display in its environment. |
| NASA-STD-3001 Vol. 2 | Appendix F.5.11 | Flash coding and flash rates | A static capture cannot measure flashing. |
| NASA-STD-3001 Vol. 2 | [V2 10066] | Label character size | The clause gives 12 point or 0.4 deg as alternatives, and labels cannot be identified. |
| NASA-STD-3001 Vol. 2 | Appendix F.5.10 a | Color conveys meaning and is not used for decoration | Semantic requirement. |
| NASA-STD-3001 Vol. 2 | Appendix F.5.1 i | Acronyms as specified in the Operations Nomenclature Plan | The plan is not public. |
| IMO MSC.191(79) | 5.2.2 | Sans-serif font and font size | The computed style does not show which font the browser used, and the clause gives no size. |
| IMO MSC.191(79) | 5.5.4 | Flashing reserved for unacknowledged alarms | A static capture cannot measure flashing. |
| IMO MSC.191(79) | 8.3, 8.4 | Number of colors and screen resolution | Hardware requirements. |
| WCAG 2.2 | other success criteria | Contrast, target size, text size, reflow, use of color | UIM metrics m31 to m38 cover these criteria. |
| ISO 15008 | all | Legibility of in-vehicle displays | Paywalled. |
| ISO 2575:2021 | all | Road vehicle symbols | Paywalled. |
| IEC 62366-1 | all | Usability engineering of medical devices | Paywalled. |
| ANSI/ISA-101.01-2015 | all | Human-machine interfaces for process automation | Paywalled. |
| IEC 60073 | all | Coding principles for indicators | Paywalled. |
| IEC 62288 | all | Presentation of navigation information on ships | Paywalled. |
| SAE J2364 | all | Navigation function accessibility while driving | Paywalled. |

## Sources and licenses

All rules are MIT licensed and allow commercial use, so `--commercial-only` keeps them. UIM bundles one list: the FDA tall man list (`src/uim/standards/data/fda_tall_man.json`), a U.S. government work in the public domain. UIM bundles no text or rows of sources whose terms restrict reproduction, such as the ISMP list and guidelines. Quotes from copyrighted sources have at most 15 words. The license of a source does not change the license of UIM, which implements the checks in its own code.

All sources were read from the publisher's copy on 2026-12-11. Check the publisher for newer versions before you rely on a rule.

<!-- sources:start -->
| Source | Publisher | Version | Date | Terms of the source |
| --- | --- | --- | --- | --- |
| [Medications Management: Medication Line, User Interface Design Guidance](https://webarchive.nationalarchives.gov.uk/ukgwa/20160921135209mp_/http://systems.digital.nhs.uk/data/cui/uig/medline.pdf) | NHS Common User Interface (CUI) programme | 2.0.0.0 Baseline | 2015-06-23 | Copyright 2013 Health and Social Care Information Centre. Archived guidance, prepared for NHS Connecting for Health. UIM quotes short excerpts and bundles no text. |
| [ISMP List of Error-Prone Abbreviations, Symbols, and Dose Designations](https://www.ismp.org/system/files/resources/2024-04/ISMP_ErrorProneAbbreviation_List.pdf) | Institute for Safe Medication Practices (ISMP) | 2024 | 2024 | Copyright ISMP. Reproduction is permitted only to healthcare provider organizations for internal non-commercial use. UIM bundles no text or rows of the list. |
| [ISMP Guidelines for Safe Electronic Communication of Medication Information](https://www.ismp.org/system/files/resources/2019-03/Electronic-Guidelines-2019.pdf) | Institute for Safe Medication Practices (ISMP) | 2019 | 2019 | Copyright ISMP. No reuse grant. UIM bundles no text of the guidelines. |
| [Comprehensive Accreditation Manual for Community Health Centers, NPG.14.01.01 EP 4](https://digitalassets.jointcommission.org/api/public/content/e393663d0d9b432294e93795a652beca?v=db83619d) | The Joint Commission | 2026 Update 2, effective 2027-01-01 | 2027-01-01 | All rights reserved. UIM bundles only the abbreviation tokens that the requirement names. |
| [FDA Name Differentiation Project](https://www.fda.gov/drugs/medication-errors-related-cder-regulated-drug-products/fda-name-differentiation-project) | U.S. Food and Drug Administration (FDA) | content current as of 2026-06-12 | 2026-06-12 | U.S. government work in the public domain. UIM bundles the list. |
| [Visual-Manual NHTSA Driver Distraction Guidelines for In-Vehicle Electronic Devices](https://www.govinfo.gov/content/pkg/FR-2013-04-26/pdf/2013-09883.pdf) | National Highway Traffic Safety Administration (NHTSA) | 78 FR 24818 (FR Doc. 2013-09883) | 2013-04-26 | U.S. government work in the public domain. Voluntary guidelines. |
| [Statement of Principles, Criteria and Verification Procedures on Driver Interactions with Advanced In-Vehicle Information and Communication Systems](https://www.autosinnovate.org/safety/driver-behavior/PDF_DF-T%20with%202006%20-Updates-prot.pdf) | Alliance of Automobile Manufacturers, Driver Focus-Telematics Working Group | including 2006 updated sections | 2006-06-26 | Copyright of the publisher. No reuse grant. UIM bundles no text of it. |
| [14 CFR 25.1322 Flightcrew alerting](https://www.govinfo.gov/content/pkg/CFR-2026-title14-vol1/xml/CFR-2026-title14-vol1-sec25-1322.xml) | U.S. Federal Aviation Administration (Code of Federal Regulations) | Amdt. 25-131, 75 FR 67209; CFR edition of 2026-01-01 | 2010-11-02 | U.S. government work in the public domain. Binding regulation for transport category airplanes. |
| [Advisory Circular 25-11B, Electronic Flight Displays](https://www.faa.gov/documentLibrary/media/Advisory_Circular/AC_25-11B.pdf) | U.S. Federal Aviation Administration (FAA) | 25-11B (active) | 2014-10-07 | U.S. government work in the public domain. Advisory material. |
| [MIL-STD-1472H, Department of Defense Design Criteria Standard: Human Engineering](https://quicksearch.dla.mil/qsDocDetails.aspx?ident_number=36903) | U.S. Department of Defense | Revision H, validated by Notice 1 of 2026-04-10 | 2020-09-15 | Distribution Statement A (approved for public release). U.S. government work. |
| [NUREG-0700, Human-System Interface Design Review Guidelines](https://www.nrc.gov/docs/ML2602/ML26022A094.pdf) | U.S. Nuclear Regulatory Commission (NRC) | Revision 4 (ADAMS ML26022A094) | 2026-01 | U.S. government work. Some sections reprint HFES and ISO material with permission; the cited guidelines are NRC text. |
| [NASA-STD-3001, NASA Spaceflight Human-System Standard, Volume 2: Human Factors, Habitability, and Environmental Health](https://www.nasa.gov/wp-content/uploads/2025/05/nasa-std-3001-vol-2.pdf) | National Aeronautics and Space Administration (NASA) | Revision F | 2026-07-14 | U.S. government work. Appendix F (Display Standard) is binding through [V2 10150]. |
| [Resolution MSC.191(79), Performance Standards for the Presentation of Navigation-Related Information on Shipborne Navigational Displays](https://wwwcdn.imo.org/localresources/en/KnowledgeCentre/IndexofIMOResolutions/MSCResolutions/MSC.191(79).pdf) | International Maritime Organization (IMO) | adopted 2004-12-06, as amended by MSC.466(101) of 2019-06-14 | 2004-12-06 | IMO official document: non-commercial reuse with attribution; commercial reuse needs an IMO licence. UIM quotes short excerpts only and bundles no text. |
| [Web Content Accessibility Guidelines (WCAG) 2.2](https://www.w3.org/TR/2024/REC-WCAG22-20241212/) | World Wide Web Consortium (W3C) | W3C Recommendation | 2024-12-12 | W3C Document License. |
| [Accessibility Conformance Testing (ACT) Rules](https://www.w3.org/WAI/standards-guidelines/act/rules/) | World Wide Web Consortium (W3C), Web Accessibility Initiative | rules as published on 2026-12-11 | 2026-12-11 | W3C Document License. |
| [EN 301 549, Accessibility requirements for ICT products and services](https://www.etsi.org/deliver/etsi_en/301500_301599/301549/04.01.01_60/en_301549v040101p.pdf) | ETSI, CEN, and CENELEC | V4.1.1 | 2026-09 | Copyright ETSI. UIM cites clause numbers only. |
<!-- sources:end -->

## Add rules for other standards

An add-on package registers a module in the entry point group `uim.standards`:

```toml
[project.entry-points."uim.standards"]
rail = "uim_rail.standards"
```

The module defines `RULES`, a sequence of `uim.standards.Rule`, and optionally `SOURCES`, a sequence of `uim.standards.Source`. Rule IDs have the form `<domain>.<name>`. Every citation must name a source of UIM or of the add-on. UIM skips a broken add-on or a duplicate rule ID with a warning.
