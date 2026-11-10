"""Load cad/params.yaml and enforce the source-tag rules."""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import yaml

ALLOWED = {"SOW", "PHOTO", "DATASHEET", "STANDARD", "ASSUMED"}
PATH = Path(__file__).with_name("params.yaml")


def _check(group: str, name: str, leaf: dict) -> list[str]:
    where = f"{group}.{name}"
    if not isinstance(leaf, dict) or "value" not in leaf:
        return [f"{where}: not a tagged leaf"]
    errs = []
    src = leaf.get("source")
    if src not in ALLOWED:
        errs.append(f"{where}: source {src!r} not in {sorted(ALLOWED)}")
    if "unit" not in leaf:
        errs.append(f"{where}: no unit")
    if not isinstance(leaf.get("verified"), bool):
        errs.append(f"{where}: verified must be true/false")
    if src == "ASSUMED" and not leaf.get("note"):
        errs.append(f"{where}: ASSUMED needs a note with the reasoning")
    if src == "PHOTO":
        for key in ("photos", "mean", "spread"):
            if key not in leaf:
                errs.append(f"{where}: PHOTO needs {key}")
    return errs


def load(path: Path = PATH):
    """Return (values namespace, flat list of leaf records). Raises on any untagged number."""
    raw = yaml.safe_load(path.read_text())
    errs, records, groups = [], [], {}
    for group, leaves in raw.items():
        vals = {}
        for name, leaf in leaves.items():
            errs += _check(group, name, leaf)
            if isinstance(leaf, dict) and "value" in leaf:
                vals[name] = leaf["value"]
                records.append({"key": f"{group}.{name}", **leaf})
        groups[group] = SimpleNamespace(**vals)
    if errs:
        raise ValueError("params.yaml violates the tagging rules:\n  " + "\n  ".join(errs))
    return SimpleNamespace(**groups), records


def summary(records: list[dict]) -> dict:
    out = {tag: 0 for tag in sorted(ALLOWED)}
    for r in records:
        out[r["source"]] += 1
    out["total"] = len(records)
    out["verified"] = sum(r["verified"] for r in records)
    return out


if __name__ == "__main__":
    _, recs = load()
    print(summary(recs))
