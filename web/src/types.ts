export interface RequiredAbbreviation {
    abbreviation: string;
    payment_brand: string | null;
}

export interface MCCEntry {
    code: string;
    description: string;
    payment_brands: string[];
    required_abbreviations: RequiredAbbreviation[];
}

export interface MCCData {
    source: string;
    entries: Record<string, MCCEntry>;
}
