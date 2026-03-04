import { useEffect, useState } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";

import { api } from "./api";
import { Nav } from "./components/Nav";
import { BackupPage } from "./pages/BackupPage";
import { DashboardPage } from "./pages/DashboardPage";
import { ImportsPage } from "./pages/ImportsPage";
import { ReportsPage } from "./pages/ReportsPage";
import { SetupPinPage } from "./pages/SetupPinPage";
import { SplitsPage } from "./pages/SplitsPage";
import { TransactionsPage } from "./pages/TransactionsPage";
import { UnlockPage } from "./pages/UnlockPage";

export function App() {
  const [loading, setLoading] = useState(true);
  const [pinConfigured, setPinConfigured] = useState(false);
  const [sessionToken, setSessionToken] = useState<string | null>(localStorage.getItem("yeem_session_token"));
  const [statusError, setStatusError] = useState<string | null>(null);

  useEffect(() => {
    const token = localStorage.getItem("yeem_session_token") ?? undefined;
    api
      .authStatus(token)
      .then((status) => {
        setPinConfigured(status.pin_configured);
        if (!status.session_valid) {
          localStorage.removeItem("yeem_session_token");
          setSessionToken(null);
        }
      })
      .catch((err) => {
        setStatusError(err instanceof Error ? err.message : "Failed to load auth status.");
      })
      .finally(() => setLoading(false));
  }, []);

  function handleConfigured() {
    setPinConfigured(true);
  }

  function handleUnlocked(token: string) {
    localStorage.setItem("yeem_session_token", token);
    setSessionToken(token);
  }

  function handleLogout() {
    localStorage.removeItem("yeem_session_token");
    setSessionToken(null);
  }

  if (loading) {
    return <main className="auth-shell">Loading YEEM...</main>;
  }

  if (statusError) {
    return (
      <main className="auth-shell">
        <section className="card auth-card">
          <h2>Connection Error</h2>
          <p className="error-text">{statusError}</p>
          <p>Ensure backend is running at `http://localhost:8000`.</p>
        </section>
      </main>
    );
  }

  if (!pinConfigured) {
    return <SetupPinPage onConfigured={handleConfigured} />;
  }

  if (!sessionToken) {
    return <UnlockPage onUnlocked={handleUnlocked} />;
  }

  return (
    <BrowserRouter>
      <div className="app-shell">
        <Nav onLogout={handleLogout} />
        <main className="content-shell">
          <Routes>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/imports" element={<ImportsPage />} />
            <Route path="/transactions" element={<TransactionsPage />} />
            <Route path="/splits" element={<SplitsPage />} />
            <Route path="/reports" element={<ReportsPage />} />
            <Route path="/backup" element={<BackupPage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}

