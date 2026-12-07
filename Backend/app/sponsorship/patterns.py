"""Compiled sponsorship phrase patterns.

NO patterns are checked before YES patterns so denials that contain
affirmative substrings (e.g. ``no sponsorship available``) resolve correctly.
"""

from __future__ import annotations

import re

# Explicit denials / authorization requirements (order within list is irrelevant).
_NO_SPONSORSHIP_RAW: tuple[str, ...] = (
    r"no\s+visa\s+sponsorship",
    r"no\s+immigration\s+sponsorship",
    r"no\s+h-?1b\s+sponsorship",
    r"no\s+sponsorship",
    r"visa\s+sponsorship\s+is\s+not\s+available",
    r"this\s+position\s+is\s+not\s+eligible\s+for\s+visa\s+sponsorship",
    r"not\s+eligible\s+for\s+(?:employment\s+|visa\s+|immigration\s+)?sponsorship",
    r"employer\s+will\s+not\s+sponsor",
    r"will\s+not\s+sponsor",
    r"won'?t\s+sponsor",
    r"wont\s+sponsor",
    r"cannot\s+sponsor",
    r"can\s+not\s+sponsor",
    r"unable\s+to\s+sponsor",
    r"not\s+able\s+to\s+sponsor",
    r"does\s+not\s+sponsor",
    r"doesn't\s+sponsor",
    r"sponsorship\s+is\s+unavailable",
    r"sponsorship\s+(?:is\s+)?not\s+available",
    r"must\s+be\s+legally\s+authorized\s+to\s+work",
    r"must\s+have\s+unrestricted\s+work\s+authorization",
    r"must\s+possess\s+unrestricted\s+work\s+authorization",
    r"must\s+be\s+authorized\s+to\s+work\s+in\s+the\s+united\s+states\s+without\s+sponsorship",
    r"authorized\s+to\s+work\s+(?:in\s+the\s+)?(?:u\.?s\.?a?\.?|united\s+states)\s+without\s+sponsorship",
    r"no\s+visa\s+support",
    r"u\.?s\.?\s+work\s+authorization\s+required",
    r"us\s+work\s+authorization\s+required",
    r"must\s+(?:already\s+)?be\s+authorized\s+to\s+work",
    r"not\s+.*\s+eligible\s+.*\s+visa\s+sponsorship",
    # "does not now or in the future require sponsorship"
    r"(?:do|does)\s+not(?:\s+\w+){0,8}\s+require\s+sponsorship",
    # "eligible to work in the US without sponsorship"
    # Export-control lines ("without sponsorship for an export license") are not a visa refusal.
    r"without\s+sponsorship\b(?!\s+for\s+an\s+export)",
    r"(?:unable|cannot|can\s+not)\s+to\s+consider\s+candidates\s+who\s+require\s+sponsorship",
    r"will\s+not\s+support\s+any\s+(?:cpt|opt|stem\s*opt|h-?1b|visa)",
)

# Explicit offers of sponsorship.
_YES_SPONSORSHIP_RAW: tuple[str, ...] = (
    r"visa\s+sponsorship\s+available",
    r"h-?1b\s+sponsorship\s+available",
    r"employment\s+sponsorship\s+available",
    r"immigration\s+sponsorship\s+available",
    r"we\s+sponsor\s+visas?",
    r"we\s+provide\s+visa\s+sponsorship",
    r"we\s+support\s+work\s+authorization\s+sponsorship",
    r"eligible\s+for\s+(?:visa\s+|employment\s+|immigration\s+)?sponsorship",
    r"sponsorship\s+available",
    r"will\s+sponsor",
    r"sponsors?\s+(?:h-?1b|visas?|work\s+visas?)",
)

# Explicit US citizenship requirements (exclude international applicants).
_CITIZENSHIP_REQUIRED_RAW: tuple[str, ...] = (
    r"u\.?s\.?\s+citizenship\s+required",
    r"us\s+citizenship\s+required",
    r"united\s+states\s+citizenship\s+required",
    r"u\.?s\.?\s+citizenship\s*:\s*yes",
    r"us\s+citizenship\s*:\s*yes",
    r"must\s+be\s+(?:a\s+)?u\.?s\.?\s+citizen",
    r"must\s+be\s+(?:a\s+)?us\s+citizen",
    r"must\s+be\s+(?:a\s+)?united\s+states\s+citizen",
    r"must\s+possess\s+u\.?s\.?\s+citizenship",
    r"must\s+possess\s+us\s+citizenship",
    r"requires?\s+u\.?s\.?\s+citizenship",
    r"requires?\s+us\s+citizenship",
    r"u\.?s\.?\s+citizens?\s+only",
    r"us\s+citizens?\s+only",
    r"only\s+u\.?s\.?\s+citizens?",
    r"only\s+us\s+citizens?",
    r"candidates?\s+must\s+be\s+(?:a\s+)?u\.?s\.?\s+citizen",
    r"applicants?\s+must\s+be\s+(?:a\s+)?u\.?s\.?\s+citizen",
    r"applicant\s+must\s+be\s+(?:a\s+)?us\s+citizen",
)

# US security-clearance requirements. International students cannot hold these.
# Negation ("no security clearance required") is handled in the detector.
_CLEARANCE_REQUIRED_RAW: tuple[str, ...] = (
    r"top\s+secret(?:\s*/\s*sci|\s+sci)?(?:\s+clearance)?",
    r"\bts\s*/\s*sci\b",
    r"secret\s+clearance",
    r"security\s+clearance",
    r"\bsci\s+clearance\b",
    r"clearance\s+level(?:\s+must\s+currently\s+possess)?\s*:\s*(?:secret|top\s+secret|ts\s*/\s*sci)\b",
    r"(?:active|current|valid)\s+(?:u\.?s\.?\s+)?(?:secret|top\s+secret|security)\s+clearance",
    r"ability\s+to\s+(?:obtain|get|maintain|hold)\s+(?:and\s+maintain\s+)?(?:a\s+|an\s+)?(?:active\s+|current\s+|valid\s+)?(?:u\.?s\.?\s+)?(?:secret|top\s+secret|ts\s*/\s*sci|security)\s+clearance",
    r"must\s+(?:be\s+able\s+to\s+)?(?:obtain|hold|maintain|possess)\s+(?:and\s+maintain\s+)?(?:a\s+|an\s+)?(?:active\s+|current\s+|valid\s+)?(?:u\.?s\.?\s+)?(?:secret|top\s+secret|security)\s+clearance",
    r"(?:eligible|eligibility)\s+(?:for|to\s+obtain)\s+(?:a\s+|an\s+)?(?:secret|top\s+secret|ts\s*/\s*sci|security)\s+clearance",
)


def _compile_all(raw_patterns: tuple[str, ...]) -> tuple[re.Pattern[str], ...]:
    return tuple(re.compile(pattern) for pattern in raw_patterns)


NO_SPONSORSHIP_PATTERNS: tuple[re.Pattern[str], ...] = _compile_all(_NO_SPONSORSHIP_RAW)
YES_SPONSORSHIP_PATTERNS: tuple[re.Pattern[str], ...] = _compile_all(_YES_SPONSORSHIP_RAW)
CITIZENSHIP_REQUIRED_PATTERNS: tuple[re.Pattern[str], ...] = _compile_all(
    _CITIZENSHIP_REQUIRED_RAW
)
CLEARANCE_REQUIRED_PATTERNS: tuple[re.Pattern[str], ...] = _compile_all(
    _CLEARANCE_REQUIRED_RAW
)
