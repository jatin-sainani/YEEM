import { FormEvent, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { api } from "../api";
import type { MonthlyReport } from "../types";

function defaultMonth() {
  return new Date().toISOString().slice(0, 7);
}

export function ReportsPage() {
  const [month, setMonth] = useState(defaultMonth());
  const [report, setReport] = useState<MonthlyReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function loadReport(event: FormEvent) {
    event.preventDefault();
    setError(null);
    try {
      const payload = await api.monthlyReport(month);
      setReport(payload);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load report.");
    }
  }

  return (
    <section className="stack-lg">
      <article className="card">
        <h2>Monthly Report</h2>
        <form onSubmit={loadReport} className="inline-form">
          <input value={month} onChange={(event) => setMonth(event.target.value)} placeholder="YYYY-MM" />
          <button>Load</button>
        </form>
        {error ? <p className="error-text">{error}</p> : null}
      </article>
      {report ? (
        <article className="card">
          <h3>{report.month} Summary</h3>
          <p>Direct: ${report.total_direct.toFixed(2)}</p>
          <p>Others-paid: ${report.total_others.toFixed(2)}</p>
          <p>Total consumption: ${report.total_consumption.toFixed(2)}</p>
          <div style={{ height: 320 }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={report.by_category}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="category" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="amount" fill="#ff6b35" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </article>
      ) : null}
    </section>
  );
}

