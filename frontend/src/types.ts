export type AuthStatus = {
  pin_configured: boolean;
  session_valid: boolean;
};

export type Transaction = {
  id: number;
  source: string;
  source_txn_id: string | null;
  posted_date: string;
  amount: number;
  currency: string;
  merchant_raw: string;
  merchant_norm: string;
  category: string | null;
  payment_origin: "direct" | "others";
  needs_review: boolean;
  is_committed: boolean;
  is_split: boolean;
  my_split_amount: number | null;
  fingerprint: string;
};

export type ImportDetail = {
  id: number;
  source_type: string;
  provider: string;
  file_name: string;
  parsed_count: number;
  deduped_count: number;
  flagged_count: number;
  status: string;
  created_at: string;
  warnings: string[];
  transactions: Array<{
    id: number;
    posted_date: string;
    amount: number;
    merchant_raw: string;
    category: string | null;
    needs_review: boolean;
    is_split: boolean;
    my_split_amount: number | null;
    fingerprint: string;
  }>;
};

export type SplitDraft = {
  id: number;
  transaction_id: number;
  mode: "item" | "transaction";
  group_id: string;
  status: string;
  total_amount: number;
  created_at: string;
  items: Array<{
    id: number;
    name: string;
    qty: number;
    unit_price: number;
    total_price: number;
  }>;
  allocations: Array<{
    participant_name: string;
    participant_splitwise_user_id: string | null;
    share_amount: number;
    split_item_id: number | null;
  }>;
};

export type MonthlyReport = {
  month: string;
  total_direct: number;
  total_others: number;
  total_consumption: number;
  by_category: Array<{
    category: string;
    amount: number;
  }>;
};
