from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from .models import MCCData, MCCEntry, RequiredAbbreviation

_RE_BRANDS = re.compile(r"^(V(?:,\s*M)?|M|TSYS)$")
_RE_ABBREV_BRANDED = re.compile(r"^([A-Z][A-Z0-9\s\-\'.]+)\s*\(([VM])\)$")
_RE_MCC = re.compile(r"^\d{4}$")
_RE_NOISE = re.compile(
    r"^(?:"
    r"Merchant\s+Category\s+Codes"
    r"|Table\s+of\s+Contents"
    r"|Overview"
    r"|About\s+This\s+Manual"
    r"|Payment\s+brands\s+use"
    r"|Often,\s+MCCs"
    r"|General\s+Merchant"
    r"|Travel\s+and\s+Entertainment"
    r"|The\s+following\s+table"
    r"|Important:"
    r"|Visa\s+and\s+MasterCard\s+require"
    r"|This\s+document\s+contains"
    r"|Treasury\s+and\s+Trade"
    r"|MCCs\s+\d"
    r"|•"
    r"|Category\s+Codes\s+\\(MCCs\\)"
    r"|This\s+manual\s+lists"
    r"|descriptions\s+can\s+differ"
    r"|categorize,\s+track"
    r"|tax\s+reporting"
    r"|goods\s+or\s+services"
    r"|Payment\s+Brand\s+Abbreviations"
    r"|interchange\s+promotion"
    r")"
)
_RE_PAGE_FOOTER = re.compile(r"^(?:citi\.com|©\s+\d{4}\s+Citibank)\b")
_RE_FIGURE = re.compile(r"^Figure\s+\d")


def _find_segments(line: str) -> list[tuple[int, str]]:
    segments: list[tuple[int, str]] = []
    i = 0
    n = len(line)
    while i < n:
        while i < n and line[i] == " ":
            i += 1
        if i >= n:
            break
        start = i
        while i < n:
            if line[i] == " ":
                j = i
                while j < n and line[j] == " ":
                    j += 1
                if j - i >= 3:
                    break
                i = j
            else:
                i += 1
        segments.append((start, line[start:i]))
        while i < n and line[i] == " ":
            i += 1
    return segments


@dataclass
class _ParsedLine:
    mcc: str | None = None
    description: str | None = None
    brands: str | None = None
    abbreviation: str | None = None


def parse_line(raw: str) -> _ParsedLine:
    result = _ParsedLine()
    stripped = raw.strip()
    if not stripped:
        return result

    segments = _find_segments(raw)
    remaining = list(segments)

    for i, (start, text) in enumerate(remaining):
        if _RE_MCC.match(text):
            result.mcc = text
            remaining.pop(i)
            break

    mcc_idx_in_remaining = None
    for i, (start, text) in enumerate(remaining):
        if _RE_BRANDS.match(text):
            mcc_idx_in_remaining = i
            result.brands = text
            remaining.pop(i)
            break

    if len(remaining) >= 2:
        _, abbrev_text = remaining.pop()
        result.abbreviation = abbrev_text
    elif len(remaining) == 1:
        start, text = remaining[0]
        if _RE_ABBREV_BRANDED.match(text):
            result.abbreviation = text
            remaining.pop()
        elif result.mcc is not None and mcc_idx_in_remaining == 0:
            result.abbreviation = text
            remaining.pop()

    if remaining:
        result.description = " ".join(text for _, text in remaining)

    return result


def _parse_brands(text: str) -> list[str]:
    return [b.strip() for b in text.split(",")]


def _parse_abbreviation(text: str) -> RequiredAbbreviation:
    match = re.match(r"^(.+?)\s*\(([VM])\)$", text)
    if match:
        return RequiredAbbreviation(
            abbreviation=match.group(1).strip(),
            payment_brand=match.group(2),
        )
    return RequiredAbbreviation(abbreviation=text.strip(), payment_brand=None)


def _is_noise(raw: str) -> bool:
    stripped = raw.strip()
    if not stripped:
        return False
    if stripped.startswith("\x0c"):
        return True
    if _RE_NOISE.match(stripped):
        return True
    if _RE_PAGE_FOOTER.match(stripped):
        return True
    if _RE_FIGURE.match(stripped):
        return True
    if stripped.startswith("MCC") and ("Description" in stripped or "Merchant Name" in stripped):
        return True
    if "Valid Payment" in stripped and "Brand" in stripped:
        return True
    if "Required Abbreviation" in stripped:
        return True
    if stripped in ("MCC", "Description", "Brand(s)", "(Payment Brand)", "Abbreviation"):
        return True
    if re.match(r"^Brand\(s\)", stripped):
        return True
    if re.match(r"^.+\.\\s*\.\\s*\\.+", stripped):
        return True
    if "Payment Brand" in stripped and "Abbreviation" in stripped:
        return True
    return False


