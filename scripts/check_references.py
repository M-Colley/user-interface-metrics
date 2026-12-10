"""
Verify the references of all metrics against their DOI records and export BibTeX.

For every reference with a DOI, the script retrieves the BibTeX record from
doi.org, checks that the title in metadata.json matches the record, and writes
all records to docs/references.bib. References without a DOI are listed for
manual checking. Needs network access.

    python scripts/check_references.py
"""

import difflib
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BIB = ROOT / "docs" / "references.bib"
USER_AGENT = "uim-reference-check/1.0"


def fetch_bibtex(doi: str) -> str:
    request = urllib.request.Request(
        f"https://doi.org/{doi}",
        headers={"Accept": "application/x-bibtex; charset=utf-8", "User-Agent": USER_AGENT},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8").strip()


def normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", re.sub(r"[{}\\]", "", text.lower())).strip()


def main() -> int:
    records, problems, without_doi = {}, [], []
    for path in sorted((ROOT / "src" / "uim" / "metrics").glob("m*/metadata.json")):
        meta = json.loads(path.read_text(encoding="utf-8"))
        for ref in meta["references"]:
            doi = ref.get("doi")
            if not doi:
                without_doi.append(f"{meta['id']}: {ref['citation']}")
                continue
            if doi not in records:
                try:
                    records[doi] = fetch_bibtex(doi)
                except urllib.error.URLError as err:
                    problems.append(f"{meta['id']}: DOI {doi} does not resolve ({err})")
                    continue
            # Brace-aware: a record may be on one line, and a title may hold {braced} words
            match = re.search(r"\btitle\s*=\s*\{((?:[^{}]|\{[^{}]*\})*)\}", records[doi])
            title = normalize(match.group(1)) if match else ""
            similarity = max(
                (
                    difflib.SequenceMatcher(None, title, normalize(part)).ratio()
                    for part in re.split(r"\.\s", ref["citation"])
                ),
                default=0.0,
            )
            # Titles with inner periods or a trailing "?" are split by the heuristic above
            compact = title.replace(" ", "")
            contained = len(compact) >= 10 and compact in normalize(ref["citation"]).replace(
                " ", ""
            )
            if similarity < 0.85 and not contained:
                problems.append(
                    f"{meta['id']}: title mismatch for DOI {doi}: record title '{title}'"
                )
    BIB.write_text("\n\n".join(records.values()) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(records)} records written to {BIB.relative_to(ROOT)}")
    for line in without_doi:
        print("no DOI:", line)
    for line in problems:
        print("PROBLEM:", line)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
