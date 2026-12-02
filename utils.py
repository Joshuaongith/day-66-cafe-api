"""Shared helpers for the Cafe API."""

import math
from difflib import SequenceMatcher

from flask import request


def parse_coffee_price(raw_price):
    """
    Validate and normalise a coffee price into '£X.XX' format.
    Accepts strings or numbers. Returns None for empty/zero input.
    Raises ValueError for non-numeric, non-finite, or negative input.
    """
    if raw_price is None:
        return None

    cleaned = str(raw_price).strip().removeprefix("£").strip()
    if not cleaned:
        return None

    try:
        price = float(cleaned)
    except ValueError as exc:
        raise ValueError(
            "Invalid coffee_price format. Please provide a valid number "
            "(e.g. '2.50' or '£2.50')."
        ) from exc

    if not math.isfinite(price) or price < 0:
        raise ValueError("coffee_price must be a valid non-negative number.")

    if price == 0:
        return None

    return f"£{price:.2f}"


def get_payload():
    """Return the JSON body if one was sent, otherwise the form data."""
    data = request.get_json(silent=True)
    if isinstance(data, dict):
        return data
    return request.form


def to_bool(value) -> bool:
    """Handle real booleans (JSON) and strings (forms/query params)."""
    if isinstance(value, bool):
        return value
    return str(value or "").strip().lower() in ("1", "true", "yes", "on")


def search_helper(
    query: str,
    locations,
    cutoff: float = 0.7,
) -> tuple[list[str], bool]:
    """
    Match a location query against known locations using three stages:
      1. Exact full-name match (case-insensitive) -> single match.
      2. Prefix / word-start match (e.g. 'london', 'bridge', 'south') -> all matches.
      3. Full-string typo fallback via SequenceMatcher -> single closest match.

    Returns (matched_locations, direct_match), where direct_match is False
    only when the typo fallback was used.
    """
    target = query.strip().casefold()
    if not target:
        return [], True

    sorted_locations = sorted(locations)
    partial_matches: list[str] = []

    for location in sorted_locations:
        candidate = location.strip().casefold()

        if candidate == target:
            return [location], True

        if len(target) >= 3 and (
            candidate.startswith(target)
            or any(word.startswith(target) for word in candidate.split())
        ):
            partial_matches.append(location)

    if partial_matches:
        return partial_matches, True

    matcher = SequenceMatcher(None)
    matcher.set_seq2(target)

    best_location, best_score = None, 0.0
    for location in sorted_locations:
        matcher.set_seq1(location.strip().casefold())
        score = matcher.ratio()
        if score > best_score:
            best_location, best_score = location, score

    if best_location and best_score >= cutoff:
        return [best_location], False

    return [], False