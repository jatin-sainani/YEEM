import { FormEvent, useEffect, useMemo, useState } from "react";

import { api } from "../api";
import type { Transaction } from "../types";

type TransactionDraft = {
  posted_date: string;
  merchant_raw: string;
  amount: string;
  category: string;
  payment_origin: "direct" | "others";
  needs_review: boolean;
  is_split: boolean;
  my_split_amount: string;
};

function toDraft(transaction: Transaction): TransactionDraft {
  return {
    posted_date: transaction.posted_date,
    merchant_raw: transaction.merchant_raw,
    amount: transaction.amount.toFixed(2),
    category: transaction.category ?? "",
    payment_origin: transaction.payment_origin,
    needs_review: transaction.needs_review,
    is_split: transaction.is_split,
    my_split_amount:
      transaction.my_split_amount !== null ? transaction.my_split_amount.toFixed(2) : "",
  };
}

function getIncome(amount: number): number {
  return amount > 0 ? amount : 0;
}

function getExpense(transaction: Transaction): number {
  if (transaction.amount >= 0) {
    return 0;
  }
  if (transaction.is_split && transaction.my_split_amount !== null) {
    return transaction.my_split_amount;
  }
  return Math.abs(transaction.amount);
}

function formatCurrency(value: number): string {
  return `$${value.toFixed(2)}`;
}

