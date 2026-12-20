"""Location screening: which countries a job is open to, and the call.

The user picks locations and nothing else. A job is dropped, before any
scoring, in two cases:

- on-site or hybrid, in a country the user did not pick;
- remote, and the posting says the applicant must be based in (or resident in,
  or authorized to work in) countries none of which the user picked.

Where a remote posting restricts applicants comes from two readers. This module
reads the plain wordings with patterns, for free, over every job. The fit gate
reads the whole posting for the jobs it scores and returns the same list, which
is stored on the job and merged in: a footer the gate never saw still counts.

Everything here fails open. An unknown country, a sentence the patterns cannot
place, or no locations picked at all is never a reason to drop a job.
"""
from __future__ import annotations

import re
from typing import Any

from jobhunt.rank import regions, timezones

# How much of a description to read. Residency lines sit in the requirements
# list or the footer, so the whole body is read, not the opening slice the
# other rules use - but capped, so a pathological page stays cheap.
SCAN_CHARS = 30_000

# A place a pattern captured: letters, dots and spaces, up to where the
# sentence moves on. Kept short so a capture cannot swallow a clause.
_PLACE = (
    r"(?:the\s+)?([a-z][a-z. ]{1,30}?)"
    r"(?=[,.;:()\n/]|\s+(?:and|or|without|with|for|at|to|on|only|who|by|as|is|are)\b|$)"
)

_REQUIRED_PATTERNS = (
    # "must be based in Germany", "must reside in Canada", "must live in the US"
    re.compile(
        r"(?<!\w)(?:must|need to|needs to|required to|have to|should)\s+(?:already\s+)?"
        r"(?:be\s+)?(?:currently\s+)?(?:based|located|resident|residing|reside|live|living)\s+in\s+"
        + _PLACE
    ),
    # "candidates based in the EU only", "applicants located in Spain only"
    re.compile(
        r"(?<!\w)(?:candidates|applicants|people|engineers|those)\s+(?:currently\s+)?"
        r"(?:based|located|residing|living)\s+in\s+" + _PLACE + r"\s*\(?only\b"
    ),
    # "must be (legally) authorized to work in the US"
    re.compile(
        r"(?<!\w)(?:must|need to|needs to|required to|have to|should)\s+(?:already\s+)?"
        r"(?:be\s+|have\s+)?(?:legally\s+|currently\s+|fully\s+)?"
        r"(?:authori[sz]ed|eligible|permitted|entitled|able)\s+to\s+work\s+in\s+" + _PLACE
    ),
    # "(valid|existing) work authorization / right to work / work permit for the UK"
    re.compile(
        r"(?<!\w)(?:valid|existing|current|full|unrestricted|legal)\s+"
        r"(?:work\s+authori[sz]ation|right\s+to\s+work|work\s+permit|work\s+visa|work\s+rights)"
        r"\s+(?:in|for)\s+" + _PLACE
    ),
    # "right to work in the UK is required"
    re.compile(
        r"(?<!\w)(?:the\s+)?right\s+to\s+work\s+in\s+" + _PLACE
        + r"[^.\n]{0,40}?\b(?:required|essential|mandatory|a\s+must)\b"
    ),
    # "US work authorization required", "EU work permit is required"
    re.compile(
        r"(?<!\w)([a-z][a-z.]{1,20}(?:\s+[a-z.]{2,15})?)\s+"
        r"(?:work\s+authori[sz]ation|work\s+permit|right\s+to\s+work)\s+(?:is\s+)?"
        r"(?:required|mandatory|essential)"
    ),
    # "open to US citizens and permanent residents only", "must be a US citizen"
    re.compile(
        r"(?<!\w)(?:must\s+be\s+(?:a\s+)?|only\s+(?:open\s+)?to\s+|open\s+(?:only\s+)?to\s+|restricted\s+to\s+)"
        r"([a-z][a-z.]{1,20}(?:\s+[a-z.]{2,15})?)\s+(?:citizens?|nationals?|permanent\s+residents?|residents?)"
    ),
    # "green card holders" implies US status on its own.
    re.compile(r"(?<!\w)(green\s+card)\s+(?:holders?|required)"),
)

