"""
Sources of the built-in rules. Each entry records the version that was read.

All sources were read from the publisher's own copy on 2026-12-11. The terms
field states whether the text of the source may be reproduced. UIM bundles no
text or list data from sources whose terms do not allow redistribution.
"""

from uim.standards.model import Source

SOURCES: tuple[Source, ...] = (
    Source(
        id="nhs-cui-medication-line",
        short="NHS CUI Medication Line",
        title="Medications Management: Medication Line, User Interface Design Guidance",
        publisher="NHS Common User Interface (CUI) programme",
        version="2.0.0.0 Baseline",
        date="2015-06-23",
        url="https://webarchive.nationalarchives.gov.uk/ukgwa/20160921135209mp_/"
        "http://systems.digital.nhs.uk/data/cui/uig/medline.pdf",
        terms="Copyright 2013 Health and Social Care Information Centre. Archived guidance, "
        "prepared for NHS Connecting for Health. UIM quotes short excerpts and bundles no text.",
    ),
    Source(
        id="ismp-error-prone-list",
        short="ISMP error-prone list",
        title="ISMP List of Error-Prone Abbreviations, Symbols, and Dose Designations",
        publisher="Institute for Safe Medication Practices (ISMP)",
        version="2024",
        date="2024",
        url="https://www.ismp.org/system/files/resources/2024-04/"
        "ISMP_ErrorProneAbbreviation_List.pdf",
        terms="Copyright ISMP. Reproduction is permitted only to healthcare provider "
        "organizations for internal non-commercial use. UIM bundles no text or rows of the list.",
    ),
    Source(
        id="ismp-electronic-guidelines",
        short="ISMP electronic guidelines",
        title="ISMP Guidelines for Safe Electronic Communication of Medication Information",
        publisher="Institute for Safe Medication Practices (ISMP)",
        version="2019",
        date="2019",
        url="https://www.ismp.org/system/files/resources/2019-03/Electronic-Guidelines-2019.pdf",
        terms="Copyright ISMP. No reuse grant. UIM bundles no text of the guidelines.",
    ),
    Source(
        id="jc-prohibited-abbreviations",
        short="Joint Commission NPG.14.01.01",
        title="Comprehensive Accreditation Manual for Community Health Centers, NPG.14.01.01 EP 4",
        publisher="The Joint Commission",
        version="2026 Update 2, effective 2027-01-01",
        date="2027-01-01",
        url="https://digitalassets.jointcommission.org/api/public/content/"
        "e393663d0d9b432294e93795a652beca?v=db83619d",
        terms="All rights reserved. UIM bundles only the abbreviation tokens that the "
        "requirement names.",
    ),
    Source(
        id="fda-tall-man",
        short="FDA tall man list",
        title="FDA Name Differentiation Project",
        publisher="U.S. Food and Drug Administration (FDA)",
        version="content current as of 2026-06-12",
        date="2026-06-12",
        url="https://www.fda.gov/drugs/medication-errors-related-cder-regulated-drug-products/"
        "fda-name-differentiation-project",
        terms="U.S. government work in the public domain. UIM bundles the list.",
    ),
    Source(
        id="nhtsa-visual-manual",
        short="NHTSA distraction guidelines",
        title="Visual-Manual NHTSA Driver Distraction Guidelines for In-Vehicle Electronic Devices",
        publisher="National Highway Traffic Safety Administration (NHTSA)",
        version="78 FR 24818 (FR Doc. 2013-09883)",
        date="2013-04-26",
        url="https://www.govinfo.gov/content/pkg/FR-2013-04-26/pdf/2013-09883.pdf",
        terms="U.S. government work in the public domain. Voluntary guidelines.",
    ),
    Source(
        id="aam-dft",
        short="Alliance DF-T principles",
        title="Statement of Principles, Criteria and Verification Procedures on Driver "
        "Interactions with Advanced In-Vehicle Information and Communication Systems",
        publisher="Alliance of Automobile Manufacturers, Driver Focus-Telematics Working Group",
        version="including 2006 updated sections",
        date="2006-06-26",
        url="https://www.autosinnovate.org/safety/driver-behavior/"
        "PDF_DF-T%20with%202006%20-Updates-prot.pdf",
        terms="Copyright of the publisher. No reuse grant. UIM bundles no text of it.",
    ),
    Source(
        id="cfr-14-25-1322",
        short="14 CFR 25.1322",
        title="14 CFR 25.1322 Flightcrew alerting",
        publisher="U.S. Federal Aviation Administration (Code of Federal Regulations)",
        version="Amdt. 25-131, 75 FR 67209; CFR edition of 2026-01-01",
        date="2010-11-02",
        url="https://www.govinfo.gov/content/pkg/CFR-2026-title14-vol1/xml/"
        "CFR-2026-title14-vol1-sec25-1322.xml",
        terms="U.S. government work in the public domain. Binding regulation for transport "
        "category airplanes.",
    ),
    Source(
        id="faa-ac-25-11b",
        short="FAA AC 25-11B",
        title="Advisory Circular 25-11B, Electronic Flight Displays",
        publisher="U.S. Federal Aviation Administration (FAA)",
        version="25-11B (active)",
        date="2014-10-07",
        url="https://www.faa.gov/documentLibrary/media/Advisory_Circular/AC_25-11B.pdf",
        terms="U.S. government work in the public domain. Advisory material.",
    ),
    Source(
        id="mil-std-1472h",
        short="MIL-STD-1472H",
        title="MIL-STD-1472H, Department of Defense Design Criteria Standard: Human Engineering",
        publisher="U.S. Department of Defense",
        version="Revision H, validated by Notice 1 of 2026-04-10",
        date="2020-09-15",
        url="https://quicksearch.dla.mil/qsDocDetails.aspx?ident_number=36903",
        terms="Distribution Statement A (approved for public release). U.S. government work.",
    ),
    Source(
        id="nureg-0700",
        short="NUREG-0700 Rev. 4",
        title="NUREG-0700, Human-System Interface Design Review Guidelines",
        publisher="U.S. Nuclear Regulatory Commission (NRC)",
        version="Revision 4 (ADAMS ML26022A094)",
        date="2026-01",
        url="https://www.nrc.gov/docs/ML2602/ML26022A094.pdf",
        terms="U.S. government work. Some sections reprint HFES and ISO material with "
        "permission; the cited guidelines are NRC text.",
    ),
    Source(
        id="nasa-std-3001-vol2",
        short="NASA-STD-3001 Vol. 2 Rev. F",
        title="NASA-STD-3001, NASA Spaceflight Human-System Standard, Volume 2: Human Factors, "
        "Habitability, and Environmental Health",
        publisher="National Aeronautics and Space Administration (NASA)",
        version="Revision F",
        date="2026-07-14",
        url="https://www.nasa.gov/wp-content/uploads/2025/05/nasa-std-3001-vol-2.pdf",
        terms="U.S. government work. Appendix F (Display Standard) is binding through [V2 10150].",
    ),
    Source(
        id="imo-msc-191-79",
        short="IMO MSC.191(79)",
        title="Resolution MSC.191(79), Performance Standards for the Presentation of "
        "Navigation-Related Information on Shipborne Navigational Displays",
        publisher="International Maritime Organization (IMO)",
        version="adopted 2004-12-06, as amended by MSC.466(101) of 2019-06-14",
        date="2004-12-06",
        url="https://wwwcdn.imo.org/localresources/en/KnowledgeCentre/IndexofIMOResolutions/"
        "MSCResolutions/MSC.191(79).pdf",
        terms="IMO official document: non-commercial reuse with attribution; commercial reuse "
        "needs an IMO licence. UIM quotes short excerpts only and bundles no text.",
    ),
    Source(
        id="wcag-22",
        short="WCAG 2.2",
        title="Web Content Accessibility Guidelines (WCAG) 2.2",
        publisher="World Wide Web Consortium (W3C)",
        version="W3C Recommendation",
        date="2024-12-12",
        url="https://www.w3.org/TR/2024/REC-WCAG22-20241212/",
        terms="W3C Document License.",
    ),
    Source(
        id="w3c-act-rules",
        short="W3C ACT rules",
        title="Accessibility Conformance Testing (ACT) Rules",
        publisher="World Wide Web Consortium (W3C), Web Accessibility Initiative",
        version="rules as published on 2026-12-11",
        date="2026-12-11",
        url="https://www.w3.org/WAI/standards-guidelines/act/rules/",
        terms="W3C Document License.",
    ),
    Source(
        id="en-301-549",
        short="EN 301 549 V4.1.1",
        title="EN 301 549, Accessibility requirements for ICT products and services",
        publisher="ETSI, CEN, and CENELEC",
        version="V4.1.1",
        date="2026-09",
        url="https://www.etsi.org/deliver/etsi_en/301500_301599/301549/04.01.01_60/"
        "en_301549v040101p.pdf",
        terms="Copyright ETSI. UIM cites clause numbers only.",
    ),
)
