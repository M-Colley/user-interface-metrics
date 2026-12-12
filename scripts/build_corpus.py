"""
Build a reference corpus of web pages sampled from the Tranco list.

The corpus gives reference distributions (percentiles) for desktop and mobile
GUIs, including the DOM metrics. Every step can be rerun and continues where
it stopped:

    python scripts/build_corpus.py select   ROOT --date 2026-12-10
    python scripts/build_corpus.py capture  ROOT --jobs 4 [--retry]
    python scripts/build_corpus.py robots   ROOT
    python scripts/build_corpus.py evaluate ROOT --jobs 6
    python scripts/build_corpus.py build    ROOT --name tranco-2026-12

select    downloads the Tranco list of the date (top 100,000 domains) and draws
          a random sample of domains per rank band.
capture   checks robots.txt and captures https://<domain>/ at the desktop and
          mobile viewports with the DOM snapshot. --retry captures again the
          pages that failed, did not finish loading, or showed no content,
          and fetches unreachable robots.txt files again.
robots    checks robots.txt of all sampled domains again and deletes the
          captures of domains that it now disallows. A domain whose
          robots.txt is unreachable keeps its earlier status. The changes
          are listed in ROOT/robots-changes.csv.
evaluate  runs all metrics on the captures (uim batch reads the DOM snapshots).
          ROOT/commits.txt lists the git commits that computed values.
build     excludes pages disallowed by robots.txt, failed captures, pages
          that did not finish loading, HTTP errors, bot-protection challenges,
          parked domains, pages without content, blank pages and duplicate
          final URLs. It writes results.csv,
          quantiles.csv and provenance.json per viewport to
          src/uim/data/reference/<name>-<viewport>/ and the reason for every
          exclusion to ROOT/exclusions-<viewport>.csv.

robots.txt is read as RFC 9309 specifies (uim.capture.robots_status). ROOT holds the screenshots and DOM
snapshots. Keep it outside the repository, because the captures of third-party
sites are not redistributed. The reference data contain the numeric metric
values, domains, rank bands, final URLs without query and fragment, and capture
dates. Text results quote the pages and are left out. The data also leave out the exact
ranks, because Tranco averages rankings that include Cloudflare Radar data
under CC BY-NC 4.0. The list ID and the seed in provenance.json reproduce
the sample and its ranks.

Tranco: Le Pochat et al., "Tranco: A Research-Oriented Top Sites Ranking
Hardened Against Manipulation", NDSS 2019, https://tranco-list.eu.
"""

import argparse
import datetime as dt
import functools
import io
import json
import re
import subprocess
import urllib.parse
import urllib.request
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

from uim.common.constants import EVALUATOR_EXCLUDE_FILENAME, GUIType
from uim.common.constants import VIEWPORTS as SIZES
from uim.environment import environment

REFERENCE_DIR = Path(__file__).resolve().parents[1] / "src" / "uim" / "data" / "reference"
TRANCO_LIST = "https://tranco-list.eu/api/lists/date/{date}"
TRANCO_DOWNLOAD = "https://tranco-list.eu/download/{list_id}/{size}"
BANDS = ((1, 1_000), (1_001, 10_000), (10_001, 100_000))
VIEWPORTS = ("desktop", "mobile")
CLIENT = "uim-corpus-builder"  # User-Agent of the list and robots.txt requests
CHUNK = 10  # pages per browser start in the capture step


def _now() -> str:
    return dt.datetime.now(dt.UTC).isoformat(timespec="seconds")


def _commit() -> str | None:
    """Git commit of the repository, with the suffix -dirty if tracked files changed."""

    def git(*args: str) -> str:
        out = subprocess.run(
            ["git", *args],
            cwd=Path(__file__).resolve().parent,
            capture_output=True,
            text=True,
            check=True,
        )
        return out.stdout.strip()

    try:
        head = git("rev-parse", "HEAD")
        dirty = git("status", "--porcelain", "--untracked-files=no")
    except (OSError, subprocess.CalledProcessError):
        return None
    return f"{head}-dirty" if dirty else head


def _fetch(url: str, timeout: float = 60) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": CLIENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def _slug(rank: int, domain: str) -> str:
    # The rank prefix sorts the files and avoids reserved Windows names such as con.com
    return f"{rank:06d}_{domain}"


