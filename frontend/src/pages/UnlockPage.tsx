import { FormEvent, useState } from "react";

import { api } from "../api";

type Props = {
  onUnlocked: (token: string) => void;
};

export function UnlockPage({ onUnlocked }: Props) {
  const [pin, setPin] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const response = await api.unlock(pin);
      onUnlocked(response.session_token);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to unlock.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="auth-shell">
      <section className="card auth-card">
        <h2>Unlock YEEM</h2>
        <p>Enter your PIN to access local secure expense data.</p>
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
          {error ? <p className="error-text">{error}</p> : null}
          <button disabled={loading}>{loading ? "Unlocking..." : "Unlock"}</button>
        </form>
      </section>
    </main>
  );
}

