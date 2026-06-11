export interface SimilarMerchantRef {
  code: string;
  description: string;
}

export interface CategoryMCC {
  type: "category";
  code: string;
  title: string;
  description: string;
  included_sectors: string[];
  similar_merchants: SimilarMerchantRef[];
}

export interface CompanyMCC {
  type: "company";
  code: string;
  merchant_name: string;
  merchant_label: string | null;
}

export type MCCEntry = CategoryMCC | CompanyMCC;

export interface MCCData {
  entries: Record<string, MCCEntry>;
}
