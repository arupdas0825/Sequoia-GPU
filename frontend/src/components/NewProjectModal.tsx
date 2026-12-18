import { FormEvent, useState } from "react";
import { api } from "../services/api";
import { Wedding } from "../types";
import { Dialog } from "./Dialog";

interface NewProjectModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: (project: Wedding) => void;
}

export function NewProjectModal({
  isOpen,
  onClose,
  onSuccess,
}: NewProjectModalProps) {
  const [name, setName] = useState("");
  const [date, setDate] = useState("");
  const [busy, wait] = useState(false);
  const [error, fail] = useState("");
  if (!isOpen) return null;
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!name.trim() || busy) return;
    wait(true);
    fail("");
    try {
      const p = await api.createWedding(name.trim(), date);
      setName("");
      setDate("");
      onSuccess(p);
      onClose();
    } catch (e) {
      fail((e as Error).message);
    } finally {
      wait(false);
    }
  };
  return (
    <Dialog title="New Project" close={() => !busy && onClose()}>
      <form onSubmit={submit} className="grid gap-5">
        <label className="grid gap-2">
          Project name
          <input
            id="event-name-input"
            className="search"
            required
            autoFocus
            maxLength={255}
            placeholder="e.g. Spring portraits"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
        </label>
        <label className="grid gap-2">
          Event date (optional)
          <input
            type="date"
            className="search"
            value={date}
            onChange={(e) => setDate(e.target.value)}
          />
        </label>
        {error && <p role="alert">{error}</p>}
        <div className="actions justify-end">
          <button
            type="button"
            className="secondary"
            disabled={busy}
            onClick={onClose}
          >
            Cancel
          </button>
          <button
            className="primary"
            disabled={busy || !name.trim()}
            type="submit"
          >
            {busy ? "Creating…" : "Create Project"}
          </button>
        </div>
      </form>
    </Dialog>
  );
}