def select(root: Path, date: str, per_band: int, seed: int) -> None:
    """Sample ``per_band`` domains from each rank band of the Tranco list of ``date``."""
    meta = json.loads(_fetch(TRANCO_LIST.format(date=date)))
    list_id = meta["list_id"]
    size = BANDS[-1][1]
    data = _fetch(TRANCO_DOWNLOAD.format(list_id=list_id, size=size))
    ranks = pd.read_csv(io.BytesIO(data), names=["rank", "domain"])
    rng = np.random.default_rng(seed)
    parts = []
    for low, high in BANDS:
        band = ranks[ranks["rank"].between(low, high)]
        rows = np.sort(rng.choice(len(band), size=min(per_band, len(band)), replace=False))
        parts.append(band.iloc[rows].assign(band=f"{low}-{high}"))
    root.mkdir(parents=True, exist_ok=True)
    pd.concat(parts).to_csv(root / "sites.csv", index=False, lineterminator="\n")
    selection = {
        "tranco_list_id": list_id,
        "tranco_date": date,
        "tranco_url": f"https://tranco-list.eu/list/{list_id}",
        "tranco_configuration": meta.get("configuration"),
        "bands": [list(b) for b in BANDS],
        "per_band": per_band,
        "seed": seed,
        "selected_at": _now(),
    }
    (root / "selection.json").write_text(json.dumps(selection, indent=2) + "\n", "utf-8")
    print(f"Selected {sum(len(p) for p in parts)} domains from Tranco list {list_id}")


def _robots_status(domain: str, timeout: float = 15) -> str:
    """robots.txt status of the home page of ``domain``, see uim.capture.robots_status."""
    from uim.capture import robots_status

    return robots_status(f"https://{domain}/", timeout=timeout)


def _robots(root: Path, domains: list[str], recheck: bool = False) -> dict[str, str]:
    path = root / "robots.csv"
    done = pd.read_csv(path) if path.is_file() else pd.DataFrame(columns=["domain", "robots"])
    status = dict(zip(done["domain"], done["robots"], strict=True))
    todo = [d for d in domains if d not in status or (recheck and status[d] == "unreachable")]
    with ThreadPoolExecutor(16) as pool:
        check = functools.partial(_robots_status, timeout=30 if recheck else 15)
        status.update(zip(todo, pool.map(check, todo), strict=True))
    table = pd.DataFrame({"domain": list(status), "robots": list(status.values())})
    table.to_csv(path, index=False, lineterminator="\n")
    return status


def recheck_robots(root: Path) -> None:
    """Check robots.txt of all sampled domains again, see the module docstring."""
    path = root / "robots.csv"
    before = dict(pd.read_csv(path).itertuples(index=False, name=None))
    with ThreadPoolExecutor(16) as pool:
        now = dict(zip(before, pool.map(_robots_status, before), strict=True))
    after = {d: before[d] if s == "unreachable" else s for d, s in now.items()}
    changes = pd.DataFrame(
        [(d, before[d], s) for d, s in after.items() if s != before[d]],
        columns=["domain", "before", "after"],
    )
    changes.to_csv(root / "robots-changes.csv", index=False, lineterminator="\n")
    pd.DataFrame({"domain": list(after), "robots": list(after.values())}).to_csv(
        path, index=False, lineterminator="\n"
    )
    sites = pd.read_csv(root / "sites.csv")
    lost = sites[sites["domain"].isin(changes.loc[changes["after"] == "disallowed", "domain"])]
    for viewport in VIEWPORTS:
        for suffix in (".png", ".json", "_dom.json"):
            for f in _files(lost, root / viewport, suffix):
                f.unlink(missing_ok=True)
    print(changes.groupby(["before", "after"]).size().to_string() if len(changes) else "no changes")


def _capture_chunk(root: str, viewport: str, sites: list[tuple[int, str]]) -> int:
    from uim.capture import capture_many
    from uim.common import image_utils
    from uim.exceptions import CaptureError

    out = Path(root) / viewport
    urls = [f"https://{domain}/" for _, domain in sites]
    results = capture_many(urls, viewport, collect_dom=True, allow_private=False)
    for (rank, domain), result in zip(sites, results, strict=True):
        stem = _slug(rank, domain)
        record: dict[str, object] = {"domain": domain, "viewport": viewport}
        if isinstance(result, CaptureError):
            record.update(error=str(result), captured_at=_now())
            for stale in (out / f"{stem}.png", out / f"{stem}_dom.json"):
                stale.unlink(missing_ok=True)  # from an earlier attempt
        else:
            image_utils.write_image(result.image, out / f"{stem}.png")
            (out / f"{stem}_dom.json").write_text(json.dumps(result.dom), "utf-8")
            record.update(
                url=result.url,
                final_url=result.final_url,
                status=result.status,
                captured_at=result.captured_at,
                user_agent=result.user_agent,
            )
        (out / f"{stem}.json").write_text(json.dumps(record, indent=1) + "\n", "utf-8")
    return len(sites)


