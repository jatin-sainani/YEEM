import type { AuthStatus, ImportDetail, MonthlyReport, SplitDraft, Transaction } from "./types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";

function getSessionToken() {
  return localStorage.getItem("yeem_session_token");
}

type RequestOptions = RequestInit & { ignoreAuth?: boolean };
type TransactionPatch = {
  category?: string | null;
  payment_origin?: "direct" | "others";
  needs_review?: boolean;
  merchant_raw?: string;
  amount?: number;
  posted_date?: string;
  is_split?: boolean;
  my_split_amount?: number | null;
  save_category_rule?: boolean;
};

type TransactionDeleteResponse = {
  id: number;
  deleted: true;
};

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers = new Headers(options.headers ?? {});
  if (!options.ignoreAuth) {
    const token = getSessionToken();
    if (token) {
      headers.set("X-Session-Token", token);
    }
  }
  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!response.ok) {
    const detail = await response.json().catch(() => ({}));
    throw new Error(detail.detail ?? `HTTP ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  authStatus(token?: string) {
    return request<AuthStatus>("/auth/status", {
      ignoreAuth: true,
      headers: token ? { "X-Session-Token": token } : {},
    });
  },
  setupPin(pin: string) {
    return request<{ configured: boolean }>("/auth/setup-pin", {
      method: "POST",
      ignoreAuth: true,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pin }),
    });
  },
  unlock(pin: string) {
    return request<{ session_token: string; expires_in_seconds: number }>("/auth/unlock", {
      method: "POST",
      ignoreAuth: true,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pin }),
    });
  },
  uploadImport(file: File, sourceHint?: string) {
    const form = new FormData();
    form.append("file", file);
    if (sourceHint) form.append("source_hint", sourceHint);
    return request<ImportDetail>("/imports/", { method: "POST", body: form });
  },
  getImport(id: number) {
    return request<ImportDetail>(`/imports/${id}`);
  },
  commitImport(id: number) {
    return request<{ import_batch_id: number; committed_count: number; skipped_count: number; status: string }>(
      `/imports/${id}/commit`,
      { method: "POST" }
    );
  },
  listTransactions(params: { from_date?: string; to_date?: string; category?: string; unreconciled?: boolean }) {
    const search = new URLSearchParams();
    if (params.from_date) search.set("from_date", params.from_date);
    if (params.to_date) search.set("to_date", params.to_date);
    if (params.category) search.set("category", params.category);
    if (params.unreconciled) search.set("unreconciled", "true");
    return request<Transaction[]>(`/transactions/?${search.toString()}`);
  },
  patchTransaction(id: number, patch: TransactionPatch) {
    return request<Transaction>(`/transactions/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(patch),
    });
  },
  deleteTransaction(id: number) {
    return request<TransactionDeleteResponse>(`/transactions/${id}`, {
      method: "DELETE",
    });
  },
  generateDrafts(payload: {
    transaction_ids?: number[];
    group_id: string;
    participants: Array<{ name: string; splitwise_user_id?: string; is_self?: boolean }>;
    items?: Array<{ transaction_id: number; name: string; qty: number; unit_price: number; participant_names: string[] }>;
  }) {
    return request<SplitDraft[]>("/splits/drafts/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  },
  listDrafts() {
    return request<SplitDraft[]>("/splits/drafts");
  },
  pushDraft(draftId: number) {
    return request<{ draft_id: number; status: string; splitwise_expense_id: string }>(`/splits/drafts/${draftId}/push`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ approve: true }),
    });
  },
  setSplitwiseToken(token: string) {
    return request<{ configured: boolean }>("/splitwise/token", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token }),
    });
  },
  syncSplitwise(group_id: string, self_user_id?: string) {
    return request<{ inserted_count: number }>("/splitwise/sync", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ group_id, self_user_id }),
    });
  },
  monthlyReport(month: string) {
    return request<MonthlyReport>(`/reports/monthly?month=${month}`);
  },
  exportBackup(passphrase: string) {
    return request<{ backup_path: string }>("/backups/export", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ passphrase }),
    });
  },
  restoreBackup(backup_path: string, passphrase: string) {
    return request<{ restored: boolean }>("/backups/restore", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ backup_path, passphrase }),
    });
  },
};