@dataclass
class _EntryBuilder:
    code: str
    description_parts: list[str] = field(default_factory=list)
    brands: list[str] = field(default_factory=list)
    abbreviations: list[RequiredAbbreviation] = field(default_factory=list)

    def build(self) -> MCCEntry:
        desc = " ".join(p for p in self.description_parts if p).strip()
        return MCCEntry(
            code=self.code,
            description=desc,
            payment_brands=self.brands,
            required_abbreviations=self.abbreviations,
        )


def parse_text(text: str) -> MCCData:
    raw_lines = text.split("\n")
    entries: dict[str, MCCEntry] = {}
    current: _EntryBuilder | None = None
    v_pending: list[RequiredAbbreviation] = []
    m_pending: list[RequiredAbbreviation] = []
    pending_desc: list[str] = []
    pending_brands: list[str] = []

    def finalize(builder: _EntryBuilder) -> None:
        builder.abbreviations.extend(m_pending)
        m_pending.clear()
        entries[builder.code] = builder.build()

    for raw in raw_lines:
        if _is_noise(raw):
            continue
        parsed = parse_line(raw)
        if not parsed.mcc and not parsed.description and not parsed.brands and not parsed.abbreviation:
            continue

        if parsed.mcc:
            if current is not None:
                finalize(current)
            current = _EntryBuilder(code=parsed.mcc)
            current.abbreviations.extend(v_pending)
            v_pending.clear()
            if len(pending_desc) <= 3:
                current.description_parts.extend(pending_desc)
                if pending_brands:
                    current.brands = list(pending_brands)
            pending_desc.clear()
            pending_brands.clear()
            if parsed.description:
                current.description_parts.append(parsed.description)
            if parsed.brands:
                current.brands = _parse_brands(parsed.brands)
            if parsed.abbreviation:
                current.abbreviations.append(_parse_abbreviation(parsed.abbreviation))
            continue

        if parsed.abbreviation and not parsed.description and not parsed.brands:
            abbrev = _parse_abbreviation(parsed.abbreviation)
            if abbrev.payment_brand == "V":
                v_pending.append(abbrev)
            elif abbrev.payment_brand == "M":
                m_pending.append(abbrev)
            else:
                if current is not None:
                    current.abbreviations.append(abbrev)
                else:
                    v_pending.append(abbrev)
            continue

        if parsed.abbreviation and parsed.description:
            abbrev = _parse_abbreviation(parsed.abbreviation)
            if abbrev.payment_brand == "V":
                v_pending.append(abbrev)
                pending_desc.append(parsed.description)
            elif abbrev.payment_brand == "M":
                m_pending.append(abbrev)
                if current is not None:
                    current.description_parts.append(parsed.description)
                else:
                    pending_desc.append(parsed.description)
            else:
                if current is not None:
                    current.abbreviations.append(abbrev)
                    current.description_parts.append(parsed.description)
                else:
                    v_pending.append(abbrev)
                    pending_desc.append(parsed.description)
            if parsed.brands:
                if current is not None and not current.brands and abbrev.payment_brand != "V":
                    current.brands = _parse_brands(parsed.brands)
                else:
                    pending_brands = _parse_brands(parsed.brands)
            continue

        if parsed.description and parsed.brands:
            if current is not None and not current.brands:
                current.description_parts.append(parsed.description)
                current.brands = _parse_brands(parsed.brands)
            else:
                pending_desc.append(parsed.description)
                pending_brands = _parse_brands(parsed.brands)
            continue

        if parsed.description:
            if current is not None:
                current.description_parts.append(parsed.description)
            else:
                pending_desc.append(parsed.description)
            continue

        if parsed.brands:
            if current is not None and not current.brands:
                current.brands = _parse_brands(parsed.brands)
            else:
                pending_brands = _parse_brands(parsed.brands)
            continue

    if current is not None:
        finalize(current)

    return MCCData(entries=entries)


def parse_file(path: str | Path) -> MCCData:
    return parse_text(Path(path).read_text(encoding="utf-8"))
