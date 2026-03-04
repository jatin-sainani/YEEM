import { FormEvent, useEffect, useState } from "react";

import { api } from "../api";
import type { Transaction } from "../types";

export function TransactionsPage() {
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [categoryFilter, setCategoryFilter] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function loadTransactions() {
    setLoading(true);
    setError(null);
    try {
      const list = await api.listTransactions({
        category: categoryFilter || undefined,
      });
      setTransactions(list);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load transactions.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadTransactions();
  }, [categoryFilter]);

  async function updateCategory(transactionId: number, category: string) {
    try {
      const updated = await api.patchTransaction(transactionId, { category, save_category_rule: true });
      setTransactions((previous) => previous.map((item) => (item.id === transactionId ? updated : item)));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update transaction.");
    }
  }

  async function handleFilter(event: FormEvent) {
    event.preventDefault();
    await loadTransactions();
  }

  return (
    <section className="stack-lg">
      <article className="card">
        <h2>Transactions</h2>
        <form onSubmit={handleFilter} className="inline-form">
          <input
            placeholder="Filter by category"
            value={categoryFilter}
            onChange={(event) => setCategoryFilter(event.target.value)}
          />
          <button disabled={loading}>{loading ? "Loading..." : "Refresh"}</button>
        </form>
        {error ? <p className="error-text">{error}</p> : null}
      </article>
      <article className="card">
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>Merchant</th>
                <th>Amount</th>
                <th>Category</th>
                <th>Origin</th>
              </tr>
            </thead>
            <tbody>
              {transactions.map((transaction) => (
                <tr key={transaction.id}>
                  <td>{transaction.posted_date}</td>
                  <td>{transaction.merchant_raw}</td>
                  <td>${transaction.amount.toFixed(2)}</td>
                  <td>
                    <input
                      defaultValue={transaction.category ?? ""}
                      onBlur={(event) => updateCategory(transaction.id, event.target.value)}
                    />
                  </td>
                  <td>{transaction.payment_origin}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </article>
    </section>
  );
}

