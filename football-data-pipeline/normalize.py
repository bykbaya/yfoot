
"""Normalization utilities for team, competition, season, and date strings."""

from __future__ import annotations

import re
import unicodedata
from typing import Dict, Optional


def _normalize_text(value: Optional[str]) -> str:
    if not value:
        return ""
    text = unicodedata.normalize("NFKD", str(value))
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9\s-]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text


TEAM_ALIASES: Dict[str, str] = {
    "man utd": "manchester united",
    "man united": "manchester united",
    "manchester utd": "manchester united",
    "m u": "manchester united",
    "man city": "manchester city",
    "spurs": "tottenham hotspur",
    "wolves": "wolverhampton wanderers",
    "west brom": "west bromwich albion",
}


def normalize_team_name(name: Optional[str]) -> str:
    text = _normalize_text(name)
    text = re.sub(r"^the ", "", text)
    if text in TEAM_ALIASES:
        return TEAM_ALIASES[text]
    text = text.replace(" fc", "").strip()
    return text


COMPETITION_ALIASES: Dict[str, str] = {
    "english premier league": "premier league",
    "premier league": "premier league",
    "epl": "premier league",
}


def normalize_competition_name(name: Optional[str]) -> str:
    text = _normalize_text(name)
    text = text.replace("-", " ").strip()
    if text in COMPETITION_ALIASES:
        return COMPETITION_ALIASES[text]
    text = re.sub(r"\b(sky|barclays|efl)\b", "", text)
    text = re.sub(r"\s+", " ", text)
    return text


def normalize_season(season: Optional[str]) -> str:
    text = _normalize_text(season)
    match = re.match(r"(20\d{2})[\-/](\d{2,4})", text)
    if match:
        year1, year2 = match.groups()
        if len(year2) == 2:
            year2 = year1[:2] + year2
        return f"{year1}-{year2}"
    return text


def normalize_date(date_str: Optional[str]) -> str:
    text = _normalize_text(date_str)
    parts = re.split(r"[\sT,./-]+", text)
    if len(parts) >= 3 and re.match(r"^20\d{2}$", parts[0]):
        year, month, day = parts[0], parts[1].zfill(2), parts[2].zfill(2)
        return f"{year}-{month}-{day}"
    return text