# Short forms a posting writes that the region table does not spell.
_PLACE_ALIASES = {
    "us": "US", "u.s.": "US", "u.s": "US", "usa": "US", "u.s.a.": "US", "u.s.a": "US",
    "united states of america": "US", "american": "US", "green card": "US",
    "uk": "GB", "u.k.": "GB", "u.k": "GB", "british": "GB",
    "canada": "CA", "canadian": "CA", "german": "DE", "dutch": "NL", "french": "FR",
    "australian": "AU", "irish": "IE", "turkish": "TR",
}

# Words that close a "the ... only" capture but are never a place.
_NOT_PLACES = frozenset({"the", "country", "region", "location", "same", "any", "our", "this"})


def codes_for(place: str) -> set[str]:
    """ISO codes a place name covers, or nothing if it is not a place.

    A capture can carry words from before the place ("this role is US"), so
    its trailing words are tried longest first and the first place wins.
    """
    words = place.strip(" .").lower().split()
    for start in range(len(words)):
        name = " ".join(words[start:])
        if name in _NOT_PLACES or name in regions.WORLDWIDE_NAMES:
            continue
        if name in _PLACE_ALIASES:
            return {_PLACE_ALIASES[name]}
        if len(name) == 2 and name not in regions.REGIONS:
            # A bare ISO code in prose is usually an English word: "it", "in",
            # "no", "is". Only the spellings listed above count as places.
            continue
        codes, _ = regions.resolve([name])
        if codes:
            return set(codes)
    return set()


def extract(text: str | None) -> frozenset[str]:
    """Countries a posting restricts applicants to, read by pattern alone."""
    if not text:
        return frozenset()
    lowered = re.sub(r"[ \t]+", " ", text[:SCAN_CHARS].lower())
    required: set[str] = set()
    for pattern in _REQUIRED_PATTERNS:
        for match in pattern.finditer(lowered):
            required |= codes_for(match.group(1))
    return frozenset(required)


# Words that mark a sentence worth showing the gate even past its reading limit.
_MENTIONS = re.compile(
    r"based in|resid|located in|live in|authori[sz]|work permit|right to work|citizen"
    r"|green card|eligible to work",
    re.I,
)


def relevant_lines(text: str | None, skip: int, limit: int = 1200) -> str:
    """Sentences past the first `skip` characters that say where applicants
    must be. The gate reads a truncated description; these ride along so a
    restriction stated in the footer still reaches it.
    """
    if not text or len(text) <= skip:
        return ""
    found: list[str] = []
    total = 0
    for sentence in re.split(r"(?<=[.!?])\s+|\n+", text[skip:SCAN_CHARS]):
        sentence = sentence.strip()
        if sentence and _MENTIONS.search(sentence):
            if total + len(sentence) > limit:
                break
            found.append(sentence)
            total += len(sentence)
    return " ".join(found)


GATE_FIELD = "applicant_countries_required"


def from_gate(verdict: dict[str, Any]) -> frozenset[str] | None:
    """The same list from a gate verdict, or None if it did not report one."""
    places = verdict.get(GATE_FIELD)
    if not isinstance(places, list):
        return None
    required: set[str] = set()
    for place in places:
        required |= codes_for(str(place))
    return frozenset(required)


def allowed_from_rules(rules: dict[str, Any]) -> frozenset[str]:
    """The country codes the user picked. Empty means no restriction."""
    return frozenset(rules.get("location_countries") or ())


def decide(
    remote_type: str | None,
    country: str | None,
    location_raw: str | None,
    required: frozenset[str],
    allowed: frozenset[str],
) -> tuple[str, str] | None:
    """(code, reason) if the job should go, None if it stays."""
    if not allowed:
        return None
    if remote_type == "remote":
        if required and not required & allowed:
            return "residency_required", f"applicants must be based in {_names(required)}"
        return None
    # On-site, hybrid, or a work model the posting never stated: the country is
    # where the job is. "Anywhere" in the location is not a country.
    if not country or timezones.is_worldwide(location_raw):
        return None
    if country not in allowed:
        return "location_mismatch", f"in {_names({country})}, not a selected location"
    return None


def _names(codes: set[str] | frozenset[str]) -> str:
    return ", ".join(sorted(regions.country_name(code) or code for code in codes))
