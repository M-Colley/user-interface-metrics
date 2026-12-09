"""One-off migration: split the monolithic AIM metrics.json into per-metric metadata files.

Each metric package (src/uim/metrics/<id>/) owns a metadata.json next to its implementation.
Category definitions move to src/uim/data/categories.json.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "uim" / "data" / "metrics.json"
DOI = re.compile(r"(10\.\d{4,9}/[^\s\"<>]+)")


def main() -> None:
    data = json.loads(SRC.read_text(encoding="utf-8"))
    category_of = {m: c["name"] for c in data["categories"] for m in c["metrics"]}
    categories = [{"name": c["name"], "icon": c["icon"]} for c in data["categories"]]
    (ROOT / "src" / "uim" / "data" / "categories.json").write_text(
        json.dumps(categories, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    for metric_id, meta in data["metrics"].items():
        refs = []
        for ref in meta.get("references", []):
            citation = re.sub(r"\s*doi:\s*https?://doi\.org/\S+\s*$", "", ref["title"]).strip()
            match = DOI.search(ref.get("url", "") + " " + ref["title"])
            entry = {"citation": citation, "url": ref.get("url")}
            if match:
                entry["doi"] = match.group(1).rstrip(".")
            refs.append(entry)
        out = {
            "id": metric_id,
            "name": meta["name"],
            "description": meta["description"],
            "category": category_of[metric_id],
            "evidence": meta["evidence"],
            "relevance": meta["relevance"],
            "speed": meta["speed"],
            "segmentation_required": meta["segmentation_required"],
            "dom_required": False,
            "gui_types": ["desktop"],
            "references": refs,
            "results": meta["results"],
        }
        target = ROOT / "src" / "uim" / "metrics" / metric_id / "metadata.json"
        target.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    SRC.unlink()


if __name__ == "__main__":
    main()
