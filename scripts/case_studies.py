"""
Capture and evaluate websites for the case studies.

For every URL and GUI type, the script captures the first viewport, a full-page
screenshot, and the DOM snapshot, stores them, and evaluates all applicable
metrics on the stored files. Captures are reused on later runs, so the
evaluation is reproducible; pass --recapture to capture again.

    python scripts/case_studies.py https://www.gov.uk https://en.wikipedia.org/wiki/Main_Page \
        https://www.openstreetmap.org -o case-studies
    python scripts/case_studies.py --sites case-studies/sites.json -o case-studies

A sites file lists, for each site, the URL and optionally further pages of
the site. The script then also captures the pages (desktop) and compares them
with the cross-screen consistency checks of uim.consistency.

Output per site and GUI type (case-studies/<site>/<gui_type>/):
    screenshot.png, full_page.png, dom.json, capture.json, report.json, images/
Output per site with pages (case-studies/<site>/pages/):
    <page>_dom.json, <page>.png, and consistency.json in case-studies/<site>/
Summary (case-studies/):
    results.csv      one row per site, GUI type, and result
    consistency.csv  one row per site and consistency check
    summary.md       one table per metric and one for the consistency checks
"""

import argparse
import json
from pathlib import Path

import pandas as pd

import uim
from uim.capture import capture
from uim.capture import url_slug as slug
from uim.common import image_utils
from uim.consistency import compare

GUI_TYPES = ("desktop", "mobile")


def write_json(path: Path, data: object, indent: int | None = None) -> None:
    """Write JSON with LF line endings and a final newline, as the pre-commit hooks expect."""
    path.write_text(json.dumps(data, indent=indent) + "\n", encoding="utf-8", newline="\n")


def capture_site(url: str, folder: Path, gui_type: str, channel: str | None) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    result = capture(url, gui_type, full_page=True, collect_dom=True, browser_channel=channel)
    image_utils.write_image(result.image, folder / "screenshot.png")
    image_utils.write_image(result.full_page_image, folder / "full_page.png")
    write_json(folder / "dom.json", result.dom)
    meta = {
        "url": result.url,
        "final_url": result.final_url,
        "gui_type": gui_type,
        "captured_at": result.captured_at,
        "user_agent": result.user_agent,
        "status": result.status,
        "title": result.title,
        "uim_version": uim.__version__,
    }
    write_json(folder / "capture.json", meta, indent=2)


def compare_pages(url: str, pages: list[str], folder: Path, recapture: bool, channel) -> list[dict]:
    """Capture the pages of a site (desktop) and run the cross-screen consistency checks."""
    page_dir = folder / "pages"
    page_dir.mkdir(parents=True, exist_ok=True)
    doms, names = [], []
    for page in pages:
        name = slug(page)
        dom_file = page_dir / f"{name}_dom.json"
        if recapture or not dom_file.is_file():
            print(f"capture {page} (desktop, consistency)")
            result = capture(page, "desktop", collect_dom=True, browser_channel=channel)
            image_utils.write_image(result.image, page_dir / f"{name}.png")
            write_json(dom_file, result.dom)
        doms.append(json.loads(dom_file.read_text(encoding="utf-8")))
        names.append(name)
    report = compare(doms, names)
    write_json(folder / "consistency.json", report.to_dict(), indent=2)
    return [
        {
            "site": slug(url),
            "check": c.id,
            "name": c.name,
            "value": c.value,
            "judgment": c.judgment,
            "details": c.details,
        }
        for c in report.checks
    ]


def evaluate_site(folder: Path, gui_type: str, metrics: list[str] | None) -> list[dict]:
    dom = json.loads((folder / "dom.json").read_text(encoding="utf-8"))
    report = uim.evaluate(folder / "screenshot.png", dom=dom, gui_type=gui_type, metrics=metrics)
    write_json(folder / "report.json", report.to_dict(), indent=2)
    report.save_images(folder / "images")
    rows = []
    for mr in report.metrics.values():
        for r in mr.results:
            if r.is_image:
                continue
            rows.append(
                {
                    "metric": mr.metric_id,
                    "metric_name": mr.name,
                    "result": r.id,
                    "name": r.name,
                    "value": r.value,
                    "percentile": r.percentile,
                    "judgment": r.judgment,
                    "label": r.label,
                    "error": mr.error,
                    "execution_time": mr.execution_time,
                }
            )
        if mr.error and not mr.results:
            rows.append({"metric": mr.metric_id, "metric_name": mr.name, "error": mr.error})
    return rows


