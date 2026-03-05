import { FormEvent, useState } from "react";

import { api } from "../api";
import type { ImportDetail } from "../types";

export function ImportsPage() {
  const [file, setFile] = useState<File | null>(null);
  const [sourceHint, setSourceHint] = useState("");
  const [importDetail, setImportDetail] = useState<ImportDetail | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [savingTransactionId, setSavingTransactionId] = useState<number | null>(null);

  async function handleUpload(event: FormEvent) {
    event.preventDefault();
    if (!file) return;
    setLoading(true);
    setError(null);
    setMessage(null);
    try {
      const detail = await api.uploadImport(file, sourceHint || undefined);
      setImportDetail(detail);
      if (detail.parsed_count === 0) {
        setMessage(`Imported batch #${detail.id}, but no transactions were extracted. Check warnings below.`);
      } else {
        setMessage(`Imported batch #${detail.id}. Review and commit when ready.`);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setLoading(false);
    }
  }

  async function handleCommit() {
    if (!importDetail) return;
    setLoading(true);
    setError(null);
    try {
      const result = await api.commitImport(importDetail.id);
      setMessage(
        `Committed ${result.committed_count} transactions. ${result.skipped_count} still need review.`
      );
      const refreshed = await api.getImport(importDetail.id);
      setImportDetail(refreshed);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Commit failed.");
    } finally {
      setLoading(false);
    }
  }

  async function refreshImportDetail(importId: number) {
    const refreshed = await api.getImport(importId);
    setImportDetail(refreshed);
  }

  async function patchStagedTransaction(
    transactionId: number,
    patch: {
      posted_date?: string;
      merchant_raw?: string;
      amount?: number;
      category?: string | null;
      needs_review?: boolean;
      is_split?: boolean;
      my_split_amount?: number | null;
    }
  ) {
    if (!importDetail) return;
    setSavingTransactionId(transactionId);
    setError(null);
    try {
      await api.patchTransaction(transactionId, patch);
      await refreshImportDetail(importDetail.id);
      setMessage(`Updated transaction #${transactionId}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update staged transaction.");
    } finally {
      setSavingTransactionId(null);
    }
  }

  return (
    <section className="stack-lg">
      <article className="card">
        <h2>Import Statements</h2>
        <p>Upload CSV or PDF statements from Apple, Discover, or bank exports.</p>
        <form onSubmit={handleUpload} className="inline-form">
          <input type="file" accept=".csv,.pdf" onChange={(event) => setFile(event.target.files?.[0] ?? null)} />
          <input
            placeholder="Source hint (optional)"
            value={sourceHint}
            onChange={(event) => setSourceHint(event.target.value)}
          />
          <button disabled={!file || loading}>{loading ? "Processing..." : "Upload"}</button>
        </form>
        {message ? <p className="success-text">{message}</p> : null}
        {error ? <p className="error-text">{error}</p> : null}
      </article>

      {importDetail ? (
        <article className="card">
          <h3>Batch #{importDetail.id}</h3>
          <p>
            Parsed: {importDetail.parsed_count} | Deduped: {importDetail.deduped_count} | Flagged:{" "}
            {importDetail.flagged_count}
          </p>
          {importDetail.warnings.length ? (
            <div>
              {importDetail.warnings.map((warning, index) => (
                <p key={index} className="error-text">
                  {warning}
                </p>
              ))}
            </div>
          ) : null}
          <button onClick={handleCommit} disabled={loading || importDetail.transactions.length === 0}>
            Commit Approved Transactions
          </button>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Merchant</th>
                  <th>Amount</th>
                  <th>Category</th>
                  <th>Split</th>
                  <th>My Split</th>
                  <th>Ready</th>
                </tr>
              </thead>
              <tbody>
                {importDetail.transactions.map((transaction) => (
                  <tr key={transaction.id}>
                    <td>
                      <input
                        type="date"
                        defaultValue={transaction.posted_date}
                        disabled={loading || savingTransactionId === transaction.id}
                        onBlur={(event) => {
                          const postedDate = event.target.value;
                          if (postedDate && postedDate !== transaction.posted_date) {
                            void patchStagedTransaction(transaction.id, { posted_date: postedDate });
                          }
                        }}
                      />
                    </td>
                    <td>
                      <input
                        defaultValue={transaction.merchant_raw}
                        disabled={loading || savingTransactionId === transaction.id}
                        onBlur={(event) => {
                          const merchantRaw = event.target.value.trim();
                          if (merchantRaw && merchantRaw !== transaction.merchant_raw) {
                            void patchStagedTransaction(transaction.id, { merchant_raw: merchantRaw });
                          }
                        }}
                      />
                    </td>
                    <td>
                      <input
                        type="number"
                        step="0.01"
                        defaultValue={transaction.amount.toFixed(2)}
                        disabled={loading || savingTransactionId === transaction.id}
                        onBlur={(event) => {
                          const parsedAmount = Number(event.target.value);
                          if (!Number.isFinite(parsedAmount)) {
                            setError(`Invalid amount for transaction #${transaction.id}.`);
                            return;
                          }
                          if (Math.abs(parsedAmount - transaction.amount) > 0.0001) {
                            void patchStagedTransaction(transaction.id, { amount: parsedAmount });
                          }
                        }}
                      />
                    </td>
                    <td>
                      <input
                        defaultValue={transaction.category ?? ""}
                        placeholder="uncategorized"
                        disabled={loading || savingTransactionId === transaction.id}
                        onBlur={(event) => {
                          const category = event.target.value.trim();
                          const normalized = category === "" ? null : category;
                          if ((transaction.category ?? null) !== normalized) {
                            void patchStagedTransaction(transaction.id, { category: normalized });
                          }
                        }}
                      />
                    </td>
                    <td>
                      <label>
                        <input
                          type="checkbox"
                          checked={transaction.is_split}
                          disabled={
                            loading ||
                            savingTransactionId === transaction.id ||
                            (transaction.amount >= 0 && !transaction.is_split)
                          }
                          onChange={(event) => {
                            const split = event.target.checked;
                            if (split) {
                              if (transaction.amount >= 0) {
                                setError(
                                  `Transaction #${transaction.id} is income. Split can only be enabled for expenses.`
                                );
                                return;
                              }
                              void patchStagedTransaction(transaction.id, {
                                is_split: true,
                                my_split_amount: Math.abs(transaction.amount),
                              });
                              return;
                            }
                            void patchStagedTransaction(transaction.id, {
                              is_split: false,
                              my_split_amount: null,
                            });
                          }}
                        />
                        {transaction.is_split ? "Split" : "No"}
                      </label>
                    </td>
                    <td>
                      <input
                        type="number"
                        step="0.01"
                        min="0.01"
                        defaultValue={
                          transaction.my_split_amount !== null
                            ? transaction.my_split_amount.toFixed(2)
                            : ""
                        }
                        placeholder={transaction.is_split ? "Required" : "--"}
                        disabled={
                          loading || savingTransactionId === transaction.id || !transaction.is_split
                        }
                        onBlur={(event) => {
                          if (!transaction.is_split) {
                            return;
                          }
                          const rawValue = event.target.value.trim();
                          if (rawValue === "") {
                            setError(`My split is required for transaction #${transaction.id}.`);
                            return;
                          }
                          const parsedSplit = Number(rawValue);
                          if (!Number.isFinite(parsedSplit) || parsedSplit <= 0) {
                            setError(
                              `My split must be a positive amount for transaction #${transaction.id}.`
                            );
                            return;
                          }
                          if (parsedSplit - Math.abs(transaction.amount) > 0.0001) {
                            setError(
                              `My split cannot exceed expense amount for transaction #${transaction.id}.`
                            );
                            return;
                          }
                          if (
                            transaction.my_split_amount === null ||
                            Math.abs(parsedSplit - transaction.my_split_amount) > 0.0001
                          ) {
                            void patchStagedTransaction(transaction.id, {
                              my_split_amount: parsedSplit,
                            });
                          }
                        }}
                      />
                    </td>
                    <td>
                      <label>
                        <input
                          type="checkbox"
                          checked={!transaction.needs_review}
                          disabled={loading || savingTransactionId === transaction.id}
                          onChange={(event) => {
                            const ready = event.target.checked;
                            void patchStagedTransaction(transaction.id, { needs_review: !ready });
                          }}
                        />
                        {!transaction.needs_review ? "Ready" : "Needs Review"}
                      </label>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </article>
      ) : null}
    </section>
  );
}
