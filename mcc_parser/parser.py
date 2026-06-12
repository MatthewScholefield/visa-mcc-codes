from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from .models import CategoryMCC, CompanyMCC, MCCData, MCCEntry, SimilarMerchantRef, VisaMCCData

COL_DESCRIPTION = 10
COL_INCLUDED = 70
COL_SIMILAR = 100
COLUMN_CENTERS = {"description": COL_DESCRIPTION, "included": COL_INCLUDED, "similar": COL_SIMILAR}

_RE_PAGE_BREAK = re.compile(r"^April\s+2026")
_RE_TABLE_HEADER = re.compile(r"^MCC\s+(?:MCC\s+Description|Merchant\s+Name)")
_RE_TABLE_TITLE = re.compile(r"^\s*MCC\s+Title/")
_RE_NOISE_LINE = re.compile(
    r"^(?:"
    r"April\s+2026"
    r"|Merchant\s+Data\s+Standards\s+Manual"
    r"|VISA\s+PUBLIC"
    r"|Section\s+\d+:"
    r")"
)
_RE_SECTION_LABEL = re.compile(
    r"^(?:AIRLINES|CAR\s+RENTAL\s+AGENCIES|HOTEL\s+AND\s+LODGING"
    r"|STEAMSHIP\s+AND\s+CRUISE\s+LINES)$"
)
_RE_MCC_LINE = re.compile(r"^(\d{4})\s{2,}(.+)$")
_RE_SIMILAR_ENTRY = re.compile(r"(\d{4})\s*[–\-]+\s*(.+)")


def _is_all_caps(text: str) -> bool:
    has_alpha = False
    for ch in text:
        if ch.isalpha():
            has_alpha = True
            if ch.islower():
                return False
    return has_alpha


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


def _classify_segment(start: int) -> str:
    return min(COLUMN_CENTERS, key=lambda col: abs(start - COLUMN_CENTERS[col]))


def parse_columns(line: str) -> dict[str, str]:
    result: dict[str, str] = {"description": "", "included": "", "similar": ""}
    for start, text in _find_segments(line):
        col = _classify_segment(start)
        if result[col]:
            result[col] += " " + text
        else:
            result[col] = text
    return result