def _done(record: Path, retry: bool) -> bool:
    if not record.exists():
        return False
    if not retry:
        return True
    data = json.loads(record.read_text("utf-8"))
    if "error" in data or data.get("status") is None:
        return False
    dom_file = record.with_name(record.stem + "_dom.json")
    return data["status"] >= 400 or _content(dom_file) != "no_content"


def capture(root: Path, jobs: int, retry: bool = False) -> None:
    """
    Capture every sampled domain that robots.txt allows, at both viewports.

    With ``retry``, failed captures, pages whose load event timed out, and
    pages without content (see ``_content``) are captured again, and robots.txt
    files that were unreachable are fetched again.
    """
    sites = pd.read_csv(root / "sites.csv")
    robots = _robots(root, list(sites["domain"]), recheck=retry)
    chunks = []
    for viewport in VIEWPORTS:
        (root / viewport).mkdir(exist_ok=True)
        todo = [
            (int(rank), domain)
            for rank, domain in zip(sites["rank"], sites["domain"], strict=True)
            if robots[domain] == "allowed"
            and not _done(root / viewport / f"{_slug(rank, domain)}.json", retry)
        ]
        chunks += [(viewport, todo[i : i + CHUNK]) for i in range(0, len(todo), CHUNK)]
    print(f"{sum(len(c) for _, c in chunks)} captures to do in {len(chunks)} chunks", flush=True)
    done = 0
    with ProcessPoolExecutor(jobs) as pool:
        futures = {pool.submit(_capture_chunk, str(root), v, c): (v, c) for v, c in chunks}
        for future in as_completed(futures):
            viewport, chunk = futures[future]
            try:
                done += future.result()
            except Exception as err:  # a crashed browser loses its chunk; a rerun retries it
                print(f"Chunk failed ({viewport}, {chunk[0][1]} ...): {err!r}", flush=True)
            print(f"{done} captures written, {_now()}", flush=True)


def evaluate(root: Path, jobs: int) -> None:
    """
    Evaluate all applicable metrics on the captures of both viewports.

    Captures that the exclusion rules remove are listed in exclude.txt of the
    viewport folder, so they are not evaluated.
    """
    from uim.evaluation import evaluate_directory

    # Every commit that computes values is listed, because evaluate resumes.
    commits = root / "commits.txt"
    seen = commits.read_text("utf-8").split() if commits.exists() else []
    commit = _commit()
    if commit and commit not in seen:
        with commits.open("a", encoding="utf-8", newline="\n") as f:
            f.write(f"{commit}\n")
    for viewport in VIEWPORTS:
        folder = root / viewport
        _, _, excluded = _exclude(_table(root, viewport), folder, evaluated=None)
        names = [f.name for f in _files(excluded, folder, ".png") if f.exists()]
        (folder / EVALUATOR_EXCLUDE_FILENAME).write_text(
            "".join(f"{n}\n" for n in names), "utf-8", newline="\n"
        )
        evaluate_directory(
            folder,
            root / f"evaluation-{viewport}",
            gui_type=viewport,
            jobs=jobs,
            progress=lambda i, n, name: print(f"[{i}/{n}] {name}", flush=True),
        )


def _final_key(url: object) -> str | None:
    if not isinstance(url, str):
        return None
    parts = urllib.parse.urlsplit(url)
    return f"{parts.netloc.lower().removeprefix('www.')}{parts.path.rstrip('/')}"


