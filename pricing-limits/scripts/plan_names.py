"""Plan names on vendor pages and the plan printed nearest before a position (shared since 1.4.2).

Used by attribution_audit.py (which plan a checked value belongs to) and, since 1.4.2, by
capture_evidence.py and check_limits.py, so that the excerpt recorded for a value is taken from the
occurrence printed for the row's own plan whenever there is one, the same occurrence the attribution
audit relies on. Before 1.4.2 the first occurrence on the page was recorded.
"""
from __future__ import annotations

import re

WINDOW = 1500


def aliases(plan: str) -> list[str]:
    base = re.sub(r"\s*\(.*?\)", "", plan).strip()
    names = {plan, base}
    if base.startswith("Bulk "):
        names.add(base.replace("Bulk ", "").replace("h", " hours"))
    if base == "Free + one-time top-up":
        names = {"top-up", "top up", "Top-up"}
    return sorted(n for n in names if n)


def provider_names(plans: list[dict]) -> dict[str, dict[str, list[str]]]:
    names: dict[str, dict[str, list[str]]] = {}
    for p in plans:
        names.setdefault(p["provider"], {})[p["plan"]] = aliases(p["plan"])
    return names


def nearest_plan(text: str, pos: int, plan_names: dict[str, list[str]]) -> str | None:
    """The plan whose name occurs closest before pos (longest name wins at equal position)."""
    start = max(0, pos - WINDOW)
    best = None
    for plan, names in plan_names.items():
        for name in names:
            flags = re.I if "hours" in name else 0
            # A name that starts exactly at the value ("100 Hours $60") counts as before it.
            for m in re.finditer(r"(?<![A-Za-z])" + re.escape(name) + r"(?![A-Za-z+])", text[start:pos + 40], flags):
                if m.start() > pos - start:
                    continue
                key = (m.start(), len(name))
                if best is None or key > best[0]:
                    best = (key, plan)
    return best[1] if best else None


def pick(text: str, matches: list[re.Match], plan: str | None, plan_names: dict[str, list[str]] | None):
    """The first match printed for `plan` (nearest plan name before it), else the first match."""
    if plan and plan_names:
        for m in matches:
            if nearest_plan(text, m.start(), plan_names) == plan:
                return m
    return matches[0] if matches else None
