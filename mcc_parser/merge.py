from __future__ import annotations

from .citibank_parser import parse_text as citibank_parse_text
from .models import (
    CategoryMCC,
    CombinedMCCData,
    CombinedMCCEntry,
    CompanyMCC,
    MCCEntry,
    VisaMCCData,
)
from .parser import parse_text as visa_parse_text


def _description_from_visa(entry: CategoryMCC | CompanyMCC) -> str:
    if isinstance(entry, CategoryMCC):
        return entry.title
    return entry.merchant_name


def _description_from_citi(entry: MCCEntry) -> str:
    return entry.description


def merge(
    visa_data: VisaMCCData,
    citi_data: MCCData,
) -> CombinedMCCData:
    all_codes = sorted(set(visa_data.entries.keys()) | set(citi_data.entries.keys()))
    combined: dict[str, CombinedMCCEntry] = {}

    for code in all_codes:
        v = visa_data.entries.get(code)
        c = citi_data.entries.get(code)

        if v and c:
            visa_desc_raw = _description_from_visa(v)
            citi_desc = _description_from_citi(c)
            is_visa_all_caps = visa_desc_raw == visa_desc_raw.upper() and any(ch.isalpha() for ch in visa_desc_raw)
            desc = visa_desc_raw if not is_visa_all_caps else citi_desc
            if not desc:
                desc = visa_desc_raw or citi_desc
            entry_type = v.type
            visa_desc = v.description if isinstance(v, CategoryMCC) else None
            merchant_label = v.merchant_label if isinstance(v, CompanyMCC) else None
            included = v.included_sectors if isinstance(v, CategoryMCC) else []
            similar = v.similar_merchants if isinstance(v, CategoryMCC) else []
            brands = c.payment_brands
            abbrevs = c.required_abbreviations
        elif v:
            desc = _description_from_visa(v)
            entry_type = v.type
            visa_desc = v.description if isinstance(v, CategoryMCC) else None
            merchant_label = v.merchant_label if isinstance(v, CompanyMCC) else None
            included = v.included_sectors if isinstance(v, CategoryMCC) else []
            similar = v.similar_merchants if isinstance(v, CategoryMCC) else []
            brands = []
            abbrevs = []
        else:
            assert c is not None
            desc = _description_from_citi(c)
            entry_type = "unknown"
            visa_desc = None
            merchant_label = None
            included = []
            similar = []
            brands = c.payment_brands
            abbrevs = c.required_abbreviations

        combined[code] = CombinedMCCEntry(
            code=code,
            description=desc,
            type=entry_type,
            visa_description=visa_desc,
            merchant_label=merchant_label,
            included_sectors=included,
            similar_merchants=similar,
            payment_brands=brands,
            required_abbreviations=abbrevs,
        )

    return CombinedMCCData(entries=combined)


def merge_texts(visa_text: str, citibank_text: str) -> CombinedMCCData:
    visa_data = visa_parse_text(visa_text)
    citi_data = citibank_parse_text(citibank_text)
    return merge(visa_data, citi_data)