# Titles and texts of bot-protection pages (Cloudflare, Akamai, Imperva,
# PerimeterX, DataDome, AWS WAF, Sucuri, DDoS-Guard)
CHALLENGE_TITLE = re.compile(
    r"^\s*(just a moment|attention required|access denied|access to this page has been denied"
    r"|are you a robot|robot check|security check|security verification|verification"
    r"|human verification|client challenge|checking your browser|captcha|one more step"
    r"|pardon our interruption|please wait|ddos-guard|request rejected|403 forbidden"
    r"|forbidden)\b",
    re.IGNORECASE,
)
CHALLENGE_TEXT = re.compile(
    r"enable javascript and cookies to continue|checking if the site connection is secure"
    r"|checking your browser|verify(ing)? (that )?you are (a )?human|incapsula incident id"
    r"|request unsuccessful|you don't have permission to access|unusual traffic from your"
    r"|press (&|and) hold|why have i been blocked|the requested url was rejected"
    r"|enter the characters (you see|seen) in the image|complete the verification test"
    r"|verifying the safety of (the|your) connection|performing security verification"
    r"|needs to review the security of your connection",
    re.IGNORECASE,
)
# Texts of domain parking and sale pages
PARKED_TEXT = re.compile(
    r"find information, resources and relevant links|(this|the) domain (name )?(is|may be) for"
    r" sale|buy this domain|make an offer on this domain|domain (is )?parked|parked free"
    r"|related searches",
    re.IGNORECASE,
)
# Domains whose final URL path names the district of the capture location
LOCATION_PATHS = {"weather.com"}
# A page without interactive elements and with less visible text than this is
# a service endpoint, a placeholder, or a page that did not render.
MIN_TEXT = 50


def _public_url(url: object, domain: str) -> object:
    """Final URL without query and fragment, which can hold session tokens."""
    if not isinstance(url, str):
        return url
    parts = urllib.parse.urlsplit(url)
    path = "/" if domain in LOCATION_PATHS else parts.path
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, path, "", ""))


@functools.cache
def _content(dom_file: Path) -> str | None:
    """Classify a captured page as "challenge", "parked", "no_content", or None."""
    dom = json.loads(dom_file.read_text("utf-8"))
    title = str(dom.get("title") or "")
    text = " ".join(str(dom.get("text") or "").split())
    if CHALLENGE_TITLE.search(title) or CHALLENGE_TEXT.search(text[:2000]):
        return "challenge"
    if PARKED_TEXT.search(text[:2000]):
        return "parked"
    if not dom.get("targets") and len(text) < MIN_TEXT:
        return "no_content"
    return None


def _blank(path: Path) -> bool:
    with Image.open(path) as image:
        return all(low == high for low, high in image.convert("RGB").getextrema())


def _files(table: pd.DataFrame, folder: Path, suffix: str) -> list[Path]:
    pairs = zip(table["rank"], table["domain"], strict=True)
    return [folder / f"{_slug(r, d)}{suffix}" for r, d in pairs]


def _table(root: Path, viewport: str) -> pd.DataFrame:
    """Sampled sites with their robots.txt status and capture records."""
    records = pd.DataFrame(
        json.loads(p.read_text("utf-8"))
        for p in sorted((root / viewport).glob("*.json"))
        if not p.name.endswith("_dom.json")
    )
    sites = pd.read_csv(root / "sites.csv")
    robots = pd.read_csv(root / "robots.csv")
    return sites.merge(robots, on="domain").merge(records, on="domain", how="left")


def _exclude(
    table: pd.DataFrame, folder: Path, evaluated: pd.Series | None
) -> tuple[pd.DataFrame, dict[str, int], pd.DataFrame]:
    """
    Apply the exclusion rules in order.

    Returns the remaining rows, the number of rows each rule removed, and the
    removed rows with the rule as ``reason``. Of pages with the same final
    URL, the best-ranked remains. Without ``evaluated``, the last rule is
    skipped.
    """

    def flags(check: Callable[[Path], bool], suffix: str) -> Callable[[pd.DataFrame], pd.Series]:
        def rule(t: pd.DataFrame) -> pd.Series:
            hits = [check(f) for f in _files(t, folder, suffix)]
            return ~pd.Series(hits, index=t.index, dtype=bool)

        return rule

    rules = [
        ("robots_disallowed", lambda t: t["robots"] != "disallowed"),
        ("robots_unreachable", lambda t: t["robots"] != "unreachable"),
        ("capture_failed", lambda t: t["final_url"].notna()),
        ("load_timeout", lambda t: t["status"].notna()),
        ("http_error", lambda t: t["status"] < 400),
        ("challenge", flags(lambda f: _content(f) == "challenge", "_dom.json")),
        ("parked", flags(lambda f: _content(f) == "parked", "_dom.json")),
        ("no_content", flags(lambda f: _content(f) == "no_content", "_dom.json")),
        ("blank", flags(_blank, ".png")),
        ("duplicate_final_url", lambda t: ~t["final_url"].map(_final_key).duplicated()),
    ]
    if evaluated is not None:
        rules.append(("not_evaluated", lambda t: t["domain"].isin(evaluated)))
    table = table.sort_values("rank")
    counts = {"sampled": len(table)}
    excluded = []
    for label, rule in rules:
        keep = rule(table)
        counts[label] = int((~keep).sum())
        excluded.append(table.loc[~keep, ["rank", "domain", "band"]].assign(reason=label))
        table = table[keep]
    return table, counts, pd.concat(excluded)


