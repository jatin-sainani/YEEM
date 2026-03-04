import { FormEvent, useEffect, useState } from "react";

import { api } from "../api";
import type { SplitDraft } from "../types";

type ParsedParticipant = {
  name: string;
  splitwise_user_id?: string;
  is_self?: boolean;
};

function parseParticipants(input: string): ParsedParticipant[] {
  return input
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line) => {
      const [name, splitwiseUserId, isSelf] = line.split(",").map((value) => value.trim());
      return {
        name,
        splitwise_user_id: splitwiseUserId || undefined,
        is_self: isSelf === "true",
      };
    });
}

function parseTransactionIds(input: string): number[] | undefined {
  const ids = input
    .split(",")
    .map((value) => value.trim())
    .filter(Boolean)
    .map((value) => Number(value))
    .filter((value) => !Number.isNaN(value));
  return ids.length ? ids : undefined;
}

export function SplitsPage() {
  const [drafts, setDrafts] = useState<SplitDraft[]>([]);
  const [groupId, setGroupId] = useState("default");
  const [participantInput, setParticipantInput] = useState("Me,,true\nRoommate A,,false\nRoommate B,,false");
  const [transactionIds, setTransactionIds] = useState("");
  const [splitwiseToken, setSplitwiseToken] = useState("");
  const [syncGroupId, setSyncGroupId] = useState("default");
  const [selfUserId, setSelfUserId] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function loadDrafts() {
    try {
      const result = await api.listDrafts();
      setDrafts(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load drafts.");
    }
  }

  useEffect(() => {
    void loadDrafts();
  }, []);

  async function handleGenerate(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    setMessage(null);
    try {
      const generated = await api.generateDrafts({
        group_id: groupId,
        transaction_ids: parseTransactionIds(transactionIds),
        participants: parseParticipants(participantInput),
      });
      setDrafts(generated);
      setMessage(`Generated ${generated.length} draft(s).`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate drafts.");
    } finally {
      setLoading(false);
    }
  }

  async function handlePush(draftId: number) {
    setError(null);
    try {
      const response = await api.pushDraft(draftId);
      setMessage(`Draft #${response.draft_id} pushed (expense id: ${response.splitwise_expense_id}).`);
      await loadDrafts();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to push draft.");
    }
  }

  async function handleSetToken(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setMessage(null);
    try {
      await api.setSplitwiseToken(splitwiseToken);
      setMessage("Splitwise token saved in keychain.");
      setSplitwiseToken("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to set token.");
    }
  }

  async function handleSync(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setMessage(null);
    try {
      const response = await api.syncSplitwise(syncGroupId, selfUserId || undefined);
      setMessage(`Imported ${response.inserted_count} Splitwise expense(s).`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to sync Splitwise.");
    }
  }

  return (
    <section className="stack-lg">
      <article className="card">
        <h2>Split Draft Generation</h2>
        <form onSubmit={handleGenerate} className="stack-sm">
          <label>
            Group ID
            <input value={groupId} onChange={(event) => setGroupId(event.target.value)} required />
          </label>
          <label>
            Transaction IDs (optional, comma-separated)
            <input
              value={transactionIds}
              onChange={(event) => setTransactionIds(event.target.value)}
              placeholder="12,15,18"
            />
          </label>
          <label>
            Participants (`name,splitwise_user_id,is_self`)
            <textarea
              rows={4}
              value={participantInput}
              onChange={(event) => setParticipantInput(event.target.value)}
            />
          </label>
          <button disabled={loading}>{loading ? "Generating..." : "Generate Drafts"}</button>
        </form>
      </article>

      <article className="card">
        <h3>Splitwise Settings</h3>
        <form onSubmit={handleSetToken} className="inline-form">
          <input
            placeholder="Splitwise API token"
            value={splitwiseToken}
            onChange={(event) => setSplitwiseToken(event.target.value)}
            required
          />
          <button>Save Token</button>
        </form>
        <form onSubmit={handleSync} className="inline-form">
          <input value={syncGroupId} onChange={(event) => setSyncGroupId(event.target.value)} placeholder="Group ID" required />
          <input value={selfUserId} onChange={(event) => setSelfUserId(event.target.value)} placeholder="Self user id (optional)" />
          <button>Sync Splitwise</button>
        </form>
      </article>

      {message ? <p className="success-text">{message}</p> : null}
      {error ? <p className="error-text">{error}</p> : null}

      <article className="card">
        <h3>Drafts</h3>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Transaction</th>
                <th>Mode</th>
                <th>Total</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {drafts.map((draft) => (
                <tr key={draft.id}>
                  <td>{draft.id}</td>
                  <td>{draft.transaction_id}</td>
                  <td>{draft.mode}</td>
                  <td>${draft.total_amount.toFixed(2)}</td>
                  <td>{draft.status}</td>
                  <td>
                    <button disabled={draft.status === "pushed"} onClick={() => handlePush(draft.id)}>
                      Push
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </article>
    </section>
  );
}

