import { useEffect, useMemo, useState } from "react";

import { api } from "../api";
import type { MonthlyReport } from "../types";

function currentMonth() {
  return new Date().toISOString().slice(0, 7);
}

export function DashboardPage() {
  const [report, setReport] = useState<MonthlyReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  const month = useMemo(() => currentMonth(), []);

  useEffect(() => {
    api
      .monthlyReport(month)
      .then(setReport)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load report."));
  }, [month]);

  return (
    <section className="dashboard-grid">
      <article className="card">
        <h2>Month</h2>
        <p>{month}</p>
      </article>
      <article className="card">
        <h2>Total Direct</h2>
        <p>${report?.total_direct.toFixed(2) ?? "0.00"}</p>
      </article>
      <article className="card">
        <h2>Total Others-Paid</h2>
        <p>${report?.total_others.toFixed(2) ?? "0.00"}</p>
      </article>
      <article className="card">
        <h2>Total Consumption</h2>
        <p>${report?.total_consumption.toFixed(2) ?? "0.00"}</p>
      </article>
      {error ? (
        <article className="card">
          <p className="error-text">{error}</p>
        </article>
      ) : null}
    </section>
  );
}

