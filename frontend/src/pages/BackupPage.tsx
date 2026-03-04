import { FormEvent, useState } from "react";

import { api } from "../api";

export function BackupPage() {
  const [exportPassphrase, setExportPassphrase] = useState("");
  const [restorePath, setRestorePath] = useState("");
  const [restorePassphrase, setRestorePassphrase] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleExport(event: FormEvent) {
    event.preventDefault();
    setMessage(null);
    setError(null);
    try {
      const response = await api.exportBackup(exportPassphrase);
      setMessage(`Backup created at: ${response.backup_path}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Backup export failed.");
    }
  }

  async function handleRestore(event: FormEvent) {
    event.preventDefault();
    setMessage(null);
    setError(null);
    try {
      const response = await api.restoreBackup(restorePath, restorePassphrase);
      setMessage(response.restored ? "Backup restored successfully." : "Restore did not complete.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Backup restore failed.");
    }
  }

  return (
    <section className="stack-lg">
      <article className="card">
        <h2>Encrypted Backup</h2>
        <form onSubmit={handleExport} className="inline-form">
          <input
            type="password"
            placeholder="Export passphrase"
            value={exportPassphrase}
            onChange={(event) => setExportPassphrase(event.target.value)}
            required
          />
          <button>Create Backup</button>
        </form>
      </article>
      <article className="card">
        <h2>Restore Backup</h2>
        <form onSubmit={handleRestore} className="stack-sm">
          <input
            placeholder="Backup path"
            value={restorePath}
            onChange={(event) => setRestorePath(event.target.value)}
            required
          />
          <input
            type="password"
            placeholder="Restore passphrase"
            value={restorePassphrase}
            onChange={(event) => setRestorePassphrase(event.target.value)}
            required
          />
          <button>Restore</button>
        </form>
      </article>
      {message ? <p className="success-text">{message}</p> : null}
      {error ? <p className="error-text">{error}</p> : null}
    </section>
  );
}

