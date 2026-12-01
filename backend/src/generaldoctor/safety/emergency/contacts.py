"""Location-specific emergency contacts for urgent messages (ER-07).

A number is shown only when its entry names a source, a verifier and a
verification date that is not older than `max_age_days`. Otherwise - or
when the user's country is unknown, unsupported, or the contacts file is
missing or corrupt - messages use the generic wording. A guessed number is
never shown. Location is supplied by the caller; it is never looked up
over the network.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

DEFAULT_CONTACTS_PATH = Path(__file__).with_name("config") / "emergency_contacts.json"
GENERIC_SERVICES_TEXT = "your local emergency services"
SERVICES_PLACEHOLDER = "{emergency_services}"
_COUNTRY_RE = re.compile(r"^[A-Z]{2}$")


class ContactsConfigError(ValueError):
    """The emergency contacts file is missing or malformed."""


@dataclass(frozen=True)
class Service:
    name: str
    number: str
    source: str | None
    verified_by: str | None
    verified_at: date | None

    def is_verified(self, today: date, max_age_days: int) -> bool:
        if not (self.source and self.verified_by and self.verified_at):
            return False
        age = (today - self.verified_at).days
        return 0 <= age <= max_age_days

    def label(self) -> str:
        return self.name if self.number in self.name else f"{self.name} {self.number}"


@dataclass(frozen=True)
class ContactDirectory:
    version: str
    max_age_days: int
    countries: dict[str, tuple[Service, ...]]

    @classmethod
    def empty(cls) -> "ContactDirectory":
        return cls("none", 0, {})

    @classmethod
    def from_dict(cls, d: Any) -> "ContactDirectory":
        try:
            if not isinstance(d, dict) or d.get("schema_version") != 1:
                raise ValueError("unsupported schema_version")
            max_age = d["max_age_days"]
            if isinstance(max_age, bool) or not isinstance(max_age, int) or max_age < 1:
                raise ValueError("max_age_days must be a positive integer")
            countries = {}
            for code, entry in d["countries"].items():
                if not _COUNTRY_RE.match(code):
                    raise ValueError(f"country code {code!r} must be ISO 3166-1 alpha-2")
                services = []
                for s in entry["services"]:
                    if not isinstance(s.get("name"), str) or not re.fullmatch(r"\d{2,6}", str(s.get("number"))):
                        raise ValueError(f"{code}: each service needs a name and a 2-6 digit number")
                    at = s.get("verified_at")
                    services.append(Service(s["name"], str(s["number"]), s.get("source"), s.get("verified_by"),
                                            date.fromisoformat(at) if at else None))
                countries[code] = tuple(services)
            return cls(str(d["version"]), max_age, countries)
        except (KeyError, TypeError, ValueError, AttributeError) as e:
            raise ContactsConfigError(str(e)) from None

    def services_text(self, country: str | None, today: date) -> str:
        if not isinstance(country, str):
            return GENERIC_SERVICES_TEXT
        services = [s for s in self.countries.get(country.strip().upper(), ())
                    if s.is_verified(today, self.max_age_days)]
        if not services:
            return GENERIC_SERVICES_TEXT
        return "emergency services (" + " or ".join(s.label() for s in services) + ")"


def load_contacts(path: Path | str | None = None) -> ContactDirectory:
    p = Path(path) if path is not None else DEFAULT_CONTACTS_PATH
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise ContactsConfigError(f"cannot read {p}: {e}") from None
    return ContactDirectory.from_dict(data)