def build(root: Path, name: str) -> None:
    """Write the reference data of both viewports."""
    selection = json.loads((root / "selection.json").read_text("utf-8"))
    commits = root / "commits.txt"
    for viewport in VIEWPORTS:
        folder = root / viewport
        results = pd.read_csv(root / f"evaluation-{viewport}" / "results.csv")
        domain = results["filename"].str.removesuffix(".png").str.split("_", n=1).str[1]
        results = pd.concat([results, domain.rename("domain")], axis=1)
        table, counts, excluded = _exclude(_table(root, viewport), folder, results["domain"])
        excluded.to_csv(root / f"exclusions-{viewport}.csv", index=False, lineterminator="\n")
        table = table.merge(results, on="domain", how="inner")
        counts["rows"] = len(table)

        metric_columns = [
            c
            for c in results.columns
            if c.startswith("m")
            and c[1].isdigit()
            and not c.endswith("_error")
            # Text results quote the pages, which are not redistributed.
            and pd.api.types.is_numeric_dtype(results[c])
        ]
        first = ["domain", "band", "final_url", "captured_at", "evaluation_date"]
        timing = [c for c in ("total_evaluation_time", "segmentation_time") if c in table]
        out = table[first + timing + metric_columns].reset_index(drop=True)
        out["final_url"] = [
            _public_url(u, d) for u, d in zip(out["final_url"], out["domain"], strict=True)
        ]

        target = REFERENCE_DIR / f"{name}-{viewport}"
        target.mkdir(parents=True, exist_ok=True)
        out.to_csv(target / "results.csv", index=False, lineterminator="\n")
        out.select_dtypes("number").quantile([0.25, 0.5, 0.75]).round(4).to_csv(
            target / "quantiles.csv", index=True, index_label="quantile", lineterminator="\n"
        )
        agents = sorted(set(table["user_agent"].dropna()))
        provenance = {
            "dataset": f"{name}-{viewport}",
            "gui_type": viewport,
            "viewport": dict(zip(("width", "height"), SIZES[GUIType.parse(viewport)], strict=True)),
            "tranco": {k: selection[k] for k in selection if k.startswith("tranco_")},
            "sampling": {k: selection[k] for k in ("bands", "per_band", "seed")},
            "captured": [str(table["captured_at"].min()), str(table["captured_at"].max())],
            "user_agents": agents,
            "counts": counts,
            "uim_version": ", ".join(sorted(results["uim_version"].dropna().unique())),
            "uim_commits": commits.read_text("utf-8").split() if commits.exists() else [],
            "built_at": _now(),
            "environment": environment(),
        }
        (target / "provenance.json").write_text(
            json.dumps(provenance, indent=2, default=str) + "\n", "utf-8", newline="\n"
        )
        print(f"{viewport}: {counts}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="step", required=True)
    for step in ("select", "capture", "robots", "evaluate", "build"):
        p = sub.add_parser(step)
        p.add_argument("root", type=Path, help="Folder for the captures (outside the repository)")
        if step == "select":
            p.add_argument("--date", required=True, help="Date of the Tranco list, YYYY-MM-DD")
            p.add_argument("--per-band", type=int, default=400)
            p.add_argument("--seed", type=int, default=2026)
        if step in ("capture", "evaluate"):
            p.add_argument("--jobs", type=int, default=4)
        if step == "capture":
            p.add_argument("--retry", action="store_true", help="Capture failed pages again")
        if step == "build":
            p.add_argument("--name", required=True, help="Dataset name, for example tranco-2026-12")
    args = parser.parse_args()
    if args.step == "select":
        select(args.root, args.date, args.per_band, args.seed)
    elif args.step == "capture":
        capture(args.root, args.jobs, args.retry)
    elif args.step == "robots":
        recheck_robots(args.root)
    elif args.step == "evaluate":
        evaluate(args.root, args.jobs)
    else:
        build(args.root, args.name)


if __name__ == "__main__":
    main()
