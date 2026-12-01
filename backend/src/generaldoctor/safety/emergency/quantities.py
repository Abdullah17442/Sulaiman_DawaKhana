"""Deterministic extraction of numeric quantities from normalised tokens (ER-01).

Currently: body temperature in Fahrenheit or Celsius.

    "104", "104F", "104 F", "104°F" (° is dropped by the tokenizer),
    "104 degrees fahrenheit", "40.2 C", "39 deg c", "۱۰۴" (Urdu digits)

A unit-less number is assigned a scale only if it falls inside exactly one
configured plausibility range (config: context.temperature_units). Values
outside every range, after conversion, are reported with value_c=None so
they can never satisfy a threshold. These ranges are unit-plausibility
checks, not clinical thresholds.
"""

from __future__ import annotations

import re
from typing import Mapping, Sequence

from .models import Quantity

_NUMBER_RE = re.compile(r"^\d+(?:\.\d+)?$")
_DEGREE_WORDS = frozenset({"degrees", "degree", "deg"})
_UNIT_WORDS = {
    "f": "F", "fahrenheit": "F", "farenheit": "F", "fahrenhiet": "F",
    "c": "C", "celsius": "C", "celcius": "C", "centigrade": "C",
}


def _to_celsius(value: float, unit: str) -> float:
    return (value - 32.0) * 5.0 / 9.0 if unit == "F" else value


def extract_temperatures(words: Sequence[str],
                         unitless_ranges: Mapping[str, tuple[float, float]]) -> list[Quantity]:
    found: list[Quantity] = []
    i = 0
    while i < len(words):
        if not _NUMBER_RE.match(words[i]):
            i += 1
            continue
        value = float(words[i])
        end = i + 1
        if end < len(words) and words[end] in _DEGREE_WORDS:
            end += 1
        unit = _UNIT_WORDS.get(words[end]) if end < len(words) else None
        if unit is not None:
            end += 1
            inferred = False
        else:
            fits = [u for u, (lo, hi) in unitless_ranges.items() if lo <= value <= hi]
            unit = fits[0] if len(fits) == 1 else None
            inferred = True
        value_c = None
        if unit is not None:
            lo, hi = unitless_ranges.get(unit, (float("-inf"), float("inf")))
            if lo <= value <= hi:
                value_c = round(_to_celsius(value, unit), 2)
        found.append(Quantity(kind="temperature", value_c=value_c, unit=unit,
                              unit_inferred=inferred, start=i, end=end))
        i = end
    return found
