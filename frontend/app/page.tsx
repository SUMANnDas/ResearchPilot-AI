import Link from "next/link";
import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  FileSearch,
  Globe,
  Layers,
  ListChecks,
  ShieldCheck,
  Sparkles,
  PenTool,
} from "lucide-react";
import { BrandLogo } from "@/components/brand-logo";

const RESEARCH_MODES = [
  {
    title: "Web Research",
    description:
      "Breaks down your topic into subtopics, queries live web sources via Tavily, verifies evidence support, and compiles a cited report.",
    icon: Globe,
    tag: "W1..Wn citations",
  },
  {
    title: "Document Research",
    description:
      "Extracts text from PDF, DOCX, and TXT files, indexes chunks with pgvector, and retrieves supporting evidence with page numbers.",
    icon: BookOpen,
    tag: "D1..Dn citations",
  },
  {
    title: "Combined Research",
    description:
      "Synthesizes uploaded documents and external web evidence while explicitly separating each origin and flagging conflicts.",
    icon: Layers,
    tag: "Attributed synthesis",
  },
];

const PIPELINE_STEPS = [
  {
    name: "Research Planner",
    detail: "Defines subtopics and targeted search queries.",
    icon: ListChecks,
  },
  {
    name: "Retrieval Agent",
    detail: "Runs hybrid vector + keyword search and web retrieval.",
    icon: FileSearch,
  },
  {
    name: "Research Analyst",
    detail: "Separates direct evidence, synthesis, and conflicts.",
    icon: Sparkles,
  },
  {
    name: "Evidence Verifier",
    detail: "Checks citation grounding and retries if gaps exist.",
    icon: CheckCircle2,
  },
  {
    name: "Report Writer",
    detail: "Produces structured Markdown & PDF with real references.",
    icon: PenTool,
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen flex flex-col bg-white text-slate-900">
      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur-xs">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <BrandLogo href="/" />
          <nav className="flex items-center gap-3">
            <Link
              href="/login"
              className="rounded-lg px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
            >
              Sign in
            </Link>
            <Link
              href="/signup"
              className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-700 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-indigo-800"
            >
              Get started
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
          </nav>
        </div>
      </header>

      <main className="flex-1">
        {/* Hero */}
        <section className="border-b border-slate-100 bg-slate-50/70">
          <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-24">
            <div className="max-w-2xl">
              <p className="inline-flex items-center gap-2 rounded-full border border-indigo-200 bg-indigo-50 px-3 py-1 text-xs font-medium text-indigo-700">
                Intelligent Research. Reliable Evidence.
              </p>
              <h1 className="mt-5 text-4xl font-semibold tracking-tight text-slate-900 sm:text-5xl">
                Agentic research reports grounded in verifiable sources.
              </h1>
              <p className="mt-5 text-base leading-relaxed text-slate-600">
                ResearchPilot AI runs a stateful 5-agent LangGraph workflow with
                hybrid Retrieval-Augmented Generation to analyze your PDF, DOCX,
                and TXT files alongside live web sources—linking every claim to
                traceable evidence.
              </p>
              <div className="mt-8 flex flex-wrap items-center gap-3">
                <Link
                  href="/signup"
                  className="inline-flex items-center gap-2 rounded-lg bg-indigo-700 px-5 py-2.5 text-sm font-medium text-white transition-colors hover:bg-indigo-800"
                >
                  Start researching
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Link>
                <Link
                  href="/login"
                  className="inline-flex items-center rounded-lg border border-slate-300 bg-white px-5 py-2.5 text-sm font-medium text-slate-700 transition-colors hover:bg-slate-50"
                >
                  Open workspace
                </Link>
              </div>
            </div>
          </div>
        </section>

        {/* How it works */}
        <section className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
          <div className="max-w-xl">
            <h2 className="text-2xl font-semibold tracking-tight text-slate-900">
              How the multi-agent workflow executes
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-slate-600">
              Every query passes through five specialized LangGraph nodes with
              bounded retries when evidence gaps are detected.
            </p>
          </div>
          <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            {PIPELINE_STEPS.map(({ name, detail, icon: Icon }, index) => (
              <div
                key={name}
                className="rounded-xl border border-slate-200 bg-white p-5"
              >
                <div className="flex items-center justify-between">
                  <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-50 text-indigo-700">
                    <Icon className="h-4 w-4" aria-hidden="true" />
                  </span>
                  <span className="font-mono text-xs text-slate-400">
                    0{index + 1}
                  </span>
                </div>
                <h3 className="mt-4 text-sm font-semibold text-slate-900">
                  {name}
                </h3>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                  {detail}
                </p>
              </div>
            ))}
          </div>
        </section>

        {/* Modes */}
        <section className="border-y border-slate-100 bg-slate-50/70">
          <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
            <h2 className="text-2xl font-semibold tracking-tight text-slate-900">
              Three research modes, one traceable citation system
            </h2>
            <div className="mt-10 grid gap-6 md:grid-cols-3">
              {RESEARCH_MODES.map(({ title, description, icon: Icon, tag }) => (
                <div
                  key={title}
                  className="flex flex-col rounded-xl border border-slate-200 bg-white p-6"
                >
                  <div className="flex items-center justify-between">
                    <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-50 text-indigo-700">
                      <Icon className="h-5 w-5" aria-hidden="true" />
                    </span>
                    <span className="rounded-md bg-slate-100 px-2 py-0.5 font-mono text-[11px] font-medium text-slate-600">
                      {tag}
                    </span>
                  </div>
                  <h3 className="mt-4 text-base font-semibold text-slate-900">
                    {title}
                  </h3>
                  <p className="mt-2 text-sm leading-relaxed text-slate-600">
                    {description}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Trust & Security */}
        <section className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
          <div className="rounded-2xl border border-slate-200 bg-slate-50 p-6 sm:p-10">
            <div className="flex items-start gap-4">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-emerald-50 text-emerald-700">
                <ShieldCheck className="h-5 w-5" aria-hidden="true" />
              </div>
              <div>
                <h2 className="text-lg font-semibold text-slate-900">
                  Built for evidence transparency and user isolation
                </h2>
                <p className="mt-2 max-w-3xl text-sm leading-relaxed text-slate-600">
                  Documents and web pages are treated strictly as untrusted data
                  to reduce prompt injection risks. Invalid citation identifiers
                  are stripped before rendering, and Row-Level Security keeps
                  every user&apos;s documents, sessions, and reports private.
                  Grounding indicators measure citation coverage rather than
                  promising guaranteed factual accuracy.
                </p>
              </div>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-col items-start justify-between gap-2 px-4 py-6 text-xs text-slate-500 sm:flex-row sm:items-center sm:px-6">
          <span>ResearchPilot AI — Intelligent Research. Reliable Evidence.</span>
          <div className="flex items-center gap-4">
            <Link href="/login" className="hover:text-slate-900">
              Sign in
            </Link>
            <Link href="/signup" className="hover:text-slate-900">
              Create account
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
