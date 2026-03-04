import { FormEvent, useState } from "react";

import { api } from "../api";

type Props = {
  onConfigured: () => void;
};

export function SetupPinPage({ onConfigured }: Props) {
  const [pin, setPin] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (pin.length !== 6 || !/^\d{6}$/.test(pin)) {
      setError("PIN must be exactly 6 digits.");
      return;
    }
    if (pin !== confirm) {
      setError("PIN and confirmation must match.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      await api.setupPin(pin);
      onConfigured();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to set PIN.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="auth-shell">
      <section className="card auth-card">
        <h2>Secure YEEM Setup</h2>
        <p>Create your 6-digit PIN to unlock local encrypted expense data.</p>
        <form onSubmit={handleSubmit}>
          <label>
            PIN
            <input
              value={pin}
              onChange={(event) => setPin(event.target.value)}
              maxLength={6}
              inputMode="numeric"
              autoComplete="off"
              required
            />
          </label>
          <label>
            Confirm PIN
            <input
              value={confirm}
              onChange={(event) => setConfirm(event.target.value)}
              maxLength={6}
              inputMode="numeric"
              autoComplete="off"
              required
            />
          </label>
          {error ? <p className="error-text">{error}</p> : null}
          <button disabled={loading}>{loading ? "Saving..." : "Create PIN"}</button>
        </form>
      </section>
    </main>
  );
}

