"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  ExternalLink,
  History,
  Loader2,
  Search,
  Trash2,
} from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { researchApi } from "@/services/api";
import type { SessionSummary } from "@/types/api";

export default function HistoryPage() {
  const { accessToken } = useAuth();
  const [sessions, setSessions] = useState<SessionSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [modeFilter, setModeFilter] = useState("all");
  const [error, setError] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState<SessionSummary | null>(
    null
  );
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    if (!accessToken) return;
    let active = true;
    researchApi
      .listSessions(accessToken)
      .then((list) => {
        if (!active) return;
        setError(null);
        setSessions(list);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(
          err instanceof Error
            ? err.message
            : "Could not load your research history."
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [accessToken]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return sessions.filter((s) => {
      const matchesMode = modeFilter === "all" || s.research_mode === modeFilter;
      const matchesSearch = !q || s.title.toLowerCase().includes(q);
      return matchesMode && matchesSearch;
    });
  }, [sessions, search, modeFilter]);

  async function handleDelete() {
    if (!accessToken || !confirmDelete) return;
    setDeleting(true);
    setError(null);
    try {
      await researchApi.deleteSession(accessToken, confirmDelete.id);
      setSessions((prev) => prev.filter((s) => s.id !== confirmDelete.id));
      setConfirmDelete(null);
    } catch (err: unknown) {
      setError(
        err instanceof Error ? err.message : "Could not delete session."
      );
    } finally {
      setDeleting(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
          Research History
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Reopen, export, or ask follow-up questions on your saved research
          reports.
        </p>
      </div>

      {error && (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="flex flex-col gap-3 sm:flex-row">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search saved research reports..."
            className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm text-slate-900 focus:border-indigo-600 focus:outline-none focus:ring-2 focus:ring-indigo-100"
          />
        </div>
        <select
          value={modeFilter}
          onChange={(e) => setModeFilter(e.target.value)}
          aria-label="Filter by mode"
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-700 focus:border-indigo-600 focus:outline-none"
        >
          <option value="all">All modes</option>
          <option value="web">Web</option>
          <option value="document">Document</option>
          <option value="combined">Combined</option>
        </select>
      </div>

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
        {loading ? (
          <div className="flex items-center justify-center p-10 text-sm text-slate-500">
            <Loader2 className="mr-2 h-4 w-4 animate-spin text-indigo-700" />
            Loading history...
          </div>
        ) : filtered.length === 0 ? (
          <div className="p-10 text-center">
            <History className="mx-auto h-8 w-8 text-slate-300" />
            <p className="mt-3 text-sm font-medium text-slate-700">
              {sessions.length === 0
                ? "No saved sessions yet"
                : "No sessions match your search"}
            </p>
            <Link
              href="/research"
              className="mt-3 inline-flex text-xs font-medium text-indigo-700 hover:text-indigo-800"
            >
              Start a new research run
            </Link>
          </div>
        ) : (
          <ul className="divide-y divide-slate-100">
            {filtered.map((s) => (
              <li
                key={s.id}
                className="flex flex-col gap-3 px-5 py-4 hover:bg-slate-50/70 sm:flex-row sm:items-center sm:justify-between"
              >
                <div className="min-w-0">
                  <Link
                    href={`/research?session=${s.id}`}
                    className="block truncate text-sm font-semibold text-slate-900 hover:text-indigo-700"
                  >
                    {s.title}
                  </Link>
                  <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-slate-500">
                    <span className="rounded bg-slate-100 px-2 py-0.5 font-medium capitalize text-slate-700">
                      {s.research_mode}
                    </span>
                    <span className="capitalize">{s.status}</span>
                    {s.updated_at && (
                      <span>
                        {new Date(s.updated_at).toLocaleDateString(undefined, {
                          month: "short",
                          day: "numeric",
                          year: "numeric",
                        })}
                      </span>
                    )}
                  </div>
                </div>
                <div className="flex shrink-0 items-center gap-2">
                  <Link
                    href={`/research?session=${s.id}`}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    Open
                    <ExternalLink className="h-3.5 w-3.5" />
                  </Link>
                  <button
                    type="button"
                    onClick={() => setConfirmDelete(s)}
                    aria-label={`Delete ${s.title}`}
                    className="rounded-lg p-1.5 text-slate-400 hover:bg-red-50 hover:text-red-600"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>

      {confirmDelete && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 px-4"
        >
          <div className="w-full max-w-sm rounded-xl border border-slate-200 bg-white p-6 shadow-xl">
            <h2 className="text-base font-semibold text-slate-900">
              Delete research session?
            </h2>
            <p className="mt-2 text-sm text-slate-600">
              This will permanently delete{" "}
              <strong className="text-slate-900">{confirmDelete.title}</strong>,
              its saved report, and follow-up conversation.
            </p>
            <div className="mt-5 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setConfirmDelete(null)}
                disabled={deleting}
                className="rounded-lg border border-slate-300 px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleDelete}
                disabled={deleting}
                className="inline-flex items-center gap-1.5 rounded-lg bg-red-600 px-3.5 py-2 text-sm font-medium text-white hover:bg-red-700 disabled:opacity-60"
              >
                {deleting && <Loader2 className="h-4 w-4 animate-spin" />}
                Delete
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
