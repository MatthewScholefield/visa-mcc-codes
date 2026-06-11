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


MCCEntry = Annotated[Union[CategoryMCC, CompanyMCC], Field(discriminator="type")]


class MCCData(BaseModel):
    entries: dict[str, MCCEntry]
