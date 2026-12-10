# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "requests>=2.31",
# ]
# ///
"""Deterministic GBIF Backbone verification + corpus fan-out review triage."""
from __future__ import annotations

import argparse
import csv
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

import requests

GBIF_MATCH_URL = "https://api.gbif.org/v1/species/match"
_ABBREV_RE = re.compile(r"^([A-Z])\.\s+([a-z]{2,}.*)$")
_LIGATURES = str.maketrans({"æ": "ae", "Æ": "AE", "œ": "oe", "Œ": "OE"})


def clean_taxon(raw: str) -> str:
    s = unicodedata.normalize("NFKC", raw or "").translate(_LIGATURES)
    s = re.sub(r"[*_#]+", "", s)
    s = re.sub(r"[-‐­]\s*\n\s*", "", s)
    s = re.sub(r"\s+", " ", s).strip(" .,;:()[]")
    letters = [c for c in s if c.isalpha()]
    if len(letters) > 2 and all(c.isupper() for c in letters):
        s = s.capitalize()
    return s


def expand_in_sequence(names: list[str]) -> list[tuple[str, str, bool]]:
    expanded: list[tuple[str, str, bool]] = []
    recent_genera: dict[str, str] = {}
    for raw in names:
        cleaned = clean_taxon(raw)
        m = _ABBREV_RE.match(cleaned)
        if m and m.group(1) in recent_genera:
            q = f"{recent_genera[m.group(1)]} {m.group(2)}"
            expanded.append((raw, q, True))
        else:
            expanded.append((raw, cleaned, False))
            parts = cleaned.split()
            if parts and len(parts[0]) > 2 and parts[0][0].isupper() and not parts[0].endswith("."):
                recent_genera[parts[0][0]] = parts[0]
    return expanded


def compute_link_risk(query: str, resp: dict) -> tuple[float, str]:
    match_type = str(resp.get("matchType") or "NONE")
    status = str(resp.get("status") or "").upper()
    if re.match(r"^[A-Za-z]\.\s+", query):
        return 0.95, "unexpanded_genus_abbreviation"
    if match_type in ("NONE", "FUZZY"):
        return 0.92, f"gbif_{match_type.lower()}"
    if match_type == "HIGHERRANK":
        return (0.90, "binomial_matched_only_at_higher_rank") if " " in query else (0.30, "higher_taxon_header")
    if status and status != "ACCEPTED":
        return 0.75, f"historical_{status.lower()}_requires_policy_check"
    return 0.04, "exact_accepted"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", required=True, help="Input CSV with extracted taxon strings")
    ap.add_argument("--column", default="value", help="Column holding extracted taxon string")
    ap.add_argument("--kingdom", default="Animalia", help="GBIF kingdom hint")
    ap.add_argument("--output", required=True, help="Output JSON report path")
    args = ap.parse_args()

    rows = list(csv.DictReader(Path(args.input).open(encoding="utf-8")))
    raw_names = [str(r.get(args.column, "")) for r in rows]
    seq = expand_in_sequence(raw_names)
    counts = Counter(q.casefold() for _, q, _ in seq if q)

    cache: dict[str, dict] = {}
    distinct_out = []
    session = requests.Session()
    session.headers["User-Agent"] = "bioevidencebench-antigravity-skill/0.1"

    for raw, query, was_expanded in seq:
        key = query.casefold()
        if not key or key in cache:
            continue
        r = session.get(
            GBIF_MATCH_URL,
            params={"name": query, "kingdom": args.kingdom},
            timeout=20,
        ).json()
        risk, reason = compute_link_risk(query, r)
        fanout = counts[key]
        entry = {
            "query": query,
            "example_printed": raw,
            "was_abbreviation_expanded": was_expanded,
            "corpus_fanout": fanout,
            "gbif_match_type": r.get("matchType"),
            "gbif_status": r.get("status"),
            "gbif_rank": r.get("rank"),
            "gbif_canonical_name": r.get("canonicalName"),
            "gbif_usage_key": r.get("usageKey"),
            "gbif_accepted_usage_key": r.get("acceptedUsageKey") or r.get("usageKey"),
            "link_risk": risk,
            "risk_reason": reason,
            "goal_review_priority": round(risk * fanout, 3),
        }
        cache[key] = entry
        distinct_out.append(entry)

    distinct_out.sort(key=lambda d: (-d["goal_review_priority"], d["query"]))
    payload = {
        "total_mentions": len(rows),
        "distinct_queries": len(distinct_out),
        "prioritized_review_queue": distinct_out,
    }
    Path(args.output).write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Triaged {len(rows)} mentions ({len(distinct_out)} distinct queries) -> {args.output}")


if __name__ == "__main__":
    main()
