from __future__ import annotations

from typing import Annotated, Literal, Union

from pydantic import BaseModel, Field


class SimilarMerchantRef(BaseModel):
    code: str
    description: str


class CategoryMCC(BaseModel):
    type: Literal["category"] = "category"
    code: str
    title: str
    description: str
    included_sectors: list[str]
    similar_merchants: list[SimilarMerchantRef]


class CompanyMCC(BaseModel):
    type: Literal["company"] = "company"
    code: str
    merchant_name: str
    merchant_label: str | None = None


VisaMCCEntry = Annotated[Union[CategoryMCC, CompanyMCC], Field(discriminator="type")]


class VisaMCCData(BaseModel):
    entries: dict[str, VisaMCCEntry]


class RequiredAbbreviation(BaseModel):
    abbreviation: str
    payment_brand: str | None = None


class MCCEntry(BaseModel):
    code: str
    description: str
    payment_brands: list[str]
    required_abbreviations: list[RequiredAbbreviation]


class MCCData(BaseModel):
    source: str = "citibank"
    entries: dict[str, MCCEntry]


class CombinedMCCEntry(BaseModel):
    code: str
    description: str
    type: Literal["category", "company", "unknown"] = "unknown"
    visa_description: str | None = None
    merchant_label: str | None = None
    included_sectors: list[str] = []
    similar_merchants: list[SimilarMerchantRef] = []
    payment_brands: list[str] = []
    required_abbreviations: list[RequiredAbbreviation] = []


class CombinedMCCData(BaseModel):
    entries: dict[str, CombinedMCCEntry]