def markdown_table(table: pd.DataFrame) -> list[str]:
    def fmt(v: object) -> str:
        if isinstance(v, float):
            return f"{v:,.0f}" if abs(v) >= 1e4 else f"{v:.4g}"
        return str(v)

    header = ["Result", "Name", *(f"{site} ({gui})" for site, gui in table.columns)]
    lines = ["| " + " | ".join(header) + " |", "|" + " --- |" * len(header)]
    for (result, name), values in table.iterrows():
        lines.append("| " + " | ".join([result, name, *(fmt(v) for v in values)]) + " |")
    return lines


def write_summary(df: pd.DataFrame, checks: pd.DataFrame, out: Path) -> None:
    df.to_csv(out / "results.csv", index=False, lineterminator="\n")
    lines = ["# Case study results", "", "Generated by `scripts/case_studies.py`.", ""]
    for metric, group in df.dropna(subset=["result"]).groupby("metric", sort=False):
        lines += [f"## {metric} {group['metric_name'].iloc[0]}", ""]
        table = group.pivot_table(
            index=["result", "name"], columns=["site", "gui_type"], values="value", aggfunc="first"
        )
        lines += [*markdown_table(table), ""]
    if not checks.empty:
        checks.to_csv(out / "consistency.csv", index=False, lineterminator="\n")
        lines += ["## Consistency across pages", ""]
        for site, group in checks.groupby("site", sort=False):
            lines += [
                f"### {site}",
                "",
                "| Check | Value | Judgment | Details |",
                "| --- | --- | --- | --- |",
            ]
            for row in group.itertuples():
                details = str(row.details or "").replace("|", "/")
                value = "" if pd.isna(row.value) else row.value
                judgment = row.judgment if isinstance(row.judgment, str) else ""
                lines.append(f"| {row.name} | {value} | {judgment} | {details} |")
            lines.append("")
    (out / "summary.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("urls", nargs="*")
    parser.add_argument("--sites", type=Path, help="JSON list of {url, pages} objects")
    parser.add_argument("-o", "--output", type=Path, default=Path("case-studies"))
    parser.add_argument("-m", "--metrics", help="Comma-separated metric IDs (default: all)")
    parser.add_argument("--recapture", action="store_true", help="Capture again")
    parser.add_argument("--browser-channel", help="Playwright channel, for example chrome")
    args = parser.parse_args()
    metrics = args.metrics.split(",") if args.metrics else None

    sites = [{"url": u, "pages": []} for u in args.urls]
    if args.sites:
        sites += json.loads(args.sites.read_text(encoding="utf-8"))
    if not sites:
        parser.error("give URLs or --sites")

    rows, checks = [], []
    for site in sites:
        url = site["url"]
        if len(site.get("pages") or []) >= 2:
            folder = args.output / slug(url)
            checks += compare_pages(
                url, site["pages"], folder, args.recapture, args.browser_channel
            )
        for gui_type in GUI_TYPES:
            folder = args.output / slug(url) / gui_type
            if args.recapture or not (folder / "dom.json").is_file():
                print(f"capture {url} ({gui_type})")
                capture_site(url, folder, gui_type, args.browser_channel)
            print(f"evaluate {url} ({gui_type})")
            for row in evaluate_site(folder, gui_type, metrics):
                rows.append({"site": slug(url), "url": url, "gui_type": gui_type, **row})
    write_summary(pd.DataFrame(rows), pd.DataFrame(checks), args.output)
    print(f"results in {args.output}")


if __name__ == "__main__":
    main()
