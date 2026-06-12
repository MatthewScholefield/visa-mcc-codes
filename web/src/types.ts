export interface RequiredAbbreviation {
    abbreviation: string;
    payment_brand: string | null;
}

export interface SimilarMerchantRef {
    code: string;
    description: string;
}

export interface CombinedMCCEntry {
    code: string;
    description: string;
    type: "category" | "company" | "unknown";
    visa_description: string | null;
    merchant_label: string | null;
    included_sectors: string[];
    similar_merchants: SimilarMerchantRef[];
    payment_brands: string[];
    required_abbreviations: RequiredAbbreviation[];
}

export interface CombinedMCCData {
    entries: Record<string, CombinedMCCEntry>;
}
