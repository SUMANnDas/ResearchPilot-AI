"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  ArrowRight,
  BookOpen,
  FileText,
  Globe,
  Layers,
  Loader2,
  Sparkles,
} from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { researchApi } from "@/services/api";
import type {
  DocumentRecord,
  SessionSummary,
  UsageResponse,
} from "@/types/api";

const QUICK_MODES = [
  {
    href: "/research?mode=web",
    title: "Web Research",
    description: "Search live web sources and compile a cited report.",
    icon: Globe,
  },
  {
    href: "/research?mode=document",
    title: "Document Research",
    description: "Query uploaded PDF, DOCX, and TXT files with page citations.",
    icon: BookOpen,
  },
  {
    href: "/research?mode=combined",
    title: "Combined Research",
    description: "Synthesize documents and web evidence side by side.",
    icon: Layers,
  },
];

function formatRelativeDate(value: string | null): string {
  if (!value) return "—";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return "—";
  return d.toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

export default function DashboardPage() {
  const { accessToken, displayInfo } = useAuth();
  const [sessions, setSessions] = useState<SessionSummary[]>([]);
  const [documents, setDocuments] = useState<DocumentRecord[]>([]);
  const [usage, setUsage] = useState<UsageResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!accessToken) return;
    let active = true;
    Promise.all([
      researchApi.listSessions(accessToken),
      researchApi.listDocuments(accessToken),
      researchApi.getUsage(accessToken),
    ])
      .then(([sess, docs, usg]) => {
        if (!active) return;
        setError(null);
        setSessions(sess);
        setDocuments(docs);
        setUsage(usg);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(
          err instanceof Error
            ? err.message
            : "Could not load dashboard data from the backend."
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [accessToken]);

  const usagePercent = usage
    ? Math.min(
        100,
        Math.round((usage.research_requests / usage.research_limit) * 100)
      )
    : 0;

  return (
    <div className="space-y-8">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
            Welcome back, {displayInfo.name}
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Start a new research run or continue from your saved sessions.
          </p>
        </div>
        <Link
          href="/research"
          className="inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-700 px-4 py-2.5 text-sm font-medium text-white transition-colors hover:bg-indigo-800"
        >
          <Sparkles className="h-4 w-4" aria-hidden="true" />
          New research
        </Link>
      </div>

      {error && (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Real usage & counts */}
      <section className="grid gap-4 sm:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
            Daily research usage
          </p>
          {loading ? (
            <div className="mt-3 h-7 w-20 animate-pulse rounded bg-slate-100" />
          ) : usage ? (
            <>
              <p className="mt-2 text-2xl font-semibold text-slate-900">
                {usage.research_requests} / {usage.research_limit}
              </p>
              <div className="mt-3 h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
                <div
                  className="h-full rounded-full bg-indigo-700 transition-all"
                  style={{ width: `${usagePercent}%` }}
                />
              </div>
              <p className="mt-1.5 text-xs text-slate-500">
                {usage.remaining_requests} remaining today
              </p>
            </>
          ) : (
            <p className="mt-2 text-sm text-slate-500">Unavailable</p>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
            Saved sessions
          </p>
          {loading ? (
            <div className="mt-3 h-7 w-12 animate-pulse rounded bg-slate-100" />
          ) : (
            <>
              <p className="mt-2 text-2xl font-semibold text-slate-900">
                {sessions.length}
              </p>
              <Link
                href="/history"
                className="mt-3 inline-flex items-center gap-1 text-xs font-medium text-indigo-700 hover:text-indigo-800"
              >
                View history
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
            Indexed documents
          </p>
          {loading ? (
            <div className="mt-3 h-7 w-12 animate-pulse rounded bg-slate-100" />
          ) : (
            <>
              <p className="mt-2 text-2xl font-semibold text-slate-900">
                {
                  documents.filter((d) => d.processing_status === "ready")
                    .length
                }
              </p>
              <Link
                href="/documents"
                className="mt-3 inline-flex items-center gap-1 text-xs font-medium text-indigo-700 hover:text-indigo-800"
              >
                Manage library
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </>
          )}
        </div>
      </section>

      {/* Quick research modes */}
      <section>
        <h2 className="text-base font-semibold text-slate-900">
          Choose a research mode
        </h2>
        <div className="mt-3 grid gap-4 md:grid-cols-3">
          {QUICK_MODES.map(({ href, title, description, icon: Icon }) => (
            <Link
              key={href}
              href={href}
              className="group rounded-xl border border-slate-200 bg-white p-5 transition-colors hover:border-indigo-300 hover:bg-indigo-50/20"
            >
              <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-50 text-indigo-700">
                <Icon className="h-4.5 w-4.5" aria-hidden="true" />
              </div>
              <h3 className="mt-3.5 text-sm font-semibold text-slate-900 group-hover:text-indigo-800">
                {title}
              </h3>
              <p className="mt-1 text-xs leading-relaxed text-slate-600">
                {description}
              </p>
            </Link>
          ))}
        </div>
      </section>

      {/* Recent sessions & documents */}
      <section className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white">
          <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3.5">
            <h2 className="text-sm font-semibold text-slate-900">
              Recent research sessions
            </h2>
            <Link
              href="/history"
              className="text-xs font-medium text-indigo-700 hover:text-indigo-800"
            >
              See all
            </Link>
          </div>
          {loading ? (
            <div className="flex items-center justify-center p-8 text-sm text-slate-500">
              <Loader2 className="mr-2 h-4 w-4 animate-spin" /> Loading...
            </div>
          ) : sessions.length === 0 ? (
            <div className="p-6 text-center">
              <p className="text-sm text-slate-600">No research sessions yet.</p>
              <Link
                href="/research"
                className="mt-3 inline-flex text-xs font-medium text-indigo-700 hover:text-indigo-800"
              >
                Run your first research report
              </Link>
            </div>
          ) : (
            <ul className="divide-y divide-slate-100">
              {sessions.slice(0, 5).map((s) => (
                <li key={s.id}>
                  <Link
                    href={`/research?session=${s.id}`}
                    className="flex items-center justify-between gap-3 px-5 py-3 hover:bg-slate-50"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-slate-900">
                        {s.title}
                      </p>
                      <p className="mt-0.5 text-xs capitalize text-slate-500">
                        {s.research_mode} research
                      </p>
                    </div>
                    <span className="shrink-0 text-xs text-slate-400">
                      {formatRelativeDate(s.updated_at || s.created_at)}
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white">
          <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3.5">
            <h2 className="text-sm font-semibold text-slate-900">
              Uploaded documents
            </h2>
            <Link
              href="/documents"
              className="text-xs font-medium text-indigo-700 hover:text-indigo-800"
            >
              Manage
            </Link>
          </div>
          {loading ? (
            <div className="flex items-center justify-center p-8 text-sm text-slate-500">
              <Loader2 className="mr-2 h-4 w-4 animate-spin" /> Loading...
            </div>
          ) : documents.length === 0 ? (
            <div className="p-6 text-center">
              <p className="text-sm text-slate-600">No documents uploaded yet.</p>
              <Link
                href="/documents"
                className="mt-3 inline-flex text-xs font-medium text-indigo-700 hover:text-indigo-800"
              >
                Upload a PDF, DOCX, or TXT file
              </Link>
            </div>
          ) : (
            <ul className="divide-y divide-slate-100">
              {documents.slice(0, 5).map((doc) => (
                <li
                  key={doc.id}
                  className="flex items-center justify-between gap-3 px-5 py-3"
                >
                  <div className="flex min-w-0 items-center gap-2.5">
                    <FileText className="h-4 w-4 shrink-0 text-slate-400" />
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-slate-900">
                        {doc.original_filename}
                      </p>
                      <p className="text-xs text-slate-500">
                        {doc.chunk_count} chunks
                      </p>
                    </div>
                  </div>
                  <span
                    className={`shrink-0 rounded-full px-2 py-0.5 text-[11px] font-medium capitalize ${
                      doc.processing_status === "ready"
                        ? "bg-emerald-50 text-emerald-700"
                        : doc.processing_status === "failed"
                          ? "bg-red-50 text-red-700"
                          : "bg-amber-50 text-amber-700"
                    }`}
                  >
                    {doc.processing_status}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </section>
    </div>
  );
}