export function TransactionsPage() {
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [categoryFilter, setCategoryFilter] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [draft, setDraft] = useState<TransactionDraft | null>(null);
  const [busyRowId, setBusyRowId] = useState<number | null>(null);

  const totals = useMemo(() => {
    const income = transactions.reduce((sum, transaction) => sum + getIncome(transaction.amount), 0);
    const expense = transactions.reduce((sum, transaction) => sum + getExpense(transaction), 0);
    return {
      income,
      expense,
      net: income - expense,
    };
  }, [transactions]);

  async function loadTransactions() {
    setLoading(true);
    setError(null);
    try {
      const list = await api.listTransactions({
        category: categoryFilter || undefined,
      });
      setTransactions(list);
      setEditingId(null);
      setDraft(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load transactions.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadTransactions();
  }, [categoryFilter]);

  function beginEdit(transaction: Transaction) {
    setEditingId(transaction.id);
    setDraft(toDraft(transaction));
    setError(null);
    setMessage(null);
  }

  function cancelEdit() {
    setEditingId(null);
    setDraft(null);
  }

  function updateDraft<K extends keyof TransactionDraft>(key: K, value: TransactionDraft[K]) {
    setDraft((previous) => {
      if (!previous) return previous;
      return { ...previous, [key]: value };
    });
  }

  async function saveEdit(transactionId: number) {
    if (editingId !== transactionId || !draft) return;

    const merchantRaw = draft.merchant_raw.trim();
    const postedDate = draft.posted_date.trim();
    const parsedAmount = Number(draft.amount);
    if (!postedDate) {
      setError("Date is required.");
      return;
    }
    if (!merchantRaw) {
      setError("Merchant is required.");
      return;
    }
    if (!Number.isFinite(parsedAmount)) {
      setError("Amount must be a valid number.");
      return;
    }

    let mySplitAmount: number | null = null;
    if (draft.is_split) {
      if (parsedAmount >= 0) {
        setError("Split can only be enabled for expense transactions.");
        return;
      }
      const splitRaw = draft.my_split_amount.trim();
      if (!splitRaw) {
        setError("My split is required when split is enabled.");
        return;
      }
      const parsedSplit = Number(splitRaw);
      if (!Number.isFinite(parsedSplit) || parsedSplit <= 0) {
        setError("My split must be a positive amount.");
        return;
      }
      if (parsedSplit - Math.abs(parsedAmount) > 0.0001) {
        setError("My split cannot exceed the transaction expense amount.");
        return;
      }
      mySplitAmount = parsedSplit;
    }

    const category = draft.category.trim();
    const normalizedCategory = category === "" ? null : category;
    const previous = transactions.find((item) => item.id === transactionId);
    const saveCategoryRule =
      previous !== undefined &&
      (previous.category ?? null) !== normalizedCategory &&
      normalizedCategory !== null;

    setBusyRowId(transactionId);
    setError(null);
    try {
      const updated = await api.patchTransaction(transactionId, {
        posted_date: postedDate,
        merchant_raw: merchantRaw,
        amount: parsedAmount,
        category: normalizedCategory,
        payment_origin: draft.payment_origin,
        needs_review: draft.needs_review,
        is_split: draft.is_split,
        my_split_amount: draft.is_split ? mySplitAmount : null,
        save_category_rule: saveCategoryRule,
      });
      setTransactions((previousRows) =>
        previousRows.map((item) => (item.id === transactionId ? updated : item))
      );
      cancelEdit();
      setMessage(`Updated transaction #${transactionId}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update transaction.");
    } finally {
      setBusyRowId(null);
    }
  }

  async function deleteTransaction(transactionId: number) {
    const confirmed = window.confirm(
      "Delete this transaction from the Transactions tab? This soft delete cannot be undone from UI."
    );
    if (!confirmed) return;

    setBusyRowId(transactionId);
    setError(null);
    setMessage(null);
    try {
      await api.deleteTransaction(transactionId);
      setTransactions((previousRows) => previousRows.filter((item) => item.id !== transactionId));
      if (editingId === transactionId) {
        cancelEdit();
      }
      setMessage(`Deleted transaction #${transactionId}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete transaction.");
    } finally {
      setBusyRowId(null);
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
        {message ? <p className="success-text">{message}</p> : null}
        {error ? <p className="error-text">{error}</p> : null}
      </article>

      <article className="card">
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>Merchant</th>
                <th>Source</th>
                <th>Income</th>
                <th>Expense</th>
                <th>My Split</th>
                <th>Category</th>
                <th>Origin</th>
                <th>Review</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {transactions.map((transaction) => {
                const income = getIncome(transaction.amount);
                const expense = getExpense(transaction);
                return (
                  <tr key={transaction.id}>
                    {editingId === transaction.id && draft ? (
                      <>
                        <td>
                          <input
                            type="date"
                            value={draft.posted_date}
                            disabled={busyRowId === transaction.id}
                            onChange={(event) => updateDraft("posted_date", event.target.value)}
                          />
                        </td>
                        <td>
                          <input
                            value={draft.merchant_raw}
                            disabled={busyRowId === transaction.id}
                            onChange={(event) => updateDraft("merchant_raw", event.target.value)}
                          />
                        </td>
                        <td>{transaction.source}</td>
                        <td colSpan={2}>
                          <input
                            type="number"
                            step="0.01"
                            value={draft.amount}
                            disabled={busyRowId === transaction.id}
                            onChange={(event) => updateDraft("amount", event.target.value)}
                          />
                        </td>
                        <td className="split-edit-cell">
                          <label className="inline-check">
                            <input
                              type="checkbox"
                              checked={draft.is_split}
                              disabled={busyRowId === transaction.id}
                              onChange={(event) => {
                                const split = event.target.checked;
                                updateDraft("is_split", split);
                                if (!split) {
                                  updateDraft("my_split_amount", "");
                                  return;
                                }
                                const draftAmount = Number(draft.amount);
                                if (
                                  (!draft.my_split_amount || draft.my_split_amount.trim() === "") &&
                                  Number.isFinite(draftAmount) &&
                                  draftAmount < 0
                                ) {
                                  updateDraft(
                                    "my_split_amount",
                                    Math.abs(draftAmount).toFixed(2)
                                  );
                                }
                              }}
                            />
                            Split
                          </label>
                          <input
                            type="number"
                            step="0.01"
                            min="0.01"
                            value={draft.my_split_amount}
                            placeholder={draft.is_split ? "Required" : "--"}
                            disabled={busyRowId === transaction.id || !draft.is_split}
                            onChange={(event) =>
                              updateDraft("my_split_amount", event.target.value)
                            }
                          />
                        </td>
                        <td>
                          <input
                            value={draft.category}
                            placeholder="uncategorized"
                            disabled={busyRowId === transaction.id}
                            onChange={(event) => updateDraft("category", event.target.value)}
                          />
                        </td>
                        <td>
                          <select
                            value={draft.payment_origin}
                            disabled={busyRowId === transaction.id}
                            onChange={(event) =>
                              updateDraft(
                                "payment_origin",
                                event.target.value as "direct" | "others"
                              )
                            }
                          >
                            <option value="direct">direct</option>
                            <option value="others">others</option>
                          </select>
                        </td>
                        <td>
                          <label className="inline-check">
                            <input
                              type="checkbox"
                              checked={draft.needs_review}
                              disabled={busyRowId === transaction.id}
                              onChange={(event) =>
                                updateDraft("needs_review", event.target.checked)
                              }
                            />
                            {draft.needs_review ? "Needs Review" : "Ready"}
                          </label>
                        </td>
                        <td>
                          <div className="row-actions">
                            <button
                              onClick={() => saveEdit(transaction.id)}
                              disabled={busyRowId === transaction.id}
                            >
                              Save
                            </button>
                            <button
                              onClick={cancelEdit}
                              className="ghost-btn"
                              disabled={busyRowId === transaction.id}
                            >
                              Cancel
                            </button>
                          </div>
                        </td>
                      </>
                    ) : (
                      <>
                        <td>{transaction.posted_date}</td>
                        <td>{transaction.merchant_raw}</td>
                        <td>{transaction.source}</td>
                        <td className={income > 0 ? "amount-income" : ""}>
                          {income > 0 ? formatCurrency(income) : "-"}
                        </td>
                        <td className={expense > 0 ? "amount-expense" : ""}>
                          {expense > 0 ? formatCurrency(expense) : "-"}
                        </td>
                        <td>
                          {transaction.is_split && transaction.my_split_amount !== null
                            ? formatCurrency(transaction.my_split_amount)
                            : "-"}
                        </td>
                        <td>{transaction.category ?? "uncategorized"}</td>
                        <td>{transaction.payment_origin}</td>
                        <td>{transaction.needs_review ? "Needs Review" : "Ready"}</td>
                        <td>
                          <div className="row-actions">
                            <button
                              onClick={() => beginEdit(transaction)}
                              disabled={loading || busyRowId === transaction.id}
                            >
                              Edit
                            </button>
                            <button
                              onClick={() => deleteTransaction(transaction.id)}
                              className="ghost-btn"
                              disabled={loading || busyRowId === transaction.id}
                            >
                              Delete
                            </button>
                          </div>
                        </td>
                      </>
                    )}
                  </tr>
                );
              })}
            </tbody>
            <tfoot>
              <tr className="table-total-row">
                <td colSpan={3}>Totals</td>
                <td className="amount-income">{formatCurrency(totals.income)}</td>
                <td className="amount-expense">{formatCurrency(totals.expense)}</td>
                <td>Net: {formatCurrency(totals.net)}</td>
                <td colSpan={4}></td>
              </tr>
            </tfoot>
          </table>
        </div>
      </article>
    </section>
  );
}
