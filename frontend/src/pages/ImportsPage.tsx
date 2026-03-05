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
                  <th>Review</th>
                </tr>
              </thead>
              <tbody>
                {importDetail.transactions.map((transaction) => (
                  <tr key={transaction.id}>
                    <td>{transaction.posted_date}</td>
                    <td>{transaction.merchant_raw}</td>
                    <td>${transaction.amount.toFixed(2)}</td>
                    <td>{transaction.needs_review ? "Needs Review" : "Ready"}</td>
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
