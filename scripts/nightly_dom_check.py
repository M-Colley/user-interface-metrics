"""
Crash check of the DOM metrics on live web pages.

Captures every URL of the sites file at desktop and mobile size with the
DOM snapshot, runs all DOM metrics, and writes a JSON summary. The exit
code is 1 if a metric raised an exception. Capture and network failures
are warnings, because live sites change and block crawlers. URLs that
robots.txt does not allow (RFC 9309) or whose robots.txt is unreachable
are skipped and listed as skipped_robots in the summary. A skip is not
a failure.

Usage:
    uv run python scripts/nightly_dom_check.py [--sites FILE] [--out FILE] [--limit N]
"""

import argparse
import json
import sys
import traceback
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_sites(path: Path, limit: int | None) -> list[str]:
    lines = (line.strip() for line in path.read_text(encoding="utf-8").splitlines())
    urls = [line for line in lines if line and not line.startswith("#")]
    return urls[:limit]


def split_by_robots(urls: list[str]) -> tuple[list[str], list[dict]]:
    from uim.capture import robots_status

    allowed, skipped = [], []
    for url in urls:
        status = robots_status(url)
        if status == "allowed":
            allowed.append(url)
        else:
            skipped.append({"url": url, "status": status})
            print(f"SKIPPED {status} by robots.txt: {url}", flush=True)
    return allowed, skipped


def check(urls: list[str], guis: list[str]) -> list[dict]:
    from uim.capture import capture_many
    from uim.exceptions import CaptureError
    from uim.registry import GUIType, list_metrics

    specs = [s for s in list_metrics() if s.dom_required]
    records = []
    for gui in guis:
        gt = GUIType.parse(gui)
        try:
            captures = list(zip(urls, capture_many(urls, gt), strict=True))
        except CaptureError as err:  # the browser did not start
            captures = [(u, err) for u in urls]
        for url, cap in captures:
            record = {"url": url, "gui": gui, "capture_error": None, "metrics": {}}
            records.append(record)
            if isinstance(cap, CaptureError):
                record["capture_error"] = str(cap)
                print(f"WARNING capture failed ({gui}) {url}: {cap}", flush=True)
                continue
            for spec in specs:
                if not spec.supports(gt):
                    continue
                try:
                    values = spec.execute(cap.image, gui_type=gt, gui_dom=cap.dom)
                    n = None if values is None else len(values)
                    ok = n == len(spec.results)
                    record["metrics"][spec.id] = {"status": "ok" if ok else "wrong_count"}
                    if not ok:
                        print(f"WARNING {spec.id} returned {n} values ({gui}) {url}", flush=True)
                except Exception as err:
                    record["metrics"][spec.id] = {
                        "status": "error",
                        "error": f"{type(err).__name__}: {err}",
                        "traceback": traceback.format_exc(),
                    }
                    print(f"ERROR {spec.id} ({gui}) {url}: {type(err).__name__}: {err}", flush=True)
    return records


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sites", type=Path, default=ROOT / "tests" / "data" / "nightly_sites.txt")
    ap.add_argument("--out", type=Path, default=Path("nightly_summary.json"))
    ap.add_argument("--limit", type=int, help="use only the first N sites")
    ap.add_argument("--gui", choices=["desktop", "mobile"], action="append")
    args = ap.parse_args()

    import uim

    urls, skipped = split_by_robots(read_sites(args.sites, args.limit))
    records = check(urls, args.gui or ["desktop", "mobile"])
    metric_errors = [
        {"url": r["url"], "gui": r["gui"], "metric": m, "error": v["error"]}
        for r in records
        for m, v in r["metrics"].items()
        if v["status"] == "error"
    ]
    captured = sum(r["capture_error"] is None for r in records)
    summary = {
        "date": datetime.now(UTC).isoformat(timespec="seconds"),
        "uim_version": uim.__version__,
        "python": sys.version.split()[0],
        "skipped_robots": skipped,
        "captures": len(records),
        "captured": captured,
        "capture_failures": len(records) - captured,
        "metric_errors": metric_errors,
        "records": records,
    }
    args.out.write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n", "utf-8")
    print(
        f"{captured}/{len(records)} captured, {len(skipped)} skipped by robots.txt, "
        f"{len(metric_errors)} metric errors -> {args.out}"
    )
    return 1 if metric_errors else 0


if __name__ == "__main__":
    sys.exit(main())