def _is_noise(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return False
    if _RE_NOISE_LINE.match(stripped):
        return True
    if _RE_TABLE_TITLE.match(stripped):
        return True
    if _RE_TABLE_HEADER.match(stripped):
        return True
    if stripped == "VISA PUBLIC":
        return True
    if _RE_SECTION_LABEL.match(stripped):
        return True
    return False


def _extract_section_lines(lines: list[str]) -> list[str]:
    start = 0
    end = len(lines)
    for i, line in enumerate(lines):
        if "Section 2: Merchant Category Code Listing" in line and i > 100:
            start = i
            break
    for i in range(len(lines) - 1, -1, -1):
        if "Section 3:" in lines[i]:
            end = i
            break
    return lines[start:end]


def _split_pages(lines: list[str]) -> list[list[str]]:
    pages: list[list[str]] = []
    current: list[str] = []
    for line in lines:
        if _RE_PAGE_BREAK.match(line):
            pages.append(current)
            current = []
        current.append(line)
    if current:
        pages.append(current)
    return [p for p in pages if any(l.strip() for l in p)]


def _strip_page_header(page_lines: list[str]) -> list[str]:
    header_idx = None
    for i, line in enumerate(page_lines):
        if _RE_TABLE_HEADER.match(line.strip()):
            header_idx = i
            break
    if header_idx is not None:
        content_start = header_idx + 1
        while content_start < len(page_lines) and not page_lines[content_start].strip():
            content_start += 1
        return page_lines[content_start:]
    return [l for l in page_lines if not _is_noise(l)]


def _starts_with_mcc_code(lines: list[str]) -> bool:
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        return bool(_RE_MCC_LINE.match(stripped))
    return False


def _parse_similar_merchants(text: str) -> list[SimilarMerchantRef]:
    if not text.strip():
        return []
    parts = re.split(r"\s+(?=\d{4}\s*[–\-](?:\s[^0-9]|[A-Z(]))", text)
    result: list[SimilarMerchantRef] = []
    for part in parts:
        part = part.strip()
        if not part:
            continue
        match = _RE_SIMILAR_ENTRY.match(part)
        if match:
            result.append(
                SimilarMerchantRef(code=match.group(1), description=match.group(2).strip())
            )
    return result


_CONTINUATION_STARTS = frozenset(
    ["Stores", "Supplies", "Parts", "Contractors", "Work", "Materials", "Clubs", "Service", "Services", "Equipment"]
)


def _aggregate_sectors(parts: list[str]) -> list[str]:
    if not parts:
        return []
    result = [parts[0]]
    for part in parts[1:]:
        stripped = part.strip()
        if not stripped:
            continue
        prev = result[-1].rstrip()
        prev_ends_comma_or_dash = prev and prev[-1] in ",–-"
        first_word = stripped.split()[0] if stripped else ""
        next_is_continuation_word = stripped == first_word and first_word in _CONTINUATION_STARTS
        next_starts_lowercase = stripped[0].islower()
        if prev_ends_comma_or_dash or next_is_continuation_word or next_starts_lowercase:
            result[-1] += " " + stripped
        else:
            result.append(stripped)
    return [s.strip() for s in result if s.strip()]


@dataclass
class _CategoryBuilder:
    code: str
    title_parts: list[str] = field(default_factory=list)
    description_parts: list[str] = field(default_factory=list)
    included_parts: list[str] = field(default_factory=list)
    similar_parts: list[str] = field(default_factory=list)

    def build(self) -> CategoryMCC:
        similar_text = " ".join(p for p in self.similar_parts if p)
        return CategoryMCC(
            code=self.code,
            title=" ".join(self.title_parts).strip(),
            description=" ".join(self.description_parts).strip(),
            included_sectors=_aggregate_sectors(self.included_parts),
            similar_merchants=_parse_similar_merchants(similar_text),
        )

    def feed_body_line(self, line: str) -> None:
        cols = parse_columns(line)
        if cols["description"]:
            self.description_parts.append(cols["description"])
        if cols["included"]:
            self.included_parts.append(cols["included"])
        if cols["similar"]:
            self.similar_parts.append(cols["similar"])


def _process_page_content(
    lines: list[str],
) -> tuple[list[VisaMCCEntry], _CategoryBuilder | None]:
    entries: list[VisaMCCEntry] = []
    current: _CategoryBuilder | None = None
    in_header = False

    for line in lines:
        stripped = line.strip()

        if _is_noise(line):
            continue

        if not stripped:
            if current is not None and in_header:
                in_header = False
            continue

        mcc_match = _RE_MCC_LINE.match(stripped)
        if mcc_match:
            if current is not None:
                entries.append(current.build())
                current = None

            code = mcc_match.group(1)
            rest = mcc_match.group(2).strip()

            if _is_all_caps(rest):
                segments = _find_segments(rest)
                name = segments[0][1] if segments else rest
                label = segments[1][1] if len(segments) > 1 else None
                entries.append(CompanyMCC(code=code, merchant_name=name, merchant_label=label))
            else:
                current = _CategoryBuilder(code=code)
                current.title_parts.append(rest)
                in_header = True
            continue

        if current is not None:
            if in_header:
                current.title_parts.append(stripped)
            else:
                current.feed_body_line(line)

    return entries, current


def parse_text(text: str) -> VisaMCCData:
    raw_lines = text.split("\n")
    section_lines = _extract_section_lines(raw_lines)
    pages = _split_pages(section_lines)

    all_entries: dict[str, VisaMCCEntry] = {}
    pending: _CategoryBuilder | None = None

    for page in pages:
        content = _strip_page_header(page)
        if not content:
            continue

        if pending is not None:
            if not _starts_with_mcc_code(content):
                for line in content:
                    stripped = line.strip()
                    if not stripped or _is_noise(line):
                        continue
                    if _RE_MCC_LINE.match(stripped):
                        break
                    pending.feed_body_line(line)
                else:
                    continue

            all_entries[pending.code] = pending.build()
            pending = None

        page_entries, new_pending = _process_page_content(content)
        for entry in page_entries:
            all_entries[entry.code] = entry
        pending = new_pending

    if pending is not None:
        all_entries[pending.code] = pending.build()

    return VisaMCCData(entries=all_entries)


def parse_file(path: str | Path) -> VisaMCCData:
    return parse_text(Path(path).read_text(encoding="utf-8"))
