"""Company prior from DOL LCA public disclosure data.

The raw workbook is not stored. ``data/h1b_employers.json`` is an aggregate of
certified H-1B filings in software occupations for one fiscal year.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Optional

# Software-building occupations on Form ETA-9035 (SOC 2018, plus the legacy
# combined developer/QA code still seen on older rows).
SOFTWARE_SOC_CODES = (
    "15-1211",  # Computer Systems Analysts
    "15-1212",  # Information Security Analysts
    "15-1221",  # Computer and Information Research Scientists
    "15-1242",  # Database Administrators
    "15-1243",  # Database Architects
    "15-1251",  # Computer Programmers
    "15-1252",  # Software Developers
    "15-1253",  # Software Quality Assurance Analysts and Testers
    "15-1254",  # Web Developers
    "15-1256",  # Software Developers and QA (legacy combined)
    "15-1299",  # Computer Occupations, All Other
    "15-2051",  # Data Scientists
)

_DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "h1b_employers.json"

_LEGAL_SUFFIXES = {
    "inc",
    "incorporated",
    "llc",
    "llp",
    "lp",
    "ltd",
    "limited",
    "corp",
    "corporation",
    "co",
    "company",
    "plc",
    "pllc",
    "pc",
    "pa",
    "na",
    "nv",
    "sa",
    "ag",
    "gmbh",
    "bv",
    "pty",
    "pte",
}

# Dropped only while at least one token remains, so "Google LLC" -> "google"
# and "Meta Platforms, Inc." -> "meta".
_TRAILING_GENERIC = {
    "services",
    "service",
    "technologies",
    "technology",
    "tech",
    "holdings",
    "holding",
    "group",
    "international",
    "labs",
    "lab",
    "global",
    "usa",
    "us",
    "america",
    "investments",
    "investment",
    "partners",
    "partner",
    "solutions",
    "systems",
    "software",
    "platforms",
    "platform",
    "studios",
    "studio",
    "digital",
    "consulting",
    "associates",
    "enterprises",
    "enterprise",
    "industries",
    "industry",
    "and",
}

# Single-token names that are too generic to inherit another employer's filings.
_BLOCKED_KEYS = {
    "unknown",
    "none",
    "na",
    "confidential",
    "private",
    "various",
    "multiple",
    "remote",
    "software",
    "engineer",
    "technology",
    "technologies",
    "tech",
    "labs",
    "lab",
    "data",
    "digital",
    "global",
    "group",
    "holdings",
    "solutions",
    "services",
    "systems",
    "consulting",
    "partners",
    "capital",
    "ventures",
    "studio",
    "studios",
    "health",
    "financial",
    "bank",
    "the",
    "new",
    "general",
    "american",
    "national",
    "international",
    "ai",
}

_NON_ALNUM = re.compile(r"[^a-z0-9 ]+")


def normalize_employer(name: str | None) -> str:
    """Fold a legal name and a job-board name onto the same key."""
    if not name:
        return ""
    text = name.lower().replace("&", " and ")
    for suffix in (".com", ".io", ".ai", ".net", ".org"):
        text = text.replace(suffix, " ")
    text = _NON_ALNUM.sub(" ", text)
    tokens = [token for token in text.split() if token and token != "and"]
    while len(tokens) > 1 and tokens[-1] in _LEGAL_SUFFIXES | _TRAILING_GENERIC:
        tokens.pop()
    while tokens and tokens[0] == "the":
        tokens.pop(0)
    return " ".join(tokens)


def _load_employers(path: Path) -> dict[str, dict]:
    if not path.is_file():
        return {}
    payload = json.loads(path.read_text(encoding="utf-8"))
    employers = payload.get("employers") or {}
    if not isinstance(employers, dict):
        return {}
    return employers


def _prefix_index(employers: dict[str, dict]) -> dict[str, dict]:
    """Map a shorter board name onto the busiest longer legal name.

    "Perplexity" matches "perplexity ai". "Ramp" matches "ramp business".
    """
    prefixes: dict[str, dict] = {}
    for key, record in employers.items():
        parts = key.split()
        if len(parts) < 2:
            continue
        acc: list[str] = []
        for part in parts[:-1]:
            acc.append(part)
            short = " ".join(acc)
            if len(short) < 4 or short in _BLOCKED_KEYS:
                continue
            current = prefixes.get(short)
            filings = int(record.get("filings") or 0)
            if current is None or filings > int(current.get("filings") or 0):
                prefixes[short] = record
    return prefixes


@lru_cache(maxsize=1)
def employer_index() -> dict[str, dict]:
    return _load_employers(_DATA_PATH)


@lru_cache(maxsize=1)
def employer_prefixes() -> dict[str, dict]:
    return _prefix_index(employer_index())


def reload_employer_index() -> dict[str, dict]:
    employer_index.cache_clear()
    employer_prefixes.cache_clear()
    find_recent_sponsor.cache_clear()
    return employer_index()


def _record_for(key: str, employers: dict[str, dict]) -> Optional[dict]:
    if not key or key in _BLOCKED_KEYS:
        return None
    direct = employers.get(key)
    if direct:
        return direct
    if len(key) < 4:
        return None
    # Board name is a leading part of the legal name ("Ramp" -> "ramp business").
    if employers is employer_index():
        return employer_prefixes().get(key)
    return _prefix_index(employers).get(key)


@lru_cache(maxsize=4096)
def find_recent_sponsor(company: str | None) -> Optional[dict]:
    """Return the filing record when this company certified software H-1Bs."""
    return _record_for(normalize_employer(company), employer_index())


def recent_sponsor_filings(company: str | None) -> int:
    record = find_recent_sponsor(company)
    if not record:
        return 0
    return int(record.get("filings") or 0)


def recent_sponsor_name(company: str | None) -> Optional[str]:
    record = find_recent_sponsor(company)
    if not record:
        return None
    name = record.get("name")
    return name if isinstance(name, str) and name.strip() else None
