"use client";

import { Suspense, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  AlertCircle,
  BookOpen,
  Check,
  CheckCircle2,
  Copy,
  Download,
  ExternalLink,
  FileText,
  Globe,
  Layers,
  Loader2,
  Send,
  Sparkles,
} from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { SafeMarkdown } from "@/components/safe-markdown";
import { researchApi } from "@/services/api";
import type {
  DocumentRecord,
  FollowUpMessage,
  ProgressEvent,
  QualityMetrics,
  ResearchMode,
  ResearchReport,
  SourceItem,
} from "@/types/api";

const MODE_OPTIONS: { value: ResearchMode; label: string; icon: typeof Globe }[] =
  [
    { value: "web", label: "Web Research", icon: Globe },
    { value: "document", label: "Document Research", icon: BookOpen },
    { value: "combined", label: "Combined", icon: Layers },
  ];

function ResearchWorkspaceContent() {
  const searchParams = useSearchParams();
  const { accessToken } = useAuth();

  const initialMode = (searchParams.get("mode") as ResearchMode) || "web";
  const initialSessionId = searchParams.get("session");

  const [query, setQuery] = useState("");
  const [mode, setMode] = useState<ResearchMode>(
    ["web", "document", "combined"].includes(initialMode) ? initialMode : "web"
  );
  const [documents, setDocuments] = useState<DocumentRecord[]>([]);
  const [selectedDocIds, setSelectedDocIds] = useState<string[]>([]);

  const [running, setRunning] = useState(false);
  const [loadingSession, setLoadingSession] = useState(
    Boolean(initialSessionId)
  );
  const [error, setError] = useState<string | null>(null);

  const [sessionId, setSessionId] = useState<string | null>(null);
  const [progressEvents, setProgressEvents] = useState<ProgressEvent[]>([]);
  const [report, setReport] = useState<ResearchReport | null>(null);
  const [sources, setSources] = useState<SourceItem[]>([]);
  const [metrics, setMetrics] = useState<QualityMetrics | null>(null);
  const [messages, setMessages] = useState<FollowUpMessage[]>([]);
  const [activeSourceId, setActiveSourceId] = useState<string | null>(null);

  const [copied, setCopied] = useState(false);
  const [exportingPdf, setExportingPdf] = useState(false);
  const [followUpInput, setFollowUpInput] = useState("");
  const [sendingFollowUp, setSendingFollowUp] = useState(false);

  const readyDocs = useMemo(
    () => documents.filter((d) => d.processing_status === "ready"),
    [documents]
  );
  const validSourceIds = useMemo(
    () => new Set(sources.map((s) => s.id)),
    [sources]
  );

  useEffect(() => {
    if (!accessToken) return;
    researchApi
      .listDocuments(accessToken)
      .then(setDocuments)
      .catch(() => {
        // Non-blocking on initial workspace load.
      });
  }, [accessToken]);

  useEffect(() => {
    if (!accessToken || !initialSessionId) return;
    let active = true;
    researchApi
      .getSession(accessToken, initialSessionId)
      .then((detail) => {
        if (!active) return;
        setError(null);
        setSessionId(detail.session.id);
        setMode(detail.session.research_mode);
        setQuery(detail.session.title);
        setReport(detail.report);
        setSources(detail.sources);
        setMetrics(detail.quality_metrics);
        setMessages(detail.messages);
        setProgressEvents([]);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(
          err instanceof Error
            ? err.message
            : "Could not load the requested session."
        );
      })
      .finally(() => {
        if (active) setLoadingSession(false);
      });
    return () => {
      active = false;
    };
  }, [accessToken, initialSessionId]);

  function toggleDoc(id: string) {
    setSelectedDocIds((prev) => {
      if (prev.includes(id)) return prev.filter((item) => item !== id);
      if (prev.length >= 5) return prev;
      return [...prev, id];
    });
  }

  function handleCitationClick(sourceId: string) {
    setActiveSourceId(sourceId);
    const el = document.getElementById(`source-card-${sourceId}`);
    if (el) el.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  async function handleRunResearch(e: React.FormEvent) {
    e.preventDefault();
    if (!accessToken || running) return;

    const trimmed = query.trim();
    if (trimmed.length < 3) {
      setError("Please enter a research question of at least 3 characters.");
      return;
    }
    if (
      (mode === "document" || mode === "combined") &&
      selectedDocIds.length === 0
    ) {
      setError(
        "Select at least one indexed document for Document or Combined research."
      );
      return;
    }

    setError(null);
    setRunning(true);
    setProgressEvents([]);
    setReport(null);
    setSources([]);
    setMetrics(null);
    setMessages([]);
    setSessionId(null);
    setActiveSourceId(null);

    try {
      await researchApi.streamResearch(
        accessToken,
        {
          query: trimmed,
          mode,
          document_ids: mode === "web" ? [] : selectedDocIds,
        },
        {
          onProgress: (event) => {
            setProgressEvents((prev) => [...prev, event]);
          },
          onResult: (result) => {
            setSessionId(result.session_id);
            setReport(result.report);
            setSources(result.sources);
            setMetrics(result.quality_metrics);
            setProgressEvents(result.progress_events);
          },
          onError: (msg) => {
            setError(msg);
          },
        }
      );
    } catch (err: unknown) {
      setError(
        err instanceof Error ? err.message : "Research workflow failed."
      );
    } finally {
      setRunning(false);
    }
  }

  async function handleCopyMarkdown() {
    if (!report?.markdown) return;
    await navigator.clipboard.writeText(report.markdown);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  }

  async function handleExportPdf() {
    if (!accessToken || !sessionId || !report) return;
    setExportingPdf(true);
    setError(null);
    try {
      await researchApi.downloadReportPdf(accessToken, sessionId, report.title);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "PDF export failed.");
    } finally {
      setExportingPdf(false);
    }
  }

  async function handleFollowUp(questionText?: string) {
    const q = (questionText ?? followUpInput).trim();
    if (!accessToken || !sessionId || !q || sendingFollowUp) return;

    setSendingFollowUp(true);
    setError(null);
    const optimisticUserMsg: FollowUpMessage = {
      id: `local-${crypto.randomUUID()}`,
      session_id: sessionId,
      role: "user",
      content: q,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimisticUserMsg]);
    setFollowUpInput("");

    try {
      const reply = await researchApi.askFollowUp(accessToken, sessionId, q);
      setMessages((prev) => [...prev, reply]);
    } catch (err: unknown) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not answer the follow-up question."
      );
    } finally {
      setSendingFollowUp(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
          Research Workspace
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Run structured multi-agent research backed by live web sources and
          your indexed documents.
        </p>
      </div>

      {/* Input & Mode panel */}
      <form
        onSubmit={handleRunResearch}
        className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs space-y-4"
      >
        <div className="flex flex-wrap gap-2" role="tablist" aria-label="Research mode">
          {MODE_OPTIONS.map(({ value, label, icon: Icon }) => {
            const active = mode === value;
            return (
              <button
                key={value}
                type="button"
                role="tab"
                aria-selected={active}
                onClick={() => setMode(value)}
                disabled={running}
                className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors ${
                  active
                    ? "border-indigo-600 bg-indigo-50 text-indigo-700"
                    : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                }`}
              >
                <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                {label}
              </button>
            );
          })}
        </div>

        <div>
          <label htmlFor="research-query" className="sr-only">
            Research question or topic
          </label>
          <textarea
            id="research-query"
            rows={3}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            disabled={running}
            placeholder="Ask a research question or enter a topic to investigate..."
            className="w-full resize-none rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-600 focus:outline-none focus:ring-2 focus:ring-indigo-100 disabled:bg-slate-50"
          />
        </div>

        {(mode === "document" || mode === "combined") && (
          <div className="rounded-lg border border-slate-200 bg-slate-50/70 p-3.5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-slate-700">
                Select documents ({selectedDocIds.length}/5)
              </span>
              <Link
                href="/documents"
                className="text-xs font-medium text-indigo-700 hover:text-indigo-800"
              >
                Upload more
              </Link>
            </div>
            {readyDocs.length === 0 ? (
              <p className="mt-2 text-xs text-slate-500">
                No indexed documents available yet. Upload a PDF, DOCX, or TXT
                in the Document Library first.
              </p>
            ) : (
              <div className="mt-2.5 flex flex-wrap gap-2">
                {readyDocs.map((doc) => {
                  const selected = selectedDocIds.includes(doc.id);
                  return (
                    <button
                      key={doc.id}
                      type="button"
                      onClick={() => toggleDoc(doc.id)}
                      disabled={running}
                      className={`inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1 text-xs transition-colors ${
                        selected
                          ? "border-emerald-500 bg-emerald-50 text-emerald-800"
                          : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                      }`}
                    >
                      <FileText className="h-3.5 w-3.5 shrink-0" />
                      <span className="max-w-[180px] truncate">
                        {doc.original_filename}
                      </span>
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        )}

        <div className="flex items-center justify-end gap-3">
          <button
            type="submit"
            disabled={running}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-700 px-5 py-2 text-sm font-medium text-white transition-colors hover:bg-indigo-800 disabled:opacity-60"
          >
            {running ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Researching...
              </>
            ) : (
              <>
                <Sparkles className="h-4 w-4" />
                Run research
              </>
            )}
          </button>
        </div>
      </form>

      {error && (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {loadingSession && (
        <div className="flex items-center justify-center rounded-xl border border-slate-200 bg-white p-10 text-sm text-slate-600">
          <Loader2 className="mr-2 h-4 w-4 animate-spin text-indigo-700" />
          Loading saved report...
        </div>
      )}

      {/* Real LangGraph progress timeline */}
      {(running || progressEvents.length > 0) && (
        <section
          aria-label="Research workflow progress"
          className="rounded-xl border border-slate-200 bg-white p-5"
        >
          <h2 className="text-sm font-semibold text-slate-900">
            Execution progress
          </h2>
          <ol className="mt-3 space-y-2.5">
            {progressEvents.map((evt, idx) => (
              <li key={`${evt.node}-${idx}`} className="flex items-start gap-2.5 text-sm">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
                <div>
                  <span className="font-medium text-slate-900">
                    {evt.status}
                  </span>
                  <span className="ml-2 text-xs text-slate-500">
                    {evt.message}
                  </span>
                </div>
              </li>
            ))}
            {running && (
              <li className="flex items-center gap-2.5 text-sm text-indigo-700">
                <Loader2 className="h-4 w-4 animate-spin" />
                <span>Executing next LangGraph stage...</span>
              </li>
            )}
          </ol>
        </section>
      )}

      {/* Generated report + Citation sidebar */}
      {report && (
        <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_320px]">
          <div className="space-y-6">
            <article className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
                <span className="rounded-md bg-indigo-50 px-2.5 py-1 text-xs font-medium capitalize text-indigo-700">
                  {mode} report
                </span>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={handleCopyMarkdown}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    {copied ? (
                      <>
                        <Check className="h-3.5 w-3.5 text-emerald-600" />
                        Copied
                      </>
                    ) : (
                      <>
                        <Copy className="h-3.5 w-3.5" />
                        Copy Markdown
                      </>
                    )}
                  </button>
                  {sessionId && (
                    <button
                      type="button"
                      onClick={handleExportPdf}
                      disabled={exportingPdf}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-60"
                    >
                      {exportingPdf ? (
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      ) : (
                        <Download className="h-3.5 w-3.5" />
                      )}
                      Export PDF
                    </button>
                  )}
                </div>
              </div>

              <div className="mt-5">
                <SafeMarkdown
                  content={report.markdown}
                  validSourceIds={validSourceIds}
                  onCitationClick={handleCitationClick}
                />
              </div>

              {metrics && (
                <div className="mt-6 rounded-lg border border-slate-200 bg-slate-50 p-4">
                  <div className="flex flex-wrap gap-x-6 gap-y-2 text-xs text-slate-700">
                    <span>
                      <strong>Sources cited:</strong> {metrics.cited_sources} /{" "}
                      {metrics.total_sources} (
                      {Math.round(metrics.citation_coverage_ratio * 100)}%)
                    </span>
                    <span>
                      <strong>Unsupported flags:</strong>{" "}
                      {metrics.unsupported_claims_count}
                    </span>
                    <span>
                      <strong>Contradictions:</strong>{" "}
                      {metrics.contradictions_count}
                    </span>
                    <span>
                      <strong>Retrieval attempts:</strong>{" "}
                      {metrics.retrieval_attempts}
                    </span>
                  </div>
                  <p className="mt-2 text-[11px] text-slate-500">
                    {metrics.note}
                  </p>
                </div>
              )}
            </article>

            {/* Follow-up questions */}
            {sessionId && (
              <section className="rounded-xl border border-slate-200 bg-white p-5 space-y-4">
                <h2 className="text-sm font-semibold text-slate-900">
                  Follow-up questions
                </h2>

                {report.follow_up_questions.length > 0 && (
                  <div className="flex flex-wrap gap-2">
                    {report.follow_up_questions.map((fq) => (
                      <button
                        key={fq}
                        type="button"
                        onClick={() => void handleFollowUp(fq)}
                        disabled={sendingFollowUp}
                        className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-left text-xs text-slate-700 hover:border-indigo-300 hover:bg-indigo-50"
                      >
                        {fq}
                      </button>
                    ))}
                  </div>
                )}

                {messages.length > 0 && (
                  <div className="space-y-3 border-t border-slate-100 pt-4">
                    {messages.map((msg) => (
                      <div
                        key={msg.id}
                        className={`rounded-lg px-3.5 py-2.5 text-sm ${
                          msg.role === "user"
                            ? "bg-indigo-50 text-indigo-950"
                            : "border border-slate-200 bg-white text-slate-700"
                        }`}
                      >
                        <p className="mb-1 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                          {msg.role === "user" ? "You" : "ResearchPilot"}
                        </p>
                        <SafeMarkdown
                          content={msg.content}
                          validSourceIds={validSourceIds}
                          onCitationClick={handleCitationClick}
                        />
                      </div>
                    ))}
                  </div>
                )}

                <div className="flex gap-2">
                  <input
                    type="text"
                    value={followUpInput}
                    onChange={(e) => setFollowUpInput(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" && !e.shiftKey) {
                        e.preventDefault();
                        void handleFollowUp();
                      }
                    }}
                    placeholder="Ask a follow-up question grounded in these sources..."
                    className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-600 focus:outline-none focus:ring-2 focus:ring-indigo-100"
                  />
                  <button
                    type="button"
                    onClick={() => void handleFollowUp()}
                    disabled={sendingFollowUp || !followUpInput.trim()}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-700 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-800 disabled:opacity-50"
                  >
                    {sendingFollowUp ? (
                      <Loader2 className="h-4 w-4 animate-spin" />
                    ) : (
                      <Send className="h-4 w-4" />
                    )}
                    Ask
                  </button>
                </div>
              </section>
            )}
          </div>

          {/* Sources sidebar */}
          <aside className="space-y-3">
            <div className="sticky top-20 rounded-xl border border-slate-200 bg-white p-4">
              <h2 className="text-sm font-semibold text-slate-900">
                Retrieved sources ({sources.length})
              </h2>
              {sources.length === 0 ? (
                <p className="mt-2 text-xs text-slate-500">
                  No external sources retrieved.
                </p>
              ) : (
                <div className="mt-3 max-h-[70vh] space-y-2.5 overflow-y-auto pr-1">
                  {sources.map((src) => {
                    const isDoc = src.kind === "document";
                    const active = activeSourceId === src.id;
                    return (
                      <div
                        key={src.id}
                        id={`source-card-${src.id}`}
                        className={`rounded-lg border p-3 transition-colors ${
                          active
                            ? "border-indigo-500 bg-indigo-50/40"
                            : "border-slate-200 bg-slate-50/50"
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span
                            className={`rounded px-1.5 py-0.5 font-mono text-[11px] font-semibold ${
                              isDoc
                                ? "bg-emerald-100 text-emerald-800"
                                : "bg-indigo-100 text-indigo-800"
                            }`}
                          >
                            {src.id}
                          </span>
                          <span className="text-[11px] font-medium capitalize text-slate-500">
                            {isDoc
                              ? src.page_number !== null
                                ? `Document · p.${src.page_number}`
                                : "Document"
                              : "Web source"}
                          </span>
                        </div>
                        <p className="mt-2 text-xs font-semibold text-slate-900">
                          {src.title}
                        </p>
                        <p className="mt-1 line-clamp-3 text-[11px] leading-relaxed text-slate-600">
                          {src.content}
                        </p>
                        {src.url && (
                          <a
                            href={src.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="mt-2 inline-flex items-center gap-1 text-[11px] font-medium text-indigo-700 hover:text-indigo-800"
                          >
                            Open source
                            <ExternalLink className="h-3 w-3" />
                          </a>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </aside>
        </div>
      )}
    </div>
  );
}

export default function ResearchPage() {
  return (
    <Suspense
      fallback={
        <div className="flex items-center justify-center p-12 text-sm text-slate-500">
          <Loader2 className="mr-2 h-4 w-4 animate-spin text-indigo-700" />
          Loading workspace...
        </div>
      }
    >
      <ResearchWorkspaceContent />
    </Suspense>
  );
}
